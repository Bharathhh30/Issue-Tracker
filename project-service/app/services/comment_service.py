import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    CannotEditCommentException,
    CommentNotFoundException,
    DatabaseException,
    IssueNotFoundException,
    ProjectNotFoundException,
)
from app.models.comment import Comment
from app.repositories.comment_repo import CommentRepository
from app.repositories.issue_repo import IssueRepository
from app.repositories.member_repo import MemberRepository
from app.repositories.project_repo import ProjectRepository


async def _require_membership(
    member_repo: MemberRepository,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    """Raise 404 (project not found) if user is not a member of the project."""
    is_member = await member_repo.is_member(project_id, user_id)
    if not is_member:
        raise ProjectNotFoundException(str(project_id))


async def _resolve_issue(
    session: AsyncSession,
    issue_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    """Verify issue exists (not soft-deleted), its project is active, and caller is a member."""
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


async def create_comment(
    session: AsyncSession,
    issue_id: uuid.UUID,
    author_id: uuid.UUID,
    content: str,
) -> Comment:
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
    return refreshed  # type: ignore[return-value]


async def list_comments(
    session: AsyncSession,
    issue_id: uuid.UUID,
    user_id: uuid.UUID,
    *,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Comment], int]:
    await _resolve_issue(session, issue_id, user_id)

    comment_repo = CommentRepository(session)
    return await comment_repo.get_by_issue(issue_id, limit=limit, offset=offset)


async def update_comment(
    session: AsyncSession,
    comment_id: uuid.UUID,
    user_id: uuid.UUID,
    content: str,
) -> Comment:
    comment_repo = CommentRepository(session)

    comment = await comment_repo.get_by_id(comment_id)
    if not comment:
        raise CommentNotFoundException(str(comment_id))

    # Verify the issue is still accessible and caller is a member
    await _resolve_issue(session, comment.issue_id, user_id)

    if comment.author_id != user_id:
        raise CannotEditCommentException()

    updated = await comment_repo.update(comment, content)

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    return updated


async def delete_comment(
    session: AsyncSession,
    comment_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    comment_repo = CommentRepository(session)

    comment = await comment_repo.get_by_id(comment_id)
    if not comment:
        raise CommentNotFoundException(str(comment_id))

    # Verify the issue is still accessible and caller is a member
    await _resolve_issue(session, comment.issue_id, user_id)

    if comment.author_id != user_id:
        raise CannotEditCommentException()

    await comment_repo.soft_delete(comment)

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e
