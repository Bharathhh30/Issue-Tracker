"""Pydantic schemas for authentication endpoints — request and response shapes."""

import re

from pydantic import BaseModel, EmailStr, field_validator


def _validate_password_strength(v: str) -> str:
    """Enforce production password strength rules.

    Rules:
        - Minimum 10 characters
        - At least 1 uppercase letter
        - At least 1 digit
        - At least 1 special character (!@#$%^&* etc.)

    Args:
        v: The raw password string to validate.

    Returns:
        The original password string if all rules pass.

    Raises:
        ValueError: If any rule is violated. Message describes the failing rule.
    """
    if len(v) < 10:
        raise ValueError("Password must be at least 10 characters long.")
    if not re.search(r"[A-Z]", v):
        raise ValueError("Password must contain at least one uppercase letter.")
    if not re.search(r"\d", v):
        raise ValueError("Password must contain at least one digit.")
    if not re.search(r"[!@#$%^&*()\-_=+\[\]{};':\"\\|,.<>/?`~]", v):
        raise ValueError("Password must contain at least one special character.")
    return v


# Hardcoded for Sprint 1 — matches platform_roles seed data exactly
_ROLE_LABELS: dict[str, str] = {
    "USER": "User",
    "ADMIN": "Administrator",
}


class RegisterRequest(BaseModel):
    """Request body for POST /auth/register."""

    email: EmailStr
    password: str
    username: str
    display_name: str | None = None

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z0-9_]{3,30}$", v):
            raise ValueError(
                "Username must be 3–30 characters: letters, digits, or underscores."
            )
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return _validate_password_strength(v)


class UserInTokenResponse(BaseModel):
    """User snapshot embedded inside RegisterResponse and LoginResponse."""

    id: str
    email: str
    username: str
    display_name: str | None
    role_code: str
    role_label: str

    @classmethod
    def from_user(cls, user: object) -> "UserInTokenResponse":
        """Build from a User ORM instance, resolving the role label.

        Args:
            user: A User ORM object with role_code attribute.

        Returns:
            A populated UserInTokenResponse.
        """
        role_code: str = getattr(user, "role_code", "USER")
        return cls(
            id=str(getattr(user, "id")),
            email=getattr(user, "email"),
            username=getattr(user, "username"),
            display_name=getattr(user, "display_name", None),
            role_code=role_code,
            role_label=_ROLE_LABELS.get(role_code, role_code),
        )


class RegisterResponse(BaseModel):
    """Response body for a successful POST /auth/register (201)."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int = 900
    user: UserInTokenResponse


class LoginRequest(BaseModel):
    """Request body for POST /auth/login."""

    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, v: str) -> str:
        return v.lower()


class TokenResponse(BaseModel):
    """Response body for a successful POST /auth/login (200)."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int = 900


class PasswordResetRequest(BaseModel):
    """Request body for POST /auth/password-reset."""

    email: EmailStr

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, v: str) -> str:
        return v.lower()


class PasswordResetConfirmRequest(BaseModel):
    """Request body for POST /auth/password-reset/confirm."""

    token: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return _validate_password_strength(v)
