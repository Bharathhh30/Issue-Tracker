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

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.internal import BatchRequest, UserProfileResponse
from app.services import user_service

router = APIRouter(tags=["internal"])


@router.get("/internal/users/{user_id}", response_model=UserProfileResponse)
async def get_user_internal(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
) -> UserProfileResponse:
    """Fetch a single user profile by UUID for project-service enrichment.

    A 200 response with is_active=False means the user is soft-deactivated —
    callers MUST check this field before displaying the user.

    Raises:
        404 Not Found — no user exists with this UUID
    """
    return await user_service.get_user_internal(user_id, session)


@router.post("/internal/users/batch")
async def get_users_batch_internal(
    body: BatchRequest,
    session: AsyncSession = Depends(get_db),
) -> dict:
    """Fetch multiple user profiles in a single round-trip.

    IDs absent from the database are silently omitted. Maximum 50 IDs per request.
    """
    users = await user_service.get_users_batch_internal(body.ids, session)
    return {"users": users}
