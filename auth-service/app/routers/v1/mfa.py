"""MFA TOTP router — /api/v1/auth/mfa/*.

Routers own NO business logic. Each handler:
  1. Extracts identity from JWT payload (if authenticated route)
  2. Calls exactly one service function
  3. Returns the response schema

All orchestration, validation, Redis access, and token issuance
lives in app.services.mfa_service.
"""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies import get_current_token_payload
from app.redis.client import get_redis
from app.schemas.mfa import (
    MFAChallengeRequest,
    MFADisableRequest,
    MFASetupResponse,
    MFAVerifySetupRequest,
)
from app.services import mfa_service

mfa_router = APIRouter(prefix="/auth/mfa", tags=["mfa"])


@mfa_router.post(
    "/setup",
    response_model=MFASetupResponse,
    status_code=status.HTTP_200_OK,
)
async def setup_mfa(
    payload: dict = Depends(get_current_token_payload),
    redis: Any = Depends(get_redis),
) -> MFASetupResponse:
    """Generate a TOTP secret and QR code URI for MFA setup.

    Returns the Base32 secret and an otpauth:// URI scannable by
    Google Authenticator or Authy. The secret is shown once only.
    Call POST /auth/mfa/verify-setup with the first code to activate.

    Requires: valid Bearer token (authenticated user only).
    """
    plain_secret, uri = await mfa_service.setup_mfa(
        user_id=uuid.UUID(payload["sub"]),
        email=payload["email"],
        redis=redis,
    )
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

    Requires: valid Bearer token (authenticated user only).

    Raises:
        400 — invalid code, no pending setup, or MFA already enabled
        409 — MFA already enabled
        429 — too many attempts
    """
    await mfa_service.verify_setup_mfa(
        user_id=uuid.UUID(payload["sub"]),
        code=data.code,
        session=session,
        redis=redis,
    )


_REFRESH_COOKIE_MAX_AGE = 7 * 24 * 3600  # 7 days in seconds


@mfa_router.post(
    "/challenge",
    status_code=status.HTTP_200_OK,
)
async def mfa_challenge(
    data: MFAChallengeRequest,
    session: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
):
    """Complete login by submitting the TOTP code and MFA session token.

    Called after POST /auth/login returns 202 (mfa_required=true).
    Returns a JWT access token on success and sets refresh_token cookie.

    Raises:
        401 — session expired/invalid or token mismatch
        400 — invalid TOTP code
        429 — too many attempts
    """
    result = await mfa_service.complete_mfa_challenge(
        mfa_session_token=data.mfa_session_token,
        code=data.code,
        session=session,
        redis=redis,
    )

    raw_refresh = result.pop("refresh_token")

    response = JSONResponse(content=result)
    response.set_cookie(
        key="refresh_token",
        value=raw_refresh,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=_REFRESH_COOKIE_MAX_AGE,
        path="/",
    )
    return response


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
    await mfa_service.disable_mfa(
        user_id=uuid.UUID(payload["sub"]),
        password=data.password,
        code=data.code,
        session=session,
        redis=redis,
    )
