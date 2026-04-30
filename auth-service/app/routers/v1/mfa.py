"""MFA TOTP router — /api/v1/auth/mfa/*."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies import get_current_token_payload
from app.redis.client import get_redis
from app.repositories.user_repo import UserRepository
from app.schemas.mfa import (
    MFAChallengeRequest,
    MFADisableRequest,
    MFASetupResponse,
    MFAVerifySetupRequest,
)
from app.services import mfa_service
from app.services.jwt_handler import issue_access_token

mfa_router = APIRouter(prefix="/auth/mfa", tags=["mfa"])

# In-memory dict keyed by user_id string — holds plain TOTP secrets between
# POST /auth/mfa/setup and POST /auth/mfa/verify-setup.
# Fine for single-process development. In a multi-process/multi-instance
# deployment this must move to Redis with a short TTL (≤5 min).
_pending_setup_secrets: dict[str, str] = {}


@mfa_router.post(
    "/setup",
    response_model=MFASetupResponse,
    status_code=status.HTTP_200_OK,
)
async def setup_mfa(
    payload: dict = Depends(get_current_token_payload),
) -> MFASetupResponse:
    """Generate a TOTP secret and QR code URI for MFA setup.

    Returns the Base32 secret and an otpauth:// URI scannable by
    Google Authenticator or Authy. The secret is shown once only.
    Call POST /auth/mfa/verify-setup with the first code to activate.

    Requires: valid Bearer token (authenticated user only).
    """
    user_id = payload["sub"]
    email = payload["email"]
    plain_secret, uri = await mfa_service.setup_mfa(uuid.UUID(user_id), email)
    # hold plain secret in memory until verify-setup confirms it
    _pending_setup_secrets[user_id] = plain_secret
    return MFASetupResponse(secret=plain_secret, otpauth_uri=uri)


@mfa_router.post(
    "/verify-setup",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def verify_setup_mfa(
    data: MFAVerifySetupRequest,
    payload: dict = Depends(get_current_token_payload),
    session: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> None:
    """Confirm MFA setup by submitting the first valid TOTP code.

    Encrypts and persists the secret, sets mfa_enabled=True.
    The pending in-memory secret is cleared after this call.

    Requires: valid Bearer token (authenticated user only).

    Raises:
        400 — invalid code, MFA already enabled, or no pending setup found
        429 — too many attempts
    """
    user_id = payload["sub"]
    plain_secret = _pending_setup_secrets.get(user_id)
    if not plain_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No pending MFA setup found. Call POST /auth/mfa/setup first.",
        )
    await mfa_service.verify_setup_mfa(
        user_id=uuid.UUID(user_id),
        plain_secret=plain_secret,
        code=data.code,
        session=session,
        redis=redis,
    )
    _pending_setup_secrets.pop(user_id, None)


@mfa_router.post(
    "/challenge",
    status_code=status.HTTP_200_OK,
)
async def mfa_challenge(
    data: MFAChallengeRequest,
    session: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> dict:
    """Complete login by submitting the TOTP code and MFA session token.

    Called after POST /auth/login returns 202 (mfa_required=true).
    On success returns a JWT access token (same shape as normal login 200).
    The client should use POST /auth/refresh to obtain a refresh token pair.

    Raises:
        401 — session expired/invalid or token mismatch
        400 — invalid TOTP code
        429 — too many attempts
    """
    # The mfa_session_token is a compound value "{user_id}:{token}" so the
    # challenge endpoint can decode user_id without an extra lookup table.
    try:
        user_id_str, session_token = data.mfa_session_token.split(":", 1)
        user_id = uuid.UUID(user_id_str)
    except (ValueError, AttributeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid MFA session token format.",
        ) from exc

    await mfa_service.complete_mfa_login(
        user_id=user_id,
        session_token=session_token,
        code=data.code,
        session=session,
        redis=redis,
    )

    repo = UserRepository(session)
    user = await repo.get_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found."
        )

    access_token = issue_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role_code,
    )
    return {"access_token": access_token, "token_type": "bearer", "expires_in": 900}


@mfa_router.post(
    "/disable",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def disable_mfa(
    data: MFADisableRequest,
    payload: dict = Depends(get_current_token_payload),
    session: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> None:
    """Disable MFA for the authenticated user.

    Requires current password AND a valid TOTP code to prevent a stolen
    password from bypassing MFA silently.

    Requires: valid Bearer token (authenticated user only).

    Raises:
        400 — MFA not enabled or invalid code
        401 — wrong password
        429 — too many attempts
    """
    user_id = payload["sub"]
    await mfa_service.disable_mfa(
        user_id=uuid.UUID(user_id),
        password=data.password,
        code=data.code,
        session=session,
        redis=redis,
    )
