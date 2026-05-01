import uuid

from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.exceptions import (
    DatabaseConnectionException,
    DatabaseException,
    DatabaseIntegrityException,
)
from app.models.project import ProjectMember, ProjectRole


class MemberRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_role_by_code(
        self,
        code: str,
        project_id: uuid.UUID | None = None,
    ) -> ProjectRole | None:
        try:
            stmt = select(ProjectRole).where(ProjectRole.code == code)
            if project_id is not None:
                stmt = stmt.where(ProjectRole.project_id == project_id)
            else:
                stmt = stmt.where(ProjectRole.project_id.is_(None))
            result = await self.session.execute(stmt)
            return result.scalar_one_or_none()
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def get_role_by_id(
        self,
        role_id: uuid.UUID,
        project_id: uuid.UUID | None = None,
    ) -> ProjectRole | None:
        try:
            stmt = select(ProjectRole).where(ProjectRole.id == role_id)
            if project_id is not None:
                stmt = stmt.where(
                    (ProjectRole.project_id == project_id)
                    | (ProjectRole.project_id.is_(None))
                )
            result = await self.session.execute(stmt)
            return result.scalar_one_or_none()
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def create_member(
        self,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        role_id: uuid.UUID,
    ) -> ProjectMember:
        try:
            member = ProjectMember(
                project_id=project_id,
                user_id=user_id,
                role_id=role_id,
            )
            self.session.add(member)
            await self.session.flush()
            await self.session.refresh(member, attribute_names=["role"])
            return member
        except IntegrityError as e:
            await self.session.rollback()
            raise DatabaseIntegrityException(detail=str(e.orig)) from e
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def get_member(
        self,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> ProjectMember | None:
        try:
            result = await self.session.execute(
                select(ProjectMember)
                .options(selectinload(ProjectMember.role))
                .where(
                    ProjectMember.project_id == project_id,
                    ProjectMember.user_id == user_id,
                ),
            )
            return result.scalar_one_or_none()
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def is_member(
        self,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> bool:
        try:
            stmt = select(
                exists().where(
                    ProjectMember.project_id == project_id,
                    ProjectMember.user_id == user_id,
                )
            )
            result = await self.session.execute(stmt)
            return result.scalar_one()
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e
