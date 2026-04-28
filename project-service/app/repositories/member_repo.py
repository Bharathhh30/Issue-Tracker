import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import ProjectMember, ProjectRole


async def get_role_by_code(
    session: AsyncSession,
    code: str,
) -> ProjectRole | None:
    result = await session.execute(
        select(ProjectRole).where(ProjectRole.code == code),
    )
    return result.scalar_one_or_none()


async def create_member(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    role_id: uuid.UUID,
) -> ProjectMember:
    member = ProjectMember(
        project_id=project_id,
        user_id=user_id,
        role_id=role_id,
    )
    session.add(member)
    await session.flush()
    await session.refresh(member, attribute_names=["role"])
    return member


async def get_member(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> ProjectMember | None:
    result = await session.execute(
        select(ProjectMember)
        .options(selectinload(ProjectMember.role))
        .where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        ),
    )
    return result.scalar_one_or_none()
