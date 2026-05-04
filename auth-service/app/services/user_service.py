"""User profile business logic — profile retrieval, updates, and internal enrichment."""

import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.user_repo import UserRepository
from app.schemas.internal import UserProfileResponse
from app.schemas.user import UpdateProfileRequest, UserMeResponse


async def get_profile(user_id_str: str, session: AsyncSession) -> UserMeResponse:
    """Fetch the authenticated user's full profile by their JWT subject claim.

    Args:
        user_id_str: The `sub` claim string from the JWT (UUID format).
        session: Active AsyncSession.

    Returns:
        Populated UserMeResponse.

    Raises:
        401 Unauthorized — user_id_str is not a valid UUID.
        404 Not Found    — user record no longer exists.
    """
    try:
        uid = uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject.",
        )

    user = await UserRepository(session).get_by_id(uid)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )
    return UserMeResponse.from_user(user)


async def update_profile(
    user_id_str: str,
    data: UpdateProfileRequest,
    session: AsyncSession,
) -> UserMeResponse:
    """Apply a partial update to the authenticated user's profile.

    Only fields explicitly provided (non-None) in the request are written.
    Email and role_code are excluded from updates — they require dedicated flows.

    Args:
        user_id_str: The `sub` claim string from the JWT (UUID format).
        data: Validated partial update request.
        session: Active AsyncSession.

    Returns:
        Updated UserMeResponse.

    Raises:
        401 Unauthorized — user_id_str is not a valid UUID.
        404 Not Found    — user record no longer exists.
    """
    try:
        uid = uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject.",
        )

    repo = UserRepository(session)
    user = await repo.get_by_id(uid)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    updates: dict[str, Any] = {
        k: v for k, v in data.model_dump().items() if v is not None
    }
    if updates:
        user = await repo.update(user, **updates)
        await session.commit()

    return UserMeResponse.from_user(user)


async def list_users(session: AsyncSession) -> list[dict]:
    """Return all active users for assignee selection.

    Args:
        session: Active AsyncSession.

    Returns:
        List of dicts with id, username, and display_name.
    """
    users = await UserRepository(session).get_all_active()
    return [
        {
            "id": str(u.id),
            "username": u.username,
            "display_name": u.display_name,
        }
        for u in users
    ]


async def get_user_internal(
    user_id: uuid.UUID,
    session: AsyncSession,
) -> UserProfileResponse:
    """Fetch a single lightweight user profile for project-service enrichment.

    Returns the profile even if the user is deactivated (is_active=False).
    Callers must check is_active before using the record.

    Args:
        user_id: The user's UUID.
        session: Active AsyncSession.

    Returns:
        UserProfileResponse matching the inter-service contract.

    Raises:
        404 Not Found — no user exists with this UUID.
    """
    user = await UserRepository(session).get_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )
    return UserProfileResponse(
        id=str(user.id),
        username=user.username,
        display_name=user.display_name,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
    )


async def get_users_batch_internal(
    ids: list[uuid.UUID],
    session: AsyncSession,
) -> dict[str, UserProfileResponse]:
    """Fetch multiple user profiles in a single round-trip for project-service.

    Deduplicates input IDs before querying. IDs not found in the database
    are silently omitted — no error is raised for missing records.

    Args:
        ids: List of user UUIDs (max 50, deduplicated by caller or here).
        session: Active AsyncSession.

    Returns:
        Dict mapping UUID string → UserProfileResponse for all found users.
    """
    unique_ids = list(dict.fromkeys(ids))
    users = await UserRepository(session).get_by_ids(unique_ids)
    return {
        str(u.id): UserProfileResponse(
            id=str(u.id),
            username=u.username,
            display_name=u.display_name,
            avatar_url=u.avatar_url,
            is_active=u.is_active,
        )
        for u in users
    }
