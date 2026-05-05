import uuid

from sqlalchemy import exists, or_, select
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.exceptions import (
    DatabaseConnectionException,
    DatabaseException,
    DatabaseIntegrityException,
)
from app.models.project import Project, ProjectMember, ProjectRole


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

    async def update_project_role(
        self,
        role: ProjectRole,
        *,
        label: str | None = None,
        can_write_issues: bool | None = None,
        can_delete_issues: bool | None = None,
    ) -> ProjectRole:
        try:
            if label is not None:
                role.label = label
            if can_write_issues is not None:
                role.can_write_issues = can_write_issues
            if can_delete_issues is not None:
                role.can_delete_issues = can_delete_issues
            await self.session.flush()
            await self.session.refresh(role)
            return role
        except IntegrityError as e:
            await self.session.rollback()
            raise DatabaseIntegrityException(detail=str(e.orig)) from e
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def create_project_role(
        self,
        project_id: uuid.UUID,
        code: str,
        label: str,
        *,
        can_write_issues: bool = False,
        can_delete_issues: bool = False,
        can_delete_project: bool = False,
    ) -> ProjectRole:
        """Create a project-scoped role (e.g. DEVELOPER, VIEWER) for a specific project."""
        try:
            role = ProjectRole(
                code=code,
                label=label,
                project_id=project_id,
                can_write_issues=can_write_issues,
                can_delete_issues=can_delete_issues,
                can_delete_project=can_delete_project,
            )
            self.session.add(role)
            await self.session.flush()
            await self.session.refresh(role)
            return role
        except IntegrityError as e:
            await self.session.rollback()
            raise DatabaseIntegrityException(detail=str(e.orig)) from e
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def get_roles_for_project(
        self,
        project_id: uuid.UUID,
    ) -> list[ProjectRole]:
        """Return the global PROJECT_MANAGER role plus all project-scoped roles.

        Global roles (project_id IS NULL) are restricted to just PROJECT_MANAGER;
        only DEVELOPER and VIEWER exist as project-scoped roles.
        Results are ordered with the global role first, then alphabetically by label.
        """
        try:
            stmt = (
                select(ProjectRole)
                .where(
                    or_(
                        ProjectRole.project_id.is_(None)
                        & (ProjectRole.code == "PROJECT_MANAGER"),
                        ProjectRole.project_id == project_id,
                    )
                )
                .order_by(
                    ProjectRole.project_id.is_(None).desc(),
                    ProjectRole.label,
                )
            )
            result = await self.session.execute(stmt)
            return list(result.scalars().all())
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def get_memberships_for_user(
        self,
        user_id: uuid.UUID,
    ) -> list[ProjectMember]:
        """Return all active (non-deleted project) memberships for a user.

        Eagerly loads role and project so callers can split into
        PM_projects vs member_projects without extra queries.
        """
        try:
            stmt = (
                select(ProjectMember)
                .join(Project, ProjectMember.project_id == Project.id)
                .options(
                    selectinload(ProjectMember.role),
                    selectinload(ProjectMember.project),
                )
                .where(
                    ProjectMember.user_id == user_id,
                    Project.is_deleted.is_(False),
                )
                .order_by(Project.created_at.desc())
            )
            result = await self.session.execute(stmt)
            return list(result.scalars().all())
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def update_member_role(
        self,
        member: ProjectMember,
        new_role_id: uuid.UUID,
    ) -> ProjectMember:
        try:
            member.role_id = new_role_id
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

    async def delete_member(
        self,
        member: ProjectMember,
    ) -> None:
        try:
            await self.session.delete(member)
            await self.session.flush()
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def get_all_members_for_project(
        self,
        project_id: uuid.UUID,
    ) -> list[ProjectMember]:
        """Return all members of a project, eagerly loading their roles."""
        try:
            result = await self.session.execute(
                select(ProjectMember)
                .options(selectinload(ProjectMember.role))
                .where(ProjectMember.project_id == project_id)
                .order_by(ProjectMember.joined_at),
            )
            return list(result.scalars().all())
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e
