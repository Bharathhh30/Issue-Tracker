import uuid
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    DatabaseException,
    InsufficientPermissionException,
    IssueNotFoundException,
    ProjectNotFoundException,
)
from app.models.issue import Issue, IssuePriority, IssueStatus
from app.repositories.issue_repo import _UNSET, IssueRepository
from app.repositories.member_repo import MemberRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.tag_repo import TagRepository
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
    action: str = "create_issue",
) -> None:
    """Raise 403 if the user's role does not have can_write_issues."""
    member = await member_repo.get_member(project_id, user_id)
    if not member:
        raise ProjectNotFoundException(str(project_id))
    if not member.role.can_write_issues:
        raise InsufficientPermissionException(action=action)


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
    existing_tag_ids: list[uuid.UUID] | None = None,
    new_tags: list[dict] | None = None,
) -> Issue:
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)
    issue_repo = IssueRepository(session)
    tag_repo = TagRepository(session)

    # Verify project exists and is not deleted
    project = await project_repo.get_by_id(project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    # Verify user has write permission
    await _require_write_permission(
        member_repo, project_id, reporter_id, action="create_issue"
    )

    # Resolve tags (validates existing IDs belong to project, creates new ones)
    resolved_tag_ids = await tag_repo.resolve_tags(
        existing_tag_ids, new_tags, project_id
    )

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
        tag_ids=resolved_tag_ids or None,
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

    # Re-query after commit so all selectinload chains (including IssueTag.tag)
    # are populated. session.refresh() does not load nested relationships.
    refreshed = await issue_repo.get_by_id(issue.id)
    return refreshed  # type: ignore[return-value]  # cannot be None — just created


async def get_issue_by_id(
    session: AsyncSession,
    issue_id: uuid.UUID,
    user_id: uuid.UUID,
) -> Issue:
    member_repo = MemberRepository(session)
    issue_repo = IssueRepository(session)
    project_repo = ProjectRepository(session)

    issue = await issue_repo.get_by_id(issue_id)
    if not issue:
        raise IssueNotFoundException(str(issue_id))

    # Verify the issue's project exists and is not deleted
    project = await project_repo.get_by_id(issue.project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(issue.project_id))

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


async def list_issues_filtered(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    *,
    status_id: uuid.UUID | None = None,
    priority_id: uuid.UUID | None = None,
    assignee_id: uuid.UUID | None = None,
    tag_ids: list[uuid.UUID] | None = None,
    search: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Issue], int]:
    """Return (issues, total_count) with optional filters and pagination.

    Verifies project existence and caller membership before querying.
    Enrichment (usernames) is handled by the route layer via resolve_usernames.
    """
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)
    issue_repo = IssueRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    await _require_membership(member_repo, project_id, user_id)

    return await issue_repo.filter_by_project(
        project_id,
        status_id=status_id,
        priority_id=priority_id,
        assignee_id=assignee_id,
        tag_ids=tag_ids or None,
        search=search,
        limit=limit,
        offset=offset,
    )


async def update_issue(
    session: AsyncSession,
    issue_id: uuid.UUID,
    user_id: uuid.UUID,
    title: str | None = None,
    description: str | None = _UNSET,
    status_id: uuid.UUID | None = None,
    priority_id: uuid.UUID | None = None,
    assignee_id: uuid.UUID | None = _UNSET,
    due_date: date | None = _UNSET,
    story_points: int | None = _UNSET,
    existing_tag_ids: list[uuid.UUID] | None = _UNSET,
    new_tags: list[dict] | None = _UNSET,
) -> Issue:
    member_repo = MemberRepository(session)
    issue_repo = IssueRepository(session)
    project_repo = ProjectRepository(session)
    tag_repo = TagRepository(session)

    # Fetch the issue (already filters is_deleted)
    issue = await issue_repo.get_by_id(issue_id)
    if not issue:
        raise IssueNotFoundException(str(issue_id))

    # Verify the issue's project is not deleted
    project = await project_repo.get_by_id(issue.project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(issue.project_id))

    # Verify user has write permission on the issue's project
    await _require_write_permission(
        member_repo, issue.project_id, user_id, action="update_issue"
    )

    # Resolve tags only if tag fields were explicitly provided by the caller
    tags_changed = existing_tag_ids is not _UNSET or new_tags is not _UNSET
    if tags_changed:
        _existing = existing_tag_ids if existing_tag_ids is not _UNSET else None
        _new = new_tags if new_tags is not _UNSET else None
        resolved_tag_ids: list[uuid.UUID] | object = await tag_repo.resolve_tags(
            _existing, _new, issue.project_id
        )
    else:
        resolved_tag_ids = _UNSET

    # Update the issue (only fields that were provided)
    updated_issue = await issue_repo.update(
        issue,
        title=title,
        description=description,
        status_id=status_id,
        priority_id=priority_id,
        assignee_id=assignee_id,
        due_date=due_date,
        story_points=story_points,
        tag_ids=resolved_tag_ids,
    )

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    # Re-query after commit so all selectinload chains (including IssueTag.tag)
    # are populated. session.refresh() does not load nested relationships.
    refreshed = await issue_repo.get_by_id(updated_issue.id)
    return refreshed  # type: ignore[return-value]  # cannot be None — just updated


async def delete_issue(
    session: AsyncSession,
    issue_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    member_repo = MemberRepository(session)
    issue_repo = IssueRepository(session)
    project_repo = ProjectRepository(session)

    # Fetch the issue (already filters is_deleted)
    issue = await issue_repo.get_by_id(issue_id)
    if not issue:
        raise IssueNotFoundException(str(issue_id))

    # Verify the issue's project is not deleted
    project = await project_repo.get_by_id(issue.project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(issue.project_id))

    # Verify user has write permission on the issue's project
    await _require_write_permission(
        member_repo, issue.project_id, user_id, action="delete_issue"
    )

    # Soft-delete
    await issue_repo.soft_delete(issue)

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e


async def get_all_statuses(session: AsyncSession) -> list[IssueStatus]:
    """Return all issue statuses ordered by sort_order. No auth required (read-only lookup)."""
    issue_repo = IssueRepository(session)
    return await issue_repo.get_all_statuses()


async def get_all_priorities(session: AsyncSession) -> list[IssuePriority]:
    """Return all issue priorities ordered by sort_order. No auth required (read-only lookup)."""
    issue_repo = IssueRepository(session)
    return await issue_repo.get_all_priorities()
