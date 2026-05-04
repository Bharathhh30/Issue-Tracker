"""MFA TOTP business logic — setup, verification, session management."""

import secrets
import uuid

import pyotp
from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.repositories.user_repo import UserRepository
from app.services.jwt_handler import issue_access_token
from app.services.password import verify_password
from app.services.token_service import create_refresh_token

_MFA_SESSION_TTL = 300  # 5 minutes
_MFA_PENDING_SECRET_TTL = 600  # 10 minutes — time to complete setup after scanning QR
_MFA_RATE_LIMIT_MAX = 5  # max attempts
_MFA_RATE_LIMIT_TTL = 300  # per 5 minutes


def _get_fernet() -> Fernet:
    """Return Fernet instance using MFA_ENCRYPTION_KEY from settings.

    Raises:
        HTTPException 500: If MFA_ENCRYPTION_KEY is not configured.
    """
    key = settings.MFA_ENCRYPTION_KEY
    if not key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="MFA encryption is not configured. Set MFA_ENCRYPTION_KEY.",
        )
    return Fernet(key.encode() if isinstance(key, str) else key)


def _encrypt_secret(plain_secret: str) -> str:
    """Encrypt a Base32 TOTP secret using Fernet.

    Args:
        plain_secret: The raw Base32 TOTP secret to encrypt.

    Returns:
        URL-safe base64-encoded Fernet ciphertext as a string.
    """
    return _get_fernet().encrypt(plain_secret.encode()).decode()


def _decrypt_secret(encrypted_secret: str) -> str:
    """Decrypt a Fernet-encrypted TOTP secret.

    Args:
        encrypted_secret: The Fernet ciphertext stored in the database.

    Returns:
        The plain Base32 TOTP secret.

    Raises:
        HTTPException 500: If the key is wrong or data is corrupt.
    """
    try:
        return _get_fernet().decrypt(encrypted_secret.encode()).decode()
    except InvalidToken as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="MFA secret decryption failed.",
        ) from exc


def generate_totp_secret(email: str) -> tuple[str, str]:
    """Generate a new TOTP secret and otpauth:// URI.

    Args:
        email: User email — embedded in the QR code label.

    Returns:
        Tuple of (plain_base32_secret, otpauth_uri). The secret must be
        encrypted before storing. The URI is safe to return to the client.
    """
    secret = pyotp.random_base32()
    totp = pyotp.TOTP(secret)
    uri = totp.provisioning_uri(name=email, issuer_name="IssueTracker")
    return secret, uri


def verify_totp_code(plain_secret: str, code: str) -> bool:
    """Validate a 6-digit TOTP code against a plain Base32 secret.

    Accepts ±1 time window (±30 seconds) for clock drift tolerance.

    Args:
        plain_secret: Decrypted Base32 secret.
        code: 6-digit code from authenticator app.

    Returns:
        True if valid, False otherwise.
    """
    totp = pyotp.TOTP(plain_secret)
    return totp.verify(code, valid_window=1)


async def _check_rate_limit(user_id: uuid.UUID, redis: object) -> None:
    """Enforce max 5 MFA code attempts per 5 minutes per user.

    Args:
        user_id: The user attempting MFA.
        redis: Active Redis client.

    Raises:
        HTTPException 429: If rate limit exceeded.
    """
    key = f"auth:mfa:attempts:{user_id}"
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, _MFA_RATE_LIMIT_TTL)
    if count > _MFA_RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many MFA attempts. Try again in 5 minutes.",
        )


async def setup_mfa(user_id: uuid.UUID, email: str, redis: object) -> tuple[str, str]:
    """Generate a new TOTP secret and store it temporarily in Redis.

    The plain secret is stored at auth:mfa:pending:{user_id} with a 10-minute
    TTL — long enough for the user to scan the QR and submit the first code.
    The encrypted version is only persisted after verify_setup_mfa succeeds.

    Args:
        user_id: The authenticated user's UUID.
        email: Used as the TOTP account label in the QR code.
        redis: Active Redis client.

    Returns:
        Tuple of (plain_secret, otpauth_uri).
    """
    plain_secret, uri = generate_totp_secret(email)
    await redis.set(
        f"auth:mfa:pending:{user_id}", plain_secret, ex=_MFA_PENDING_SECRET_TTL
    )
    return plain_secret, uri


async def verify_setup_mfa(
    user_id: uuid.UUID,
    code: str,
    session: AsyncSession,
    redis: object,
) -> None:
    """Confirm MFA setup by verifying the first TOTP code, then save to DB.

    Retrieves the pending plain secret from Redis (stored by setup_mfa),
    validates the TOTP code, encrypts the secret, and persists it.
    Clears the pending Redis key on success or failure to prevent reuse.

    Args:
        user_id: The authenticated user's UUID.
        code: First 6-digit code from authenticator app to confirm pairing.
        session: Active AsyncSession.
        redis: Active Redis client.

    Raises:
        HTTPException 400: No pending setup, invalid TOTP code.
        HTTPException 409: MFA already enabled for this user.
        HTTPException 429: Too many attempts.
    """
    await _check_rate_limit(user_id, redis)

    pending_key = f"auth:mfa:pending:{user_id}"
    plain_secret = await redis.get(pending_key)
    if not plain_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No pending MFA setup found. Call POST /auth/mfa/setup first.",
        )

    repo = UserRepository(session)
    user = await repo.get_by_id(user_id)
    if user and user.mfa_enabled:
        await redis.delete(pending_key)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="MFA is already enabled for this account.",
        )

    if not verify_totp_code(plain_secret, code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid TOTP code.",
        )

    encrypted = _encrypt_secret(plain_secret)
    await repo.update_mfa_fields(user_id, mfa_secret=encrypted, mfa_enabled=True)
    await session.commit()
    await redis.delete(pending_key)


async def disable_mfa(
    user_id: uuid.UUID,
    password: str,
    code: str,
    session: AsyncSession,
    redis: object,
) -> None:
    """Disable MFA after verifying both password and TOTP code.

    Requires both factors to prevent a stolen password from disabling MFA.

    Args:
        user_id: The authenticated user's UUID.
        password: Current account password for re-authentication.
        code: Current 6-digit TOTP code.
        session: Active AsyncSession.
        redis: Active Redis client.

    Raises:
        HTTPException 400: Invalid TOTP code or MFA not enabled.
        HTTPException 401: Wrong password.
        HTTPException 429: Too many attempts.
    """
    await _check_rate_limit(user_id, redis)

    repo = UserRepository(session)
    user = await repo.get_by_id(user_id)

    if not user or not user.mfa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MFA is not enabled for this account.",
        )

    if not user.password_hash or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password.",
        )

    plain_secret = _decrypt_secret(user.mfa_secret)
    if not verify_totp_code(plain_secret, code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid TOTP code.",
        )

    await repo.update_mfa_fields(user_id, mfa_secret=None, mfa_enabled=False)
    await session.commit()


async def create_mfa_session(user_id: uuid.UUID, redis: object) -> str:
    """Create a short-lived MFA session token in Redis.

    Called by the login endpoint when a user with MFA enabled passes
    password verification. The token is returned to the client (202) and
    must be submitted alongside the TOTP code to complete login.

    Args:
        user_id: The user who passed password verification.
        redis: Active Redis client.

    Returns:
        A random UUID string that acts as the session token.
    """
    token = str(uuid.uuid4())
    key = f"auth:mfa:session:{user_id}"
    await redis.set(key, token, ex=_MFA_SESSION_TTL)
    return token


async def complete_mfa_login(
    user_id: uuid.UUID,
    session_token: str,
    code: str,
    session: AsyncSession,
    redis: object,
) -> None:
    """Validate MFA session token and TOTP code to complete login.

    Reads the stored session token from Redis, compares it, verifies the
    TOTP code, then DELETES the session (one-time use).

    Args:
        user_id: User UUID from the MFA session (passed by the client or decoded).
        session_token: The token issued at login (202 response).
        code: 6-digit TOTP code from authenticator app.
        session: Active AsyncSession.
        redis: Active Redis client.

    Raises:
        HTTPException 401: Session not found, expired, or token mismatch.
        HTTPException 400: Invalid TOTP code.
        HTTPException 429: Too many attempts.
    """
    await _check_rate_limit(user_id, redis)

    key = f"auth:mfa:session:{user_id}"
    stored_token = await redis.get(key)

    if stored_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA session expired or not found. Please log in again.",
        )

    # constant-time compare to prevent timing attacks on session token
    stored = stored_token if isinstance(stored_token, str) else stored_token.decode()
    if not secrets.compare_digest(stored, session_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid MFA session token.",
        )

    repo = UserRepository(session)
    user = await repo.get_by_id(user_id)
    if not user or not user.mfa_enabled or not user.mfa_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA not configured for this account.",
        )

    plain_secret = _decrypt_secret(user.mfa_secret)
    if not verify_totp_code(plain_secret, code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid TOTP code.",
        )

    # one-time use — delete session immediately after successful verification
    await redis.delete(key)


async def complete_mfa_challenge(
    mfa_session_token: str,
    code: str,
    session: AsyncSession,
    redis: object,
) -> dict:
    """Parse the compound session token, validate TOTP, and issue a JWT.

    Owns the full challenge flow — compound token parsing, session
    validation, TOTP verification, user lookup, and token issuance.
    The router delegates entirely to this function.

    Args:
        mfa_session_token: Compound "{user_id}:{token}" string from the 202 response.
        code: 6-digit TOTP code from the authenticator app.
        session: Active AsyncSession.
        redis: Active Redis client.

    Returns:
        Tuple of (access_token, raw_refresh_token).

    Raises:
        HTTPException 401: Invalid token format, session expired/mismatch, user not found.
        HTTPException 400: Invalid TOTP code.
        HTTPException 429: Too many attempts.
    """
    try:
        user_id_str, session_token = mfa_session_token.split(":", 1)
        user_id = uuid.UUID(user_id_str)
    except (ValueError, AttributeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid MFA session token format.",
        ) from exc

    await complete_mfa_login(
        user_id=user_id,
        session_token=session_token,
        code=code,
        session=session,
        redis=redis,
    )

    repo = UserRepository(session)
    user = await repo.get_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )

    access_token = issue_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role_code,
    )
    raw_refresh_token = await create_refresh_token(user.id, session, redis)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": 900,
        "refresh_token": raw_refresh_token,
    }
