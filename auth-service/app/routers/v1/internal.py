"""Internal service-to-service router — /internal/*.

Called ONLY by project-service over the Docker/K8s private network.
NEVER exposed through the API Gateway or Nginx.

Security: No JWT validation — protection is entirely via network isolation.
These routes are intentionally not versioned under /api/v1 — they form a
private contract between services versioned implicitly with the service itself.

Project-service must cache responses in Redis:
    Key: user:cache:{user_id}   TTL: 5 minutes
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User

router = APIRouter(tags=["internal"])


class BatchRequest(BaseModel):
    """Request body for POST /internal/users/batch."""

    # max_length=50 enforced per inter-service contract — prevents abuse
    ids: list[uuid.UUID] = Field(..., max_length=50)


def _user_to_profile(user: User) -> dict:
    """Serialize a User ORM instance to the internal profile contract shape."""
    return {
        "id": str(user.id),
        "username": user.username,
        "display_name": user.display_name,
        "avatar_url": user.avatar_url,
        "is_active": user.is_active,
    }


@router.get("/internal/users/{user_id}")
async def get_user_internal(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
) -> dict:
    """Fetch a single user profile by UUID for project-service enrichment.

    Returns a lightweight profile dict. A 200 response with is_active=False
    means the user is soft-deactivated — callers MUST check this field before
    displaying the user in issue assignee or reporter fields.

    Raises:
        404 Not Found — no user exists with this UUID
    """
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )
    return _user_to_profile(user)


@router.post("/internal/users/batch")
async def get_users_batch_internal(
    body: BatchRequest,
    session: AsyncSession = Depends(get_db),
) -> dict:
    """Fetch multiple user profiles in a single round-trip.

    Called by project-service to enrich issue list responses with
    assignee and reporter display data. Caller must deduplicate IDs
    and check Redis cache (user:cache:{id}) before calling — only
    uncached IDs should appear in this request.

    IDs absent from the database are silently omitted from the response
    map — no error is raised for missing IDs. Maximum 50 IDs per request.
    """
    if not body.ids:
        return {"users": {}}

    # Deduplicate while preserving order to keep response deterministic
    unique_ids = list(dict.fromkeys(body.ids))

    result = await session.execute(select(User).where(User.id.in_(unique_ids)))
    users = result.scalars().all()

    return {"users": {str(u.id): _user_to_profile(u) for u in users}}
