"""Pydantic schemas for internal service-to-service endpoints."""

import uuid

from pydantic import BaseModel, ConfigDict, Field


class UserProfileResponse(BaseModel):
    """Lightweight user profile returned by /internal/users/* endpoints.

    This is the inter-service contract between auth-service and project-service.
    Never add sensitive fields (password_hash, mfa_secret, etc.) to this schema.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    display_name: str | None
    avatar_url: str | None
    is_active: bool


class BatchRequest(BaseModel):
    """Request body for POST /internal/users/batch."""

    # max 50 per inter-service contract — prevents abuse
    ids: list[uuid.UUID] = Field(..., max_length=50)
