import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, ProjectMember
from app.repositories.member_repo import MemberRepository
from app.repositories.project_repo import ProjectRepository


async def _require_project_manager(
    member_repo: MemberRepository,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    """Raise 403 if user is not a PROJECT_MANAGER of the given project."""
    member = await member_repo.get_member(project_id, user_id)
    if not member or member.role.code != "PROJECT_MANAGER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only project managers can perform this action.",
        )


async def create_project(
    session: AsyncSession,
    name: str,
    description: str | None,
    key_prefix: str,
    owner_id: uuid.UUID,
) -> Project:
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    existing = await project_repo.get_by_key_prefix(key_prefix)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Key prefix '{key_prefix}' is already in use.",
        )

    project = await project_repo.create(
        name=name,
        description=description,
        key_prefix=key_prefix,
        owner_id=owner_id,
    )

    role = await member_repo.get_role_by_code("PROJECT_MANAGER")
    if not role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="PROJECT_MANAGER role not found. Run migrations.",
        )

    await member_repo.create_member(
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
    project_repo = ProjectRepository(session)
    return await project_repo.get_by_user(user_id)


async def update_project(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    name: str | None = None,
    description: str | None = ...,  # type: ignore[assignment]
) -> Project:
    from app.repositories.project_repo import _UNSET

    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    await _require_project_manager(member_repo, project_id, user_id)

    desc_value = _UNSET if description is ... else description
    project = await project_repo.update(project, name=name, description=desc_value)
    await session.commit()
    await session.refresh(project)
    return project


async def add_member(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    role_code: str,
    current_user_id: uuid.UUID,
) -> ProjectMember:
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    await _require_project_manager(member_repo, project_id, current_user_id)

    existing = await member_repo.get_member(project_id, user_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this project.",
        )

    role = await member_repo.get_role_by_code(role_code, project_id=project_id)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Role '{role_code}' does not exist for this project. "
            "Create the role for this project first.",
        )

    member = await member_repo.create_member(
        project_id=project_id,
        user_id=user_id,
        role_id=role.id,
    )

    await session.commit()
    await session.refresh(member, attribute_names=["role"])
    return member
