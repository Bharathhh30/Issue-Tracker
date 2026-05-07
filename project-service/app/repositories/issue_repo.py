import uuid
from datetime import date
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.exceptions import (
    DatabaseConnectionException,
    DatabaseException,
    DatabaseIntegrityException,
)
from app.models.issue import (
    Issue,
    IssuePriority,
    IssueStatus,
    IssueTag,
    Tag,
)

_UNSET: Any = object()  # sentinel to distinguish "not provided" from None


class IssueRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        project_id: uuid.UUID,
        title: str,
        description: str | None,
        status_id: uuid.UUID,
        priority_id: uuid.UUID,
        reporter_id: uuid.UUID,
        assignee_id: uuid.UUID | None = None,
        due_date=None,
        story_points: int | None = None,
        tag_ids: list[uuid.UUID] | None = None,
    ) -> Issue:
        try:
            issue = Issue(
                project_id=project_id,
                title=title,
                description=description,
                status_id=status_id,
                priority_id=priority_id,
                reporter_id=reporter_id,
                assignee_id=assignee_id,
                due_date=due_date,
                story_points=story_points,
            )
            self.session.add(issue)
            await self.session.flush()

            if tag_ids:
                for tag_id in tag_ids:
                    issue_tag = IssueTag(issue_id=issue.id, tag_id=tag_id)
                    self.session.add(issue_tag)
                await self.session.flush()

            # Return the issue as-is; the service re-queries via get_by_id()
            # after commit to populate all selectinload chains (including
            # the nested IssueTag.tag relationship).
            return issue
        except IntegrityError as e:
            await self.session.rollback()
            raise DatabaseIntegrityException(detail=str(e.orig)) from e
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def get_by_id(self, issue_id: uuid.UUID) -> Issue | None:
        try:
            result = await self.session.execute(
                select(Issue)
                .options(
                    selectinload(Issue.status),
                    selectinload(Issue.priority),
                    selectinload(Issue.tags).selectinload(IssueTag.tag),
                )
                .where(Issue.id == issue_id, Issue.is_deleted.is_(False)),
            )
            return result.scalar_one_or_none()
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def get_by_project(self, project_id: uuid.UUID) -> list[Issue]:
        try:
            result = await self.session.execute(
                select(Issue)
                .options(
                    selectinload(Issue.status),
                    selectinload(Issue.priority),
                    selectinload(Issue.tags).selectinload(IssueTag.tag),
                )
                .where(Issue.project_id == project_id, Issue.is_deleted.is_(False))
                .order_by(Issue.created_at.desc()),
            )
            return list(result.scalars().all())
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def filter_by_project(
        self,
        project_id: uuid.UUID,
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

        Filters are ANDed together. `tag_ids` uses ANY-match (at least one tag
        must match). `search` is a case-insensitive LIKE on title, description,
        and tag names. Returns total matching count so the caller can compute
        has_next without a separate call.
        """
        try:
            base_where = [
                Issue.project_id == project_id,
                Issue.is_deleted.is_(False),
            ]

            if status_id is not None:
                base_where.append(Issue.status_id == status_id)
            if priority_id is not None:
                base_where.append(Issue.priority_id == priority_id)
            if assignee_id is not None:
                base_where.append(Issue.assignee_id == assignee_id)
            if tag_ids:
                # ANY match: issue must have at least one of the given tags
                tag_subq = (
                    select(IssueTag.issue_id)
                    .where(IssueTag.tag_id.in_(tag_ids))
                    .correlate(Issue)
                )
                base_where.append(Issue.id.in_(tag_subq))
            if search is not None:
                pattern = f"%{search}%"
                # Subquery: issue has a tag whose name matches the search term
                tag_name_subq = (
                    select(IssueTag.issue_id)
                    .join(Tag, Tag.id == IssueTag.tag_id)
                    .where(Tag.name.ilike(pattern))
                    .correlate(Issue)
                )
                base_where.append(
                    Issue.title.ilike(pattern)
                    | Issue.description.ilike(pattern)
                    | Issue.id.in_(tag_name_subq)
                )

            # Total count (no limit/offset)
            count_result = await self.session.execute(
                select(func.count()).select_from(Issue).where(*base_where)
            )
            total: int = count_result.scalar_one()

            # Paginated rows
            rows_result = await self.session.execute(
                select(Issue)
                .options(
                    selectinload(Issue.status),
                    selectinload(Issue.priority),
                    selectinload(Issue.tags).selectinload(IssueTag.tag),
                )
                .where(*base_where)
                .order_by(Issue.created_at.desc())
                .limit(limit)
                .offset(offset),
            )
            issues = list(rows_result.scalars().all())
            return issues, total
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def update(
        self,
        issue: Issue,
        title: str | None = None,
        description: str | None = _UNSET,
        status_id: uuid.UUID | None = None,
        priority_id: uuid.UUID | None = None,
        assignee_id: uuid.UUID | None = _UNSET,
        due_date: date | None = _UNSET,
        story_points: int | None = _UNSET,
        tag_ids: list[uuid.UUID] | None = _UNSET,
    ) -> Issue:
        try:
            if title is not None:
                issue.title = title
            if description is not _UNSET:
                issue.description = description
            if status_id is not None:
                issue.status_id = status_id
            if priority_id is not None:
                issue.priority_id = priority_id
            if assignee_id is not _UNSET:
                issue.assignee_id = assignee_id
            if due_date is not _UNSET:
                issue.due_date = due_date
            if story_points is not _UNSET:
                issue.story_points = story_points
            if tag_ids is not _UNSET:
                # Replace all tags: delete existing, add new
                issue.tags.clear()
                await self.session.flush()
                if tag_ids:
                    for tag_id in tag_ids:
                        issue_tag = IssueTag(issue_id=issue.id, tag_id=tag_id)
                        self.session.add(issue_tag)

            await self.session.flush()
            await self.session.refresh(
                issue, attribute_names=["status", "priority", "tags"]
            )
            return issue
        except IntegrityError as e:
            await self.session.rollback()
            raise DatabaseIntegrityException(detail=str(e.orig)) from e
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def soft_delete(self, issue: Issue) -> Issue:
        try:
            issue.is_deleted = True
            await self.session.flush()
            await self.session.refresh(issue)
            return issue
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def get_all_statuses(self) -> list[IssueStatus]:
        """Return all issue statuses ordered by sort_order."""
        try:
            result = await self.session.execute(
                select(IssueStatus).order_by(IssueStatus.sort_order)
            )
            return list(result.scalars().all())
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def get_all_priorities(self) -> list[IssuePriority]:
        """Return all issue priorities ordered by sort_order."""
        try:
            result = await self.session.execute(
                select(IssuePriority).order_by(IssuePriority.sort_order)
            )
            return list(result.scalars().all())
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e
