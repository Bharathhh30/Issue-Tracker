"""Typed exception hierarchy for auth-service.

Every error raised in the service layer must use one of these typed exceptions.
The global handler in main.py converts them to a consistent JSON envelope:

    {"error": {"message": "...", "detail": "..."}}

Never raise raw HTTPException from the service layer.
"""


class AuthServiceBaseException(Exception):
    """Root exception for every domain error raised within the Auth Service.

    Args:
        message: Human-readable description of what went wrong.
        detail: Optional extra context (e.g. field name, offending value).
    """

    status_code: int = 500

    def __init__(
        self, message: str = "An unexpected error occurred.", detail: str | None = None
    ) -> None:
        self.message = message
        self.detail = detail
        super().__init__(message)

    def __str__(self) -> str:  # noqa: D105
        if self.detail:
            return f"{self.message} (detail: {self.detail})"
        return self.message


# ─────────────────────────────────────────────────────────────────────────────
# Registration
# ─────────────────────────────────────────────────────────────────────────────


class EmailAlreadyRegisteredException(AuthServiceBaseException):
    """Raised when a registration request uses an email that is already taken."""

    status_code = 409

    def __init__(self) -> None:
        super().__init__(message="An account with this email already exists.")


class UsernameAlreadyTakenException(AuthServiceBaseException):
    """Raised when a registration request uses a username that is already taken."""

    status_code = 409

    def __init__(self) -> None:
        super().__init__(message="This username is already taken.")


# ─────────────────────────────────────────────────────────────────────────────
# Authentication / login
# ─────────────────────────────────────────────────────────────────────────────


class EmailNotFoundException(AuthServiceBaseException):
    """Raised when no account exists for the submitted email address.

    Returns HTTP 404 — the caller (login endpoint) intentionally surfaces this
    as a distinct response from wrong-password to aid usability.
    This is a deliberate product decision; see issue #75 for the rationale.
    """

    status_code = 404

    def __init__(self) -> None:
        super().__init__(message="Email not registered.")


class InvalidCredentialsException(AuthServiceBaseException):
    """Raised when the submitted password does not match the stored hash."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="Invalid email or password.")


class AccountDeactivatedException(AuthServiceBaseException):
    """Raised when a user whose account has been deactivated attempts to log in."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="Account is deactivated.")


# ─────────────────────────────────────────────────────────────────────────────
# Password reset tokens
# ─────────────────────────────────────────────────────────────────────────────


class InvalidOrExpiredTokenException(AuthServiceBaseException):
    """Raised when a password reset token is missing, expired, or already consumed."""

    status_code = 410

    def __init__(self) -> None:
        super().__init__(message="Password reset token is invalid or has expired.")


# ─────────────────────────────────────────────────────────────────────────────
# Refresh tokens
# ─────────────────────────────────────────────────────────────────────────────


class InvalidOrExpiredRefreshTokenException(AuthServiceBaseException):
    """Raised when a refresh token is not found in Redis (expired or already rotated)."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="Refresh token is invalid or has expired.")


class RevokedRefreshTokenException(AuthServiceBaseException):
    """Raised when a refresh token has been explicitly revoked (reuse detected)."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="Refresh token has been revoked.")


class AccessTokenInvalidException(AuthServiceBaseException):
    """Raised when the Bearer JWT is missing, malformed, expired, or has an invalid signature."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="Invalid or expired token.")


class AccessTokenRevokedException(AuthServiceBaseException):
    """Raised when the Bearer JWT has been blacklisted (revoked on logout)."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="Token has been revoked.")


# ─────────────────────────────────────────────────────────────────────────────
# User / token subject
# ─────────────────────────────────────────────────────────────────────────────


class InvalidTokenSubjectException(AuthServiceBaseException):
    """Raised when the JWT `sub` claim cannot be parsed as a valid UUID."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="Invalid token subject.")


class UserNotFoundException(AuthServiceBaseException):
    """Raised when a user record cannot be found by ID or email."""

    status_code = 404

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(message="User not found.", detail=detail)


# ─────────────────────────────────────────────────────────────────────────────
# MFA — setup & disable
# ─────────────────────────────────────────────────────────────────────────────


class MFAEncryptionNotConfiguredException(AuthServiceBaseException):
    """Raised when MFA_ENCRYPTION_KEY is absent from settings at runtime."""

    status_code = 500

    def __init__(self) -> None:
        super().__init__(
            message="MFA encryption is not configured. Set MFA_ENCRYPTION_KEY."
        )


class MFADecryptionFailedException(AuthServiceBaseException):
    """Raised when Fernet decryption of the stored TOTP secret fails."""

    status_code = 500

    def __init__(self) -> None:
        super().__init__(message="MFA secret decryption failed.")


class MFARateLimitExceededException(AuthServiceBaseException):
    """Raised when the MFA attempt rate limit (5 per 5 min) is exceeded."""

    status_code = 429

    def __init__(self) -> None:
        super().__init__(message="Too many MFA attempts. Try again in 5 minutes.")


class MFASetupNotFoundException(AuthServiceBaseException):
    """Raised when verify-setup is called but no pending MFA secret exists in Redis."""

    status_code = 400

    def __init__(self) -> None:
        super().__init__(
            message="No pending MFA setup found. Call POST /auth/mfa/setup first."
        )


class MFAAlreadyEnabledException(AuthServiceBaseException):
    """Raised when MFA setup is attempted for a user who already has MFA enabled."""

    status_code = 409

    def __init__(self) -> None:
        super().__init__(message="MFA is already enabled for this account.")


class InvalidMFACodeException(AuthServiceBaseException):
    """Raised when a submitted 6-digit TOTP code fails verification."""

    status_code = 400

    def __init__(self) -> None:
        super().__init__(message="Invalid TOTP code.")


class MFANotEnabledException(AuthServiceBaseException):
    """Raised when an MFA operation is attempted for a user who has not enabled MFA."""

    status_code = 400

    def __init__(self) -> None:
        super().__init__(message="MFA is not enabled for this account.")


class InvalidMFAPasswordException(AuthServiceBaseException):
    """Raised when the password supplied to disable-MFA does not match the stored hash."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="Incorrect password.")


# ─────────────────────────────────────────────────────────────────────────────
# MFA — login challenge / session
# ─────────────────────────────────────────────────────────────────────────────


class MFASessionExpiredException(AuthServiceBaseException):
    """Raised when the MFA session token is not found in Redis (expired or consumed)."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(
            message="MFA session expired or not found. Please log in again."
        )


class InvalidMFASessionTokenException(AuthServiceBaseException):
    """Raised when the session token submitted to the MFA challenge does not match."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="Invalid MFA session token.")


class MFANotConfiguredForAccountException(AuthServiceBaseException):
    """Raised during MFA challenge when the user's MFA record is missing or disabled."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="MFA not configured for this account.")


class InvalidMFASessionFormatException(AuthServiceBaseException):
    """Raised when the compound MFA session token cannot be split into user_id:token."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="Invalid MFA session token format.")


class MFAChallengeUserNotFoundException(AuthServiceBaseException):
    """Raised in complete_mfa_challenge when the user no longer exists after session validation."""

    status_code = 401

    def __init__(self) -> None:
        super().__init__(message="User not found.")
