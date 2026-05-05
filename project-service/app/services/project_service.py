import uuid
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    CannotModifySelfException,
    DatabaseException,
    DatabaseIntegrityException,
    DuplicateKeyPrefixException,
    MemberAlreadyExistsException,
    MemberNotFoundException,
    NotProjectManagerException,
    ProjectAlreadyDeletedException,
    ProjectNotFoundException,
    ProjectRoleNotSeededException,
    RoleNotFoundException,
)
from app.models.issue import Tag
from app.models.project import Project, ProjectMember, ProjectRole
from app.repositories.member_repo import MemberRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.tag_repo import TagRepository


@dataclass
class UserProjectsResult:
    """Structured result for the 'get projects for current user' endpoint."""

    pm_projects: list[Project] = field(default_factory=list)
    member_projects: list[Project] = field(default_factory=list)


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


async def get_projects_for_user(
    session: AsyncSession,
    user_id: uuid.UUID,
) -> UserProjectsResult:
    """Return all non-deleted projects the user belongs to, split by role.

    PM_projects  — projects where the user's role code is PROJECT_MANAGER.
    member_projects — projects where the user is a member but not PROJECT_MANAGER.
    Owner enrichment (owner_name) is handled by the router via resolve_usernames.
    """
    member_repo = MemberRepository(session)
    memberships = await member_repo.get_memberships_for_user(user_id)

    result = UserProjectsResult()
    for m in memberships:
        if m.role.code == "PROJECT_MANAGER":
            result.pm_projects.append(m.project)
        else:
            result.member_projects.append(m.project)

    return result


async def get_roles_for_project(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> list[ProjectRole]:
    """Return available roles for a project (global PM + project-scoped roles).

    Returns 404 if the project does not exist, is deleted, or the caller
    is not a member — consistent with all other project-scoped endpoints.
    """
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    is_member = await member_repo.is_member(project_id, user_id)
    if not is_member:
        raise ProjectNotFoundException(str(project_id))

    return await member_repo.get_roles_for_project(project_id)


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


async def create_role(
    session: AsyncSession,
    project_id: uuid.UUID,
    code: str,
    label: str,
    current_user_id: uuid.UUID,
    *,
    can_write_issues: bool = False,
    can_delete_issues: bool = False,
) -> ProjectRole:
    """Create a new project-scoped role. Requires PROJECT_MANAGER role."""
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    await _require_project_manager(member_repo, project_id, current_user_id)

    role = await member_repo.create_project_role(
        project_id,
        code,
        label,
        can_write_issues=can_write_issues,
        can_delete_issues=can_delete_issues,
    )

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    return role


async def update_role(
    session: AsyncSession,
    project_id: uuid.UUID,
    role_id: uuid.UUID,
    current_user_id: uuid.UUID,
    *,
    label: str | None = None,
    can_write_issues: bool | None = None,
    can_delete_issues: bool | None = None,
) -> ProjectRole:
    """Update a project-scoped role's label or permissions. Requires PROJECT_MANAGER.

    The global PROJECT_MANAGER role (project_id IS NULL) cannot be modified.
    """
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    await _require_project_manager(member_repo, project_id, current_user_id)

    role = await member_repo.get_role_by_id(role_id, project_id=project_id)
    # Only project-scoped roles (project_id IS NOT NULL) can be updated
    if not role or role.project_id is None:
        raise RoleNotFoundException(str(role_id))

    role = await member_repo.update_project_role(
        role,
        label=label,
        can_write_issues=can_write_issues,
        can_delete_issues=can_delete_issues,
    )

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    return role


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
    if not project or project.is_deleted:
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


async def update_member_role(
    session: AsyncSession,
    project_id: uuid.UUID,
    target_user_id: uuid.UUID,
    new_role_id: uuid.UUID,
    current_user_id: uuid.UUID,
) -> ProjectMember:
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    await _require_project_manager(member_repo, project_id, current_user_id)

    if target_user_id == current_user_id:
        raise CannotModifySelfException()

    member = await member_repo.get_member(project_id, target_user_id)
    if not member:
        raise MemberNotFoundException(str(target_user_id))

    role = await member_repo.get_role_by_id(new_role_id, project_id=project_id)
    if not role:
        raise RoleNotFoundException(str(new_role_id))

    member = await member_repo.update_member_role(member, new_role_id)

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e

    return member


async def remove_member(
    session: AsyncSession,
    project_id: uuid.UUID,
    target_user_id: uuid.UUID,
    current_user_id: uuid.UUID,
) -> None:
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    await _require_project_manager(member_repo, project_id, current_user_id)

    if target_user_id == current_user_id:
        raise CannotModifySelfException()

    member = await member_repo.get_member(project_id, target_user_id)
    if not member:
        raise MemberNotFoundException(str(target_user_id))

    await member_repo.delete_member(member)

    try:
        await session.commit()
    except Exception as e:
        await session.rollback()
        raise DatabaseException(detail=f"Commit failed: {e}") from e


async def get_project_tags(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> list[Tag]:
    """Return all tags belonging to a project.

    Caller must be a member of the project (any role).
    Returns 404 if the project does not exist, is deleted, or caller is not a member.
    """
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)
    tag_repo = TagRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    is_member = await member_repo.is_member(project_id, user_id)
    if not is_member:
        raise ProjectNotFoundException(str(project_id))

    return await tag_repo.get_all_by_project(project_id)


async def get_project_members(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> list[ProjectMember]:
    """Return all members of a project.

    Caller must be a member of the project (any role).
    Returns 404 if the project does not exist, is deleted, or caller is not a member.
    """
    project_repo = ProjectRepository(session)
    member_repo = MemberRepository(session)

    project = await project_repo.get_by_id(project_id)
    if not project or project.is_deleted:
        raise ProjectNotFoundException(str(project_id))

    is_member = await member_repo.is_member(project_id, user_id)
    if not is_member:
        raise ProjectNotFoundException(str(project_id))

    return await member_repo.get_all_members_for_project(project_id)
