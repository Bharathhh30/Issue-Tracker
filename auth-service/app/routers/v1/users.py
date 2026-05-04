"""User profile router — /api/v1/users/*.

JWT-protected endpoints for reading and updating the authenticated user's
own profile. All routes require a valid RS256 Bearer token.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies import get_current_user_id
from app.schemas.user import (
    UpdateProfileRequest,
    UserListResponse,
    UserMeResponse,
)
from app.services import user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=UserListResponse)
async def list_users(
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_db),
) -> dict:
    """Return all active users for assignee dropdown.

    Requires: valid Bearer token (authenticated user only).
    """
    users = await user_service.list_users(session)
    return {"data": users}


@router.get("/me", response_model=UserMeResponse)
async def get_me(
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_db),
) -> UserMeResponse:
    """Get the authenticated user's full profile.

    Raises:
        401 Unauthorized — missing or invalid JWT
        404 Not Found    — user record was deleted after the token was issued
    """
    return await user_service.get_profile(user_id, session)


@router.put("/me", response_model=UserMeResponse)
async def update_me(
    data: UpdateProfileRequest,
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_db),
) -> UserMeResponse:
    """Update the authenticated user's profile fields.

    All fields are optional — only provided (non-None) fields are written.
    Email and role_code require dedicated flows.

    Raises:
        401 Unauthorized  — missing or invalid JWT
        404 Not Found     — user record was deleted after the token was issued
        422 Unprocessable — invalid field value (e.g. empty timezone string)
    """
    return await user_service.update_profile(user_id, data, session)
