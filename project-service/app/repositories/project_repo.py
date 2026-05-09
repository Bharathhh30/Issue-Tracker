import uuid
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    DatabaseConnectionException,
    DatabaseException,
    DatabaseIntegrityException,
)
from app.models.project import Project

_UNSET: Any = object()  # sentinel to distinguish "not provided" from None


class ProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        name: str,
        description: str | None,
        key_prefix: str,
        owner_id: uuid.UUID,
    ) -> Project:
        try:
            project = Project(
                name=name,
                description=description,
                key_prefix=key_prefix,
                owner_id=owner_id,
            )
            self.session.add(project)
            await self.session.flush()
            await self.session.refresh(project)
            return project
        except IntegrityError as e:
            await self.session.rollback()
            raise DatabaseIntegrityException(detail=str(e.orig)) from e
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def get_by_id(self, project_id: uuid.UUID) -> Project | None:
        try:
            result = await self.session.execute(
                select(Project).where(Project.id == project_id),
            )
            return result.scalar_one_or_none()
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def get_by_key_prefix(self, key_prefix: str) -> Project | None:
        try:
            result = await self.session.execute(
                select(Project).where(Project.key_prefix == key_prefix),
            )
            return result.scalar_one_or_none()
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def update(
        self,
        project: Project,
        name: str | None = None,
        description: str | None = _UNSET,
    ) -> Project:
        try:
            if name is not None:
                project.name = name
            if description is not _UNSET:
                project.description = description
            await self.session.flush()
            await self.session.refresh(project)
            return project
        except IntegrityError as e:
            await self.session.rollback()
            raise DatabaseIntegrityException(detail=str(e.orig)) from e
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def soft_delete(self, project: Project) -> Project:
        try:
            project.is_deleted = True
            await self.session.flush()
            await self.session.refresh(project)
            return project
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def get_by_user(self, user_id: uuid.UUID) -> list[Project]:
        try:
            result = await self.session.execute(
                select(Project)
                .where(Project.owner_id == user_id, ~Project.is_deleted)
                .order_by(Project.created_at.desc()),
            )
            return list(result.scalars().all())
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def increment_issue_seq(self, project_id: uuid.UUID) -> int:
        """Atomically increment issue_seq and return the new value.

        Uses UPDATE ... RETURNING to avoid race conditions.
        """
        try:
            stmt = (
                update(Project)
                .where(Project.id == project_id)
                .values(issue_seq=Project.issue_seq + 1)
                .returning(Project.issue_seq)
            )
            result = await self.session.execute(stmt)
            new_seq = result.scalar_one()
            return new_seq
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e
