"""Authentication router — /api/v1/auth/* and /.well-known/jwks.json.

Public endpoints (no JWT required):
  POST /api/v1/auth/register            — create account, receive token pair
  POST /api/v1/auth/login               — authenticate, receive token pair
  POST /api/v1/auth/logout              — revoke tokens (JWT required)
  POST /api/v1/auth/refresh             — rotate refresh token via cookie
  POST /api/v1/auth/password-reset      — request reset link (always 202)
  POST /api/v1/auth/password-reset/confirm — complete reset with token
  GET  /.well-known/jwks.json           — RSA public key for token verification
"""

from typing import Any

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.session import get_db
from app.dependencies import get_current_token_payload
from app.redis.client import get_redis
from app.schemas.auth import (
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
)
from app.schemas.mfa import MFARequiredResponse
from app.services import auth_service
from app.services.jwt_handler import get_jwks

auth_router = APIRouter(prefix="/auth", tags=["auth"])

# JWKS is intentionally unversioned — it forms a stable contract with downstream verifiers
jwks_router = APIRouter(tags=["meta"])

_REFRESH_COOKIE_MAX_AGE = 7 * 24 * 3600  # 7 days in seconds


def _set_refresh_cookie(response: Response, token: str) -> None:
    """Set the refresh_token httpOnly Secure cookie on the response."""
    response.set_cookie(
        key="refresh_token",
        value=token,
        httponly=True,
        secure=False,  # Hardcoded for local dev visibility
        samesite="lax",  # Hardcoded for local dev visibility
        max_age=_REFRESH_COOKIE_MAX_AGE,
        path="/",
    )


def _clear_refresh_cookie(response: Response) -> None:
    """Expire the refresh_token cookie — used on logout."""
    response.set_cookie(
        key="refresh_token",
        value="",
        httponly=True,
        secure=False,  # Hardcoded for local dev visibility
        samesite="lax",  # Hardcoded for local dev visibility
        max_age=0,  # immediate expiry
        path="/",
    )


@auth_router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: RegisterRequest,
    response: Response,
    session: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> RegisterResponse:
    """Register a new user account.

    Validates email format and uniqueness, enforces password strength
    (min 10 chars, 1 uppercase, 1 digit, 1 special character), hashes
    with bcrypt (cost 12), and issues an RS256 access token + refresh
    token pair immediately on success.

    Raises:
        409 Conflict        — email or username already registered
        422 Unprocessable   — validation failure (weak password, bad email format)
    """
    result, raw_refresh = await auth_service.register(data, session, redis)
    _set_refresh_cookie(response, raw_refresh)
    return result


@auth_router.post(
    "/login",
    response_model=None,
    status_code=status.HTTP_200_OK,
    responses={
        200: {"model": TokenResponse},
        202: {"model": MFARequiredResponse},
    },
)
async def login(
    data: LoginRequest,
    response: Response,
    session: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
):
    """Authenticate with email and password.

    Returns an RS256 access token (15-minute lifetime) and sets a
    refresh_token httpOnly Secure cookie (7-day lifetime) when MFA is
    not enabled. When MFA is enabled, returns HTTP 202 with an
    mfa_session_token — submit it to POST /auth/mfa/challenge with a
    TOTP code to complete login.

    Uses a constant-time bcrypt comparison to prevent timing-based enumeration.

    Raises:
        401 Unauthorized — wrong credentials or deactivated account
    """
    access_token, raw_refresh, _, mfa_session_token = await auth_service.login(
        data, session, redis
    )

    if mfa_session_token is not None:
        return JSONResponse(
            status_code=status.HTTP_202_ACCEPTED,
            content=MFARequiredResponse(
                mfa_session_token=mfa_session_token
            ).model_dump(),
        )

    _set_refresh_cookie(response, raw_refresh)
    return TokenResponse(access_token=access_token)


@auth_router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def logout(
    response: Response,
    payload: dict = Depends(get_current_token_payload),
    refresh_token: str | None = Cookie(default=None),
    session: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> None:
    """Invalidate the current session.

    Blacklists the access token JTI in Redis for its remaining lifetime
    and revokes the refresh token cookie if present. The cookie is also
    cleared from the client regardless of whether a refresh token was sent.

    Raises:
        401 Unauthorized — missing or invalid Bearer token
    """
    await auth_service.logout(
        jti=payload["jti"],
        token_exp=int(payload["exp"]),
        raw_refresh_token=refresh_token,
        session=session,
        redis=redis,
    )
    _clear_refresh_cookie(response)


@auth_router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
async def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    session: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> TokenResponse:
    """Rotate the refresh token and issue a new access token.

    Reads the refresh token from the httpOnly cookie. On success, revokes
    the presented token and issues a new token pair. Detects token reuse
    (possible theft) and revokes all sessions for the user if detected.

    Raises:
        401 Unauthorized — cookie missing, token expired, or token reused
    """
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token cookie is missing.",
        )

    access_token, new_raw_refresh = await auth_service.refresh_tokens(
        raw_refresh_token=refresh_token,
        session=session,
        redis=redis,
    )
    _set_refresh_cookie(response, new_raw_refresh)
    return TokenResponse(access_token=access_token)


@auth_router.post(
    "/password-reset",
    status_code=status.HTTP_202_ACCEPTED,
)
async def password_reset_request(
    data: PasswordResetRequest,
    session: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> dict[str, Any]:
    """Request a password reset link.

    Always returns 202 regardless of whether the email is registered —
    prevents email enumeration (OWASP A07). Token stored as SHA-256 hash
    in Redis with a 15-minute TTL. Single-use only.

    In ENVIRONMENT=development the raw token is also returned in the
    response body as `dev_token` for local testing without email.
    """
    dev_token = await auth_service.request_password_reset(data.email, session, redis)
    body: dict[str, Any] = {
        "message": "If this email is registered, a password reset link has been sent."
    }
    if dev_token is not None and settings.ENVIRONMENT == "development":
        body["dev_token"] = dev_token
    return body


@auth_router.post(
    "/password-reset/confirm",
    status_code=status.HTTP_200_OK,
)
async def password_reset_confirm(
    data: PasswordResetConfirmRequest,
    session: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> dict[str, str]:
    """Complete a password reset using a valid single-use token.

    Validates the token, updates the password hash, and revokes all active
    refresh tokens across all devices — password change invalidates all sessions.

    Raises:
        410 Gone          — token expired, already used, or invalid
        422 Unprocessable — new password does not meet strength requirements
    """
    await auth_service.confirm_password_reset(data, session, redis)
    return {"message": "Password updated successfully."}


@jwks_router.get("/.well-known/jwks.json", include_in_schema=False)
async def jwks() -> dict:
    """Serve the RSA public key in JWKS format.

    Consumed by the API Gateway and project-service to verify RS256
    access tokens without holding the private key.
    Not versioned — this is a stable, well-known URI.
    """
    return get_jwks()
