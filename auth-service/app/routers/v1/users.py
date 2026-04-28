"""User profile router — /api/v1/users/*.

JWT-protected endpoints for reading and updating the authenticated user's
own profile. All routes require a valid RS256 Bearer token.
"""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies import get_current_user_id
from app.repositories.user_repo import UserRepository
from app.schemas.user import UpdateProfileRequest, UserMeResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserMeResponse)
async def get_me(
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_db),
) -> UserMeResponse:
    """Get the authenticated user's full profile.

    Requires a valid RS256 Bearer token in the Authorization header.
    Returns profile fields including the platform role label resolved
    from the platform_roles lookup table seed data.

    Raises:
        401 Unauthorized — missing or invalid JWT
        404 Not Found    — user record was deleted after the token was issued
    """
    try:
        uid = uuid.UUID(user_id)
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


@router.put("/me", response_model=UserMeResponse)
async def update_me(
    data: UpdateProfileRequest,
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_db),
) -> UserMeResponse:
    """Update the authenticated user's profile fields.

    All fields are optional — only provided (non-None) fields are written.
    Email and role_code are intentionally excluded and require dedicated flows.

    Raises:
        401 Unauthorized — missing or invalid JWT
        404 Not Found    — user record was deleted after the token was issued
        422 Unprocessable — invalid field value (e.g. empty timezone string)
    """
    try:
        uid = uuid.UUID(user_id)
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

    # Only pass fields that were explicitly set in the request body
    updates: dict[str, Any] = {
        k: v for k, v in data.model_dump().items() if v is not None
    }
    if updates:
        user = await repo.update(user, **updates)
        await session.commit()

    return UserMeResponse.from_user(user)
