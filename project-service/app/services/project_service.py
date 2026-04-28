import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, ProjectMember
from app.repositories import member_repo, project_repo


async def create_project(
    session: AsyncSession,
    name: str,
    description: str | None,
    key_prefix: str,
    owner_id: uuid.UUID,
) -> Project:
    existing = await project_repo.get_project_by_key_prefix(session, key_prefix)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Key prefix '{key_prefix}' is already in use.",
        )

    project = await project_repo.create_project(
        session,
        name=name,
        description=description,
        key_prefix=key_prefix,
        owner_id=owner_id,
    )

    role = await member_repo.get_role_by_code(session, "PROJECT_MANAGER")
    if not role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="PROJECT_MANAGER role not found. Run migrations.",
        )

    await member_repo.create_member(
        session,
        project_id=project.id,
        user_id=owner_id,
        role_id=role.id,
    )

    await session.commit()
    await session.refresh(project)
    return project


async def list_user_projects(
    session: AsyncSession,
    user_id: uuid.UUID,
) -> list[Project]:
    return await project_repo.get_projects_by_user(session, user_id)


async def add_member(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    role_code: str,
) -> ProjectMember:
    project = await project_repo.get_project_by_id(session, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    existing = await member_repo.get_member(session, project_id, user_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this project.",
        )

    role = await member_repo.get_role_by_code(session, role_code, project_id=project_id)
    if not role:
        role = await member_repo.get_role_by_code(session, role_code)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Role '{role_code}' does not exist.",
        )

    member = await member_repo.create_member(
        session,
        project_id=project_id,
        user_id=user_id,
        role_id=role.id,
    )

    await session.commit()
    await session.refresh(member, attribute_names=["role"])
    return member
