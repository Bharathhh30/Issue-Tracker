import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.exceptions import (
    DatabaseConnectionException,
    DatabaseException,
    DatabaseIntegrityException,
)
from app.models.issue import Issue, IssuePriority, IssueStatus, IssueTag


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
        tags: list[str] | None = None,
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

            if tags:
                for tag_value in tags:
                    issue_tag = IssueTag(issue_id=issue.id, tag=tag_value)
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

    async def get_by_id(self, issue_id: uuid.UUID) -> Issue | None:
        try:
            result = await self.session.execute(
                select(Issue)
                .options(
                    selectinload(Issue.status),
                    selectinload(Issue.priority),
                    selectinload(Issue.tags),
                )
                .where(Issue.id == issue_id),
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
                    selectinload(Issue.tags),
                )
                .where(Issue.project_id == project_id)
                .order_by(Issue.created_at.desc()),
            )
            return list(result.scalars().all())
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def get_status_by_code(self, code: str) -> IssueStatus | None:
        try:
            result = await self.session.execute(
                select(IssueStatus).where(IssueStatus.code == code)
            )
            return result.scalar_one_or_none()
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def get_priority_by_code(self, code: str) -> IssuePriority | None:
        try:
            result = await self.session.execute(
                select(IssuePriority).where(IssuePriority.code == code)
            )
            return result.scalar_one_or_none()
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e
