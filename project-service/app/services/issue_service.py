import uuid
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    DatabaseException,
    InsufficientPermissionException,
    IssueNotFoundException,
    ProjectNotFoundException,
)
from app.models.issue import Issue
from app.repositories.issue_repo import IssueRepository
from app.repositories.member_repo import MemberRepository
from app.repositories.project_repo import ProjectRepository
from app.services.key_gen import generate_issue_key


async def _require_membership(
    member_repo: MemberRepository,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    """Raise 404 (project not found) if user is not a member of the project."""
    is_member = await member_repo.is_member(project_id, user_id)
    if not is_member:
        raise ProjectNotFoundException(str(project_id))


async def _require_write_permission(
    member_repo: MemberRepository,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    """Raise 403 if the user's role does not have can_write_issues."""
    member = await member_repo.get_member(project_id, user_id)
    if not member:
        raise ProjectNotFoundException(str(project_id))
    if not member.role.can_write_issues:
        raise InsufficientPermissionException(action="create_issue")


async def create_issue(
    session: AsyncSession,
    project_id: uuid.UUID,
    title: str,
    description: str | None,
    status_id: uuid.UUID,
    priority_id: uuid.UUID,
    reporter_id: uuid.UUID,
    assignee_id: uuid.UUID | None = None,
    due_date: date | None = None,
    story_points: int | None = None,
    tag_ids: list[uuid.UUID] | None = None,
) -> Issue:
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)
    issue_repo = IssueRepository(session)

    # Verify project exists and is not deleted
    project = await project_repo.get_by_id(project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    # Verify user has write permission
    await _require_write_permission(member_repo, project_id, reporter_id)

    # Create the issue
    issue = await issue_repo.create(
        project_id=project_id,
        title=title,
        description=description,
        status_id=status_id,
        priority_id=priority_id,
        reporter_id=reporter_id,
        assignee_id=assignee_id,
        due_date=due_date,
        story_points=story_points,
        tag_ids=tag_ids,
    )

    # Generate issue key atomically
    issue_key = await generate_issue_key(session, project_id, project.key_prefix)
    issue.issue_key = issue_key
    await session.flush()

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    await session.refresh(issue, attribute_names=["status", "priority", "tags"])
    return issue


async def get_issue_by_id(
    session: AsyncSession,
    issue_id: uuid.UUID,
    user_id: uuid.UUID,
) -> Issue:
    member_repo = MemberRepository(session)
    issue_repo = IssueRepository(session)

    issue = await issue_repo.get_by_id(issue_id)
    if not issue:
        raise IssueNotFoundException(str(issue_id))

    # Verify user is a member of the issue's project
    await _require_membership(member_repo, issue.project_id, user_id)

    return issue


async def list_issues_by_project(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> list[Issue]:
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)
    issue_repo = IssueRepository(session)

    # Verify project exists and is not deleted
    project = await project_repo.get_by_id(project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    # Verify user is a member of the project
    await _require_membership(member_repo, project_id, user_id)

    return await issue_repo.get_by_project(project_id)


async def update_issue(
    session: AsyncSession,
    issue_id: uuid.UUID,
    user_id: uuid.UUID,
    title: str | None = None,
    description=None,
    status_id: uuid.UUID | None = None,
    priority_id: uuid.UUID | None = None,
    assignee_id=None,
    due_date=None,
    story_points=None,
    tag_ids=None,
) -> Issue:
    from app.repositories.issue_repo import _UNSET

    member_repo = MemberRepository(session)
    issue_repo = IssueRepository(session)

    # Fetch the issue (already filters is_deleted)
    issue = await issue_repo.get_by_id(issue_id)
    if not issue:
        raise IssueNotFoundException(str(issue_id))

    # Verify user has write permission on the issue's project
    await _require_write_permission(member_repo, issue.project_id, user_id)

    # Update the issue (only fields that were provided)
    updated_issue = await issue_repo.update(
        issue,
        title=title,
        description=description if description is not _UNSET else _UNSET,
        status_id=status_id,
        priority_id=priority_id,
        assignee_id=assignee_id if assignee_id is not _UNSET else _UNSET,
        due_date=due_date if due_date is not _UNSET else _UNSET,
        story_points=story_points if story_points is not _UNSET else _UNSET,
        tag_ids=tag_ids if tag_ids is not _UNSET else _UNSET,
    )

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    await session.refresh(
        updated_issue, attribute_names=["status", "priority", "tags"]
    )
    return updated_issue


async def delete_issue(
    session: AsyncSession,
    issue_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    member_repo = MemberRepository(session)
    issue_repo = IssueRepository(session)

    # Fetch the issue (already filters is_deleted)
    issue = await issue_repo.get_by_id(issue_id)
    if not issue:
        raise IssueNotFoundException(str(issue_id))

    # Verify user has write permission on the issue's project
    await _require_write_permission(member_repo, issue.project_id, user_id)

    # Soft-delete
    await issue_repo.soft_delete(issue)

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e
