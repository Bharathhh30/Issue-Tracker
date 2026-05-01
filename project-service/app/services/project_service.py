import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    DatabaseException,
    DatabaseIntegrityException,
    DuplicateKeyPrefixException,
    MemberAlreadyExistsException,
    NotProjectManagerException,
    ProjectAlreadyDeletedException,
    ProjectNotFoundException,
    ProjectRoleNotSeededException,
    RoleNotFoundException,
)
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
        raise NotProjectManagerException()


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
        raise DuplicateKeyPrefixException(key_prefix)

    try:
        project = await project_repo.create(
            name=name,
            description=description,
            key_prefix=key_prefix,
            owner_id=owner_id,
        )
    except DatabaseIntegrityException:
        # Race condition: another request inserted the same key_prefix between
        # our check and our insert.
        raise DuplicateKeyPrefixException(key_prefix)

    role = await member_repo.get_role_by_code("PROJECT_MANAGER")
    if not role:
        raise ProjectRoleNotSeededException()

    try:
        await member_repo.create_member(
            project_id=project.id,
            user_id=owner_id,
            role_id=role.id,
        )
    except DatabaseIntegrityException as e:
        raise MemberAlreadyExistsException(str(owner_id)) from e

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    await session.refresh(project)
    return project


async def list_user_projects(
    session: AsyncSession,
    user_id: uuid.UUID,
) -> list[Project]:
    project_repo = ProjectRepository(session)
    return await project_repo.get_by_user(user_id)


async def get_project(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> Project:
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project:
        raise ProjectNotFoundException(str(project_id))

    if project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    is_member = await member_repo.is_member(project_id, user_id)
    if not is_member:
        raise ProjectNotFoundException(str(project_id))

    return project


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
        raise ProjectNotFoundException(str(project_id))

    await _require_project_manager(member_repo, project_id, user_id)

    desc_value = _UNSET if description is ... else description

    try:
        project = await project_repo.update(project, name=name, description=desc_value)
    except DatabaseIntegrityException as e:
        raise DatabaseIntegrityException(
            detail=f"Update violates constraint: {e.detail}"
        ) from e

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    await session.refresh(project)
    return project


async def delete_project(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project:
        raise ProjectNotFoundException(str(project_id))

    await _require_project_manager(member_repo, project_id, user_id)

    if project.is_deleted:
        raise ProjectAlreadyDeletedException(str(project_id))

    await project_repo.soft_delete(project)

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e


async def add_member(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    role_id: uuid.UUID,
    current_user_id: uuid.UUID,
) -> ProjectMember:
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project:
        raise ProjectNotFoundException(str(project_id))

    await _require_project_manager(member_repo, project_id, current_user_id)

    existing = await member_repo.get_member(project_id, user_id)
    if existing:
        raise MemberAlreadyExistsException(str(user_id))

    role = await member_repo.get_role_by_id(role_id, project_id=project_id)
    if not role:
        raise RoleNotFoundException(str(role_id))

    try:
        member = await member_repo.create_member(
            project_id=project_id,
            user_id=user_id,
            role_id=role_id,
        )
    except DatabaseIntegrityException:
        # Race condition: member was added between our check and insert.
        raise MemberAlreadyExistsException(str(user_id))

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    await session.refresh(member, attribute_names=["role"])
    return member
