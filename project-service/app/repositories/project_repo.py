import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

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

    async def get_by_id(self, project_id: uuid.UUID) -> Project | None:
        result = await self.session.execute(
            select(Project).where(Project.id == project_id),
        )
        return result.scalar_one_or_none()

    async def get_by_key_prefix(self, key_prefix: str) -> Project | None:
        result = await self.session.execute(
            select(Project).where(Project.key_prefix == key_prefix),
        )
        return result.scalar_one_or_none()

    async def update(
        self,
        project: Project,
        name: str | None = None,
        description: str | None = _UNSET,
    ) -> Project:
        if name is not None:
            project.name = name
        if description is not _UNSET:
            project.description = description
        await self.session.flush()
        await self.session.refresh(project)
        return project

    async def get_by_user(self, user_id: uuid.UUID) -> list[Project]:
        result = await self.session.execute(
            select(Project)
            .where(Project.owner_id == user_id, ~Project.is_archived)
            .order_by(Project.created_at.desc()),
        )
        return list(result.scalars().all())
