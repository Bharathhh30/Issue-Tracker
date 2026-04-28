import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project


async def create_project(
    session: AsyncSession,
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
    session.add(project)
    await session.flush()
    await session.refresh(project)
    return project


async def get_project_by_id(
    session: AsyncSession,
    project_id: uuid.UUID,
) -> Project | None:
    result = await session.execute(
        select(Project).where(Project.id == project_id),
    )
    return result.scalar_one_or_none()


async def get_project_by_key_prefix(
    session: AsyncSession,
    key_prefix: str,
) -> Project | None:
    result = await session.execute(
        select(Project).where(Project.key_prefix == key_prefix),
    )
    return result.scalar_one_or_none()


async def get_projects_by_user(
    session: AsyncSession,
    user_id: uuid.UUID,
) -> list[Project]:
    result = await session.execute(
        select(Project)
        .where(Project.owner_id == user_id)
        .order_by(Project.created_at.desc()),
    )
    return list(result.scalars().all())
