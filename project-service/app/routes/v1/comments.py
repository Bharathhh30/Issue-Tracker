import uuid

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db.session import get_db
from app.dependencies.auth import CurrentUser, get_current_user
from app.redis.client import get_redis
from app.schemas.comment import CommentCreate, CommentResponse, CommentUpdate
from app.schemas.response import DataResponse, PaginatedResponse
from app.services import comment_service

router = APIRouter(tags=["comments"])


@router.post(
    "/issues/{issue_id}/comments",
    response_model=DataResponse[CommentResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_comment(
    issue_id: uuid.UUID,
    body: CommentCreate,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> DataResponse[CommentResponse]:
    """Add a comment to an issue.

    Requires the caller to be a member of the issue's project (any role).
    Returns 404 if the issue does not exist or caller is not a project member.
    """
    comment_out = await comment_service.create_comment(
        session,
        issue_id=issue_id,
        author_id=user.id,
        content=body.content,
        redis=redis,
        settings=settings,
    )
    return DataResponse(data=comment_out)


@router.get(
    "/issues/{issue_id}/comments",
    response_model=PaginatedResponse[CommentResponse],
)
async def list_comments(
    issue_id: uuid.UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> PaginatedResponse[CommentResponse]:
    """List comments for an issue in chronological order (oldest first).

    Requires the caller to be a member of the issue's project (any role).
    Returns 404 if the issue does not exist or caller is not a project member.

    Pagination:
    - `limit`  (1–100, default 20)
    - `offset` (default 0)
    """
    items, total = await comment_service.list_comments(
        session,
        issue_id=issue_id,
        user_id=user.id,
        redis=redis,
        settings=settings,
        limit=limit,
        offset=offset,
    )
    return PaginatedResponse(
        data=items,
        total=total,
        has_next=(offset + limit) < total,
    )


@router.patch(
    "/issues/{issue_id}/comments/{comment_id}",
    response_model=DataResponse[CommentResponse],
)
async def update_comment(
    issue_id: uuid.UUID,
    comment_id: uuid.UUID,
    body: CommentUpdate,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> DataResponse[CommentResponse]:
    """Edit a comment's content.

    Only the original author can edit their comment.
    Returns 404 if the comment does not exist or caller is not a project member.
    Returns 403 if the caller is not the comment author.
    """
    comment_out = await comment_service.update_comment(
        session,
        comment_id=comment_id,
        user_id=user.id,
        content=body.content,
        redis=redis,
        settings=settings,
    )
    return DataResponse(data=comment_out)


@router.delete(
    "/issues/{issue_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_comment(
    issue_id: uuid.UUID,
    comment_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> Response:
    """Soft-delete a comment.

    Only the original author can delete their comment.
    Returns 404 if the comment does not exist or caller is not a project member.
    Returns 403 if the caller is not the comment author.
    """
    await comment_service.delete_comment(session, comment_id, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
