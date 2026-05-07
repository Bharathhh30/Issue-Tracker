import uuid

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.exceptions import (
    CannotEditCommentException,
    CommentNotFoundException,
    DatabaseException,
    IssueNotFoundException,
    ProjectNotFoundException,
)
from app.repositories.comment_repo import CommentRepository
from app.repositories.issue_repo import IssueRepository
from app.repositories.member_repo import MemberRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.comment import CommentResponse
from app.services.user_enrichment import resolve_usernames


async def _require_membership(
    member_repo: MemberRepository,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    """Raise 404 if the caller is not a member of the given project."""
    is_member = await member_repo.is_member(project_id, user_id)
    if not is_member:
        raise ProjectNotFoundException(str(project_id))


async def _resolve_issue(
    session: AsyncSession,
    issue_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    """Guard: verify issue exists, its project is active, and caller is a member.

    Raises:
        IssueNotFoundException: if the issue does not exist or is soft-deleted.
        ProjectNotFoundException: if the project is deleted or caller is not a member.
    """
    issue_repo = IssueRepository(session)
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    issue = await issue_repo.get_by_id(issue_id)
    if not issue:
        raise IssueNotFoundException(str(issue_id))

    project = await project_repo.get_by_id(issue.project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(issue.project_id))

    await _require_membership(member_repo, issue.project_id, user_id)


async def _enrich(
    comment_out: CommentResponse, redis: Redis, settings: Settings
) -> CommentResponse:
    """Resolve author username and return an enriched CommentResponse."""
    usernames = await resolve_usernames({comment_out.author_id}, redis, settings)
    return comment_out.model_copy(
        update={"author_username": usernames.get(comment_out.author_id)}
    )


async def create_comment(
    session: AsyncSession,
    issue_id: uuid.UUID,
    author_id: uuid.UUID,
    content: str,
    redis: Redis,
    settings: Settings,
) -> CommentResponse:
    """Create a new comment on an issue and return an enriched response.

    Verifies that the issue exists, its project is active, and the caller
    is a project member before persisting the comment.

    Args:
        session: Active async database session.
        issue_id: UUID of the issue to comment on.
        author_id: UUID of the authenticated user creating the comment.
        content: Text content of the comment (1–10 000 chars).
        redis: Redis connection for username cache lookup.
        settings: Application settings (used for auth-service URL).

    Returns:
        Enriched CommentResponse with author_username resolved.

    Raises:
        IssueNotFoundException: if the issue does not exist.
        ProjectNotFoundException: if the project is deleted or caller is not a member.
        DatabaseException: if the commit fails.
    """
    await _resolve_issue(session, issue_id, author_id)

    comment_repo = CommentRepository(session)
    comment = await comment_repo.create(
        issue_id=issue_id,
        author_id=author_id,
        content=content,
    )

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    refreshed = await comment_repo.get_by_id(comment.id)
    comment_out = CommentResponse.model_validate(refreshed)
    return await _enrich(comment_out, redis, settings)


async def list_comments(
    session: AsyncSession,
    issue_id: uuid.UUID,
    user_id: uuid.UUID,
    redis: Redis,
    settings: Settings,
    *,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[CommentResponse], int]:
    """Return a paginated, enriched list of comments for an issue.

    Comments are returned in chronological order (oldest first).
    All author usernames are resolved in a single Redis + auth-service
    batch call for the whole page.

    Args:
        session: Active async database session.
        issue_id: UUID of the issue whose comments to list.
        user_id: UUID of the authenticated caller (membership check).
        redis: Redis connection for username cache.
        settings: Application settings.
        limit: Max comments to return (1–100).
        offset: Number of comments to skip.

    Returns:
        Tuple of (enriched CommentResponse list, total matching count).

    Raises:
        IssueNotFoundException: if the issue does not exist.
        ProjectNotFoundException: if the project is deleted or caller is not a member.
    """
    await _resolve_issue(session, issue_id, user_id)

    comment_repo = CommentRepository(session)
    comments, total = await comment_repo.get_by_issue(
        issue_id, limit=limit, offset=offset
    )

    # Resolve all author usernames in a single batch for the entire page
    all_author_ids = {c.author_id for c in comments}
    usernames = await resolve_usernames(all_author_ids, redis, settings)

    items = [
        CommentResponse.model_validate(c).model_copy(
            update={"author_username": usernames.get(c.author_id)}
        )
        for c in comments
    ]
    return items, total


async def update_comment(
    session: AsyncSession,
    comment_id: uuid.UUID,
    user_id: uuid.UUID,
    content: str,
    redis: Redis,
    settings: Settings,
) -> CommentResponse:
    """Update the content of an existing comment and return an enriched response.

    Only the original author may edit their comment.

    Args:
        session: Active async database session.
        comment_id: UUID of the comment to update.
        user_id: UUID of the authenticated caller.
        content: New text content (1–10 000 chars).
        redis: Redis connection for username cache.
        settings: Application settings.

    Returns:
        Enriched CommentResponse with updated content and author_username.

    Raises:
        CommentNotFoundException: if the comment does not exist or is soft-deleted.
        IssueNotFoundException: if the parent issue does not exist.
        ProjectNotFoundException: if the project is deleted or caller is not a member.
        CannotEditCommentException: if the caller is not the comment author.
        DatabaseException: if the commit fails.
    """
    comment_repo = CommentRepository(session)

    comment = await comment_repo.get_by_id(comment_id)
    if not comment:
        raise CommentNotFoundException(str(comment_id))

    await _resolve_issue(session, comment.issue_id, user_id)

    if comment.author_id != user_id:
        raise CannotEditCommentException()

    updated = await comment_repo.update(comment, content)

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    comment_out = CommentResponse.model_validate(updated)
    return await _enrich(comment_out, redis, settings)


async def delete_comment(
    session: AsyncSession,
    comment_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    """Soft-delete a comment.

    Only the original author may delete their comment.

    Args:
        session: Active async database session.
        comment_id: UUID of the comment to delete.
        user_id: UUID of the authenticated caller.

    Raises:
        CommentNotFoundException: if the comment does not exist or is already deleted.
        IssueNotFoundException: if the parent issue does not exist.
        ProjectNotFoundException: if the project is deleted or caller is not a member.
        CannotEditCommentException: if the caller is not the comment author.
        DatabaseException: if the commit fails.
    """
    comment_repo = CommentRepository(session)

    comment = await comment_repo.get_by_id(comment_id)
    if not comment:
        raise CommentNotFoundException(str(comment_id))

    await _resolve_issue(session, comment.issue_id, user_id)

    if comment.author_id != user_id:
        raise CannotEditCommentException()

    await comment_repo.soft_delete(comment)

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e
