"""Pydantic schemas for MFA TOTP endpoints."""

from pydantic import BaseModel


class MFASetupResponse(BaseModel):
    """Response for POST /auth/mfa/setup — contains secret and QR URI."""

    secret: str  # Base32 secret — show to user once only
    otpauth_uri: str  # Scannable by Google Authenticator / Authy


class MFAVerifySetupRequest(BaseModel):
    """Request for POST /auth/mfa/verify-setup — confirm setup with first valid code."""

    code: str  # 6-digit TOTP code from authenticator app


class MFAChallengeRequest(BaseModel):
    """Request for POST /auth/mfa/challenge — complete login with TOTP code."""

    mfa_session_token: str  # Short-lived token issued by POST /auth/login (202)
    code: str  # 6-digit TOTP code from authenticator app


class MFADisableRequest(BaseModel):
    """Request for POST /auth/mfa/disable — requires password + code to prevent bypass."""

    password: str
    code: str  # 6-digit TOTP code proves user still has access to app


class MFARequiredResponse(BaseModel):
    """Returned by POST /auth/login (HTTP 202) when user has MFA enabled."""

    mfa_required: bool = True
    mfa_session_token: str  # Store client-side, submit to /auth/mfa/challenge
    expires_in: int = 300  # seconds until mfa_session_token expires
