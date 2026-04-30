"""Authentication business logic — register, login, logout, and password reset."""

import hashlib
import uuid
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.token_repo import TokenRepository
from app.repositories.user_repo import UserRepository
from app.schemas.auth import (
    LoginRequest,
    PasswordResetConfirmRequest,
    RegisterRequest,
    RegisterResponse,
    UserInTokenResponse,
)
from app.services.jwt_handler import issue_access_token
from app.services.password import hash_password, verify_password
from app.services.token_service import (
    blacklist_access_token,
    consume_password_reset_token,
    create_refresh_token,
    revoke_refresh_token,
    rotate_refresh_token,
    store_password_reset_token,
)


async def register(
    data: RegisterRequest,
    session: AsyncSession,
    redis: object,
) -> tuple[RegisterResponse, str]:
    """Register a new user account and issue tokens immediately.

    Checks email and username uniqueness, hashes the password with bcrypt,
    persists the user, and issues an RS256 access token + refresh token pair.

    Args:
        data: Validated registration request (email, password, username).
        session: Active AsyncSession.
        redis: Active Redis client.

    Returns:
        A tuple of (RegisterResponse, raw_refresh_token). The caller (router)
        is responsible for setting the raw refresh token as an httpOnly Secure cookie.

    Raises:
        409 Conflict — email or username is already registered.
    """
    repo = UserRepository(session)

    if await repo.get_by_email(data.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    if await repo.get_by_username(data.username):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This username is already taken.",
        )

    user = await repo.create(
        email=data.email,
        username=data.username,
        password_hash=hash_password(data.password),
        display_name=data.display_name,
    )
    await session.commit()
    await session.refresh(user)

    access_token = issue_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role_code,
    )
    raw_refresh_token = await create_refresh_token(user.id, session, redis)

    return (
        RegisterResponse(
            access_token=access_token,
            user=UserInTokenResponse.from_user(user),
        ),
        raw_refresh_token,
    )


async def login(
    data: LoginRequest,
    session: AsyncSession,
    redis: object,
) -> tuple[str | None, str | None, object, str | None]:
    """Authenticate with email and password and issue a token pair.

    Uses the same error message for a missing user and a wrong password to
    prevent email enumeration attacks (OWASP A07).

    Args:
        data: Validated login request (email, password).
        session: Active AsyncSession.
        redis: Active Redis client.

    Returns:
        A 4-tuple of (access_token, raw_refresh_token, user, mfa_session_token).
        When MFA is enabled, access_token and raw_refresh_token are None and
        mfa_session_token is a compound "{user_id}:{token}" string (HTTP 202).
        When MFA is disabled, mfa_session_token is None (HTTP 200).

    Raises:
        401 Unauthorized — credentials invalid or account deactivated.
    """
    repo = UserRepository(session)
    user = await repo.get_by_email(data.email)

    # identical error for missing user and wrong password — prevents enumeration
    if not user or not user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is deactivated.",
        )

    # MFA check — if enabled, issue a short-lived session instead of JWT
    if user.mfa_enabled:
        from app.services.mfa_service import create_mfa_session

        raw_session_token = await create_mfa_session(user.id, redis)
        # Compound token: "{user_id}:{token}" — parsed by /auth/mfa/challenge
        compound_token = f"{user.id}:{raw_session_token}"
        return None, None, user, compound_token

    access_token = issue_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role_code,
    )
    raw_refresh_token = await create_refresh_token(user.id, session, redis)

    return access_token, raw_refresh_token, user, None


async def logout(
    jti: str,
    token_exp: int,
    raw_refresh_token: str | None,
    session: AsyncSession,
    redis: object,
) -> None:
    """Invalidate an access token and revoke the associated refresh token.

    Blacklists the access token JTI in Redis for its remaining lifetime so
    it cannot be reused even before natural expiry. If a refresh token cookie
    is present it is also revoked in both DB and Redis.

    Args:
        jti: The `jti` claim from the access token being invalidated.
        token_exp: The `exp` claim (Unix timestamp) — used to calculate blacklist TTL.
        raw_refresh_token: Raw refresh token from the request cookie (may be absent).
        session: Active AsyncSession.
        redis: Active Redis client.
    """
    remaining_ttl = max(0, token_exp - int(datetime.now(UTC).timestamp()))
    if remaining_ttl > 0:
        await blacklist_access_token(jti, remaining_ttl, redis)

    if raw_refresh_token:
        await revoke_refresh_token(raw_refresh_token, session, redis)


async def request_password_reset(
    email: str,
    session: AsyncSession,
    redis: object,
) -> str | None:
    """Initiate a password reset flow for the given email address.

    Always returns without error regardless of whether the email is registered —
    prevents email enumeration (OWASP A07). In production the reset link would
    be sent via email; Sprint 1 returns the raw token in development only.

    Args:
        email: The email address submitted by the user.
        session: Active AsyncSession.
        redis: Active Redis client.

    Returns:
        The raw reset token in ENVIRONMENT=development, None otherwise.
    """
    from app.config import settings

    repo = UserRepository(session)
    user = await repo.get_by_email(email)

    if not user:
        return None  # caller always responds 202 — no enumeration signal

    raw_token = await store_password_reset_token(str(user.id), redis)

    if settings.ENVIRONMENT == "development":
        return raw_token
    return None


async def confirm_password_reset(
    data: PasswordResetConfirmRequest,
    session: AsyncSession,
    redis: object,
) -> None:
    """Complete a password reset using a valid single-use token.

    Updates the password hash and revokes all active refresh tokens across
    all devices — a password change is a security event that invalidates
    all existing sessions.

    Args:
        data: Validated confirm request (token, new_password).
        session: Active AsyncSession.
        redis: Active Redis client.

    Raises:
        410 Gone — token not found, already used, or expired.
    """
    user_id_str = await consume_password_reset_token(data.token, redis)
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Password reset token is invalid or has expired.",
        )

    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Password reset token is invalid or has expired.",
        )

    repo = UserRepository(session)
    user = await repo.get_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Password reset token is invalid or has expired.",
        )

    await repo.update(user, password_hash=hash_password(data.new_password))

    # Revoke all sessions — password change is a security event
    token_repo = TokenRepository(session)
    await token_repo.revoke_all_for_user(user_id)
    await session.commit()


async def refresh_tokens(
    raw_refresh_token: str,
    session: AsyncSession,
    redis: object,
) -> tuple[str, str]:
    """Rotate the refresh token and issue a new RS256 access token.

    Delegates rotation (reuse detection, revocation, re-issuance) to
    token_service. After rotation the new DB record is used to resolve
    the owning user for claim population.

    Args:
        raw_refresh_token: Raw refresh token string from the client cookie.
        session: Active AsyncSession.
        redis: Active Redis client.

    Returns:
        A tuple of (access_token, new_raw_refresh_token). The router is
        responsible for writing the new raw token back to the cookie.

    Raises:
        401 Unauthorized — token expired, already rotated, or reuse detected.
        401 Unauthorized — owning account is deactivated.
    """
    new_raw_refresh = await rotate_refresh_token(raw_refresh_token, session, redis)

    token_hash = hashlib.sha256(new_raw_refresh.encode()).hexdigest()
    db_token = await TokenRepository(session).get_by_hash(token_hash)
    user = await UserRepository(session).get_by_id(db_token.user_id)  # type: ignore[union-attr]

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is deactivated.",
        )

    access_token = issue_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role_code,
    )
    return access_token, new_raw_refresh
