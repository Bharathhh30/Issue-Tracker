"""Pydantic schemas for user profile endpoints — request and response shapes."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator

# Hardcoded for Sprint 1 — matches platform_roles seed data exactly
_ROLE_LABELS: dict[str, str] = {
    "USER": "User",
    "ADMIN": "Administrator",
}


class UserMeResponse(BaseModel):
    """Response body for GET /users/me — full authenticated user profile."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    username: str
    display_name: str | None
    avatar_url: str | None
    bio: str | None
    timezone: str
    role_code: str
    role_label: str
    mfa_enabled: bool
    created_at: datetime

    @classmethod
    def from_user(cls, user: object) -> "UserMeResponse":
        """Build from a User ORM instance, resolving the role label.

        Args:
            user: A User ORM object with all profile fields populated.

        Returns:
            A populated UserMeResponse.
        """
        role_code: str = getattr(user, "role_code", "USER")
        return cls(
            id=str(getattr(user, "id")),
            email=getattr(user, "email"),
            username=getattr(user, "username"),
            display_name=getattr(user, "display_name", None),
            avatar_url=getattr(user, "avatar_url", None),
            bio=getattr(user, "bio", None),
            timezone=getattr(user, "timezone", "UTC"),
            role_code=role_code,
            role_label=_ROLE_LABELS.get(role_code, role_code),
            mfa_enabled=getattr(user, "mfa_enabled", False),
            created_at=getattr(user, "created_at"),
        )


class UserListItem(BaseModel):
    """Lightweight user entry for the assignee dropdown — GET /users."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    display_name: str | None


class UserListResponse(BaseModel):
    """Wrapper for GET /users — consistent { data: [...] } format."""

    data: list[UserListItem]


class UpdateProfileRequest(BaseModel):
    """Request body for PUT /users/me — partial profile update.

    All fields are optional — only provided fields are updated.
    email and role_code are intentionally excluded — those require
    dedicated flows (email verification and admin action respectively).
    """

    display_name: str | None = None
    bio: str | None = None
    timezone: str | None = None
    avatar_url: str | None = None

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, v: str | None) -> str | None:
        """Reject obviously invalid timezone strings at the boundary.

        Full IANA validation is deferred to the DB/application layer.
        This catches empty strings that would silently override the default.
        """
        if v is not None and len(v.strip()) == 0:
            raise ValueError("timezone must not be an empty string.")
        return v
