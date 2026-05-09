import uuid

from fastapi import APIRouter, Depends, Response, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db.session import get_db
from app.dependencies.auth import CurrentUser, get_current_user
from app.redis.client import get_redis
from app.schemas.issue import TagResponse
from app.schemas.project import (
    AddMemberRequest,
    CreateRoleRequest,
    ProjectCreate,
    ProjectListResponse,
    ProjectMemberResponse,
    ProjectResponse,
    ProjectRoleResponse,
    ProjectSummaryResponse,
    ProjectUpdate,
    UpdateMemberRoleRequest,
    UpdateRoleRequest,
    UserProjectsResponse,
)
from app.schemas.response import DataResponse
from app.services import project_service
from app.services.user_enrichment import resolve_usernames

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "",
    response_model=DataResponse[ProjectResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_project(
    body: ProjectCreate,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[ProjectResponse]:
    """Create a new project. The caller becomes PROJECT_MANAGER."""
    project = await project_service.create_project(
        session,
        name=body.name,
        description=body.description,
        key_prefix=body.key_prefix,
        owner_id=user.id,
    )
    return DataResponse(data=ProjectResponse.model_validate(project))


@router.get(
    "",
    response_model=DataResponse[list[ProjectListResponse]],
)
async def list_projects(
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[list[ProjectListResponse]]:
    """List all projects owned by the authenticated user."""
    projects = await project_service.list_user_projects(session, user.id)
    return DataResponse(data=[ProjectListResponse.model_validate(p) for p in projects])


@router.get(
    "/me",
    response_model=DataResponse[UserProjectsResponse],
)
async def get_my_projects(
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> DataResponse[UserProjectsResponse]:
    """Return all non-deleted projects the authenticated user belongs to.

    Response shape:
    - `pm_projects`     — projects where caller is PROJECT_MANAGER
    - `member_projects` — projects where caller is a member but not PM

    Each project entry includes id, name, description, created_at, owner_id,
    and owner_name (resolved from auth-service via Redis cache).
    """
    result = await project_service.get_projects_for_user(session, user.id)

    all_projects = result.pm_projects + result.member_projects
    # Include the caller's own ID so we can resolve their username in the same batch.
    ids_to_resolve = {p.owner_id for p in all_projects} | {user.id}
    resolved = await resolve_usernames(ids_to_resolve, redis, settings)

    def _build(projects: list) -> list[ProjectSummaryResponse]:
        return [
            ProjectSummaryResponse.model_validate(p).model_copy(
                update={"owner_name": resolved.get(p.owner_id)}
            )
            for p in projects
        ]

    return DataResponse(
        data=UserProjectsResponse(
            user_id=user.id,
            username=resolved.get(user.id),
            pm_projects=_build(result.pm_projects),
            member_projects=_build(result.member_projects),
        )
    )


@router.get(
    "/{project_id}",
    response_model=DataResponse[ProjectResponse],
)
async def get_project(
    project_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[ProjectResponse]:
    """Get a single project by ID. The caller must be a member. Returns 404 if not found."""
    project = await project_service.get_project(session, project_id, user.id)
    return DataResponse(data=ProjectResponse.model_validate(project))


@router.patch(
    "/{project_id}",
    response_model=DataResponse[ProjectResponse],
)
async def update_project(
    project_id: uuid.UUID,
    body: ProjectUpdate,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[ProjectResponse]:
    """Update a project's name and/or description. Requires PROJECT_MANAGER role."""
    update_data = body.model_dump(exclude_unset=True)
    project = await project_service.update_project(
        session,
        project_id=project_id,
        user_id=user.id,
        name=update_data.get("name"),
        description=update_data.get("description", ...),
    )
    return DataResponse(data=ProjectResponse.model_validate(project))


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_project(
    project_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> Response:
    """Soft-delete a project by setting is_deleted=True. Requires PROJECT_MANAGER role.

    Returns 204 No Content on success. Returns 409 if already deleted.
    """
    await project_service.delete_project(session, project_id, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{project_id}/roles",
    response_model=DataResponse[list[ProjectRoleResponse]],
)
async def get_project_roles(
    project_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[list[ProjectRoleResponse]]:
    """Return the global PROJECT_MANAGER role and all project-scoped roles.

    Caller must be a member of the project (any role). Returns 404 otherwise.
    """
    roles = await project_service.get_roles_for_project(session, project_id, user.id)
    return DataResponse(data=[ProjectRoleResponse.model_validate(r) for r in roles])


@router.post(
    "/{project_id}/roles",
    response_model=DataResponse[ProjectRoleResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_project_role(
    project_id: uuid.UUID,
    body: CreateRoleRequest,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[ProjectRoleResponse]:
    """Create a new project-scoped role. Requires PROJECT_MANAGER role."""
    role = await project_service.create_role(
        session,
        project_id=project_id,
        code=body.code,
        label=body.label,
        current_user_id=user.id,
        can_write_issues=body.can_write_issues,
        can_delete_issues=body.can_delete_issues,
    )
    return DataResponse(data=ProjectRoleResponse.model_validate(role))


@router.patch(
    "/{project_id}/roles/{role_id}",
    response_model=DataResponse[ProjectRoleResponse],
)
async def update_project_role(
    project_id: uuid.UUID,
    role_id: uuid.UUID,
    body: UpdateRoleRequest,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[ProjectRoleResponse]:
    """Update a project-scoped role's label or permissions. Requires PROJECT_MANAGER role.

    Only project-scoped roles can be updated — the global PROJECT_MANAGER role
    cannot be modified. Returns 404 if the role does not belong to this project.
    """
    role = await project_service.update_role(
        session,
        project_id=project_id,
        role_id=role_id,
        current_user_id=user.id,
        label=body.label,
        can_write_issues=body.can_write_issues,
        can_delete_issues=body.can_delete_issues,
    )
    return DataResponse(data=ProjectRoleResponse.model_validate(role))


@router.post(
    "/{project_id}/members",
    response_model=DataResponse[ProjectMemberResponse],
    status_code=status.HTTP_201_CREATED,
)
async def add_member(
    project_id: uuid.UUID,
    body: AddMemberRequest,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[ProjectMemberResponse]:
    """Add a member to a project with a specified role. Requires PROJECT_MANAGER role."""
    member = await project_service.add_member(
        session,
        project_id=project_id,
        user_id=body.user_id,
        role_id=body.role_id,
        current_user_id=user.id,
    )
    return DataResponse(data=ProjectMemberResponse.model_validate(member))


@router.patch(
    "/{project_id}/members/{user_id}",
    response_model=DataResponse[ProjectMemberResponse],
)
async def update_member_role(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    body: UpdateMemberRoleRequest,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[ProjectMemberResponse]:
    """Update a member's role within a project. Requires PROJECT_MANAGER role.

    Returns 400 if the caller tries to modify their own membership.
    Returns 404 if the target user is not a member of the project.
    """
    member = await project_service.update_member_role(
        session,
        project_id=project_id,
        target_user_id=user_id,
        new_role_id=body.role_id,
        current_user_id=user.id,
    )
    return DataResponse(data=ProjectMemberResponse.model_validate(member))


@router.delete(
    "/{project_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_member(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> Response:
    """Remove a member from a project. Requires PROJECT_MANAGER role.

    Returns 400 if the caller tries to remove themselves.
    Returns 404 if the target user is not a member of the project.
    """
    await project_service.remove_member(
        session,
        project_id=project_id,
        target_user_id=user_id,
        current_user_id=user.id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{project_id}/tags",
    response_model=DataResponse[list[TagResponse]],
)
async def list_project_tags(
    project_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[list[TagResponse]]:
    """Return all tags that belong to a project.

    Returns every tag created for this project, including those not currently
    assigned to any issue. Caller must be a project member (any role).
    Returns 404 if the project does not exist or caller is not a member.
    """
    tags = await project_service.get_project_tags(session, project_id, user.id)
    return DataResponse(data=[TagResponse.model_validate(t) for t in tags])


@router.get(
    "/{project_id}/members",
    response_model=DataResponse[list[ProjectMemberResponse]],
)
async def list_project_members(
    project_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[list[ProjectMemberResponse]]:
    """Return all members of a project.

    Accessible to any project member (VIEWER, DEVELOPER, or PROJECT_MANAGER).
    Returns 404 if the project does not exist or caller is not a member.
    """
    members = await project_service.get_project_members(session, project_id, user.id)
    return DataResponse(data=[ProjectMemberResponse.model_validate(m) for m in members])
