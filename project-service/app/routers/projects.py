import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies.auth import CurrentUser, get_current_user
from app.schemas.project import (
    AddMemberRequest,
    ProjectCreate,
    ProjectListResponse,
    ProjectMemberResponse,
    ProjectResponse,
)
from app.services import project_service

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_project(
    body: ProjectCreate,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> ProjectResponse:
    """Create a new project. The caller becomes PROJECT_MANAGER."""
    project = await project_service.create_project(
        session,
        name=body.name,
        description=body.description,
        key_prefix=body.key_prefix,
        owner_id=user.id,
    )
    return ProjectResponse.model_validate(project)


@router.get(
    "",
    response_model=list[ProjectListResponse],
)
async def list_projects(
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> list[ProjectListResponse]:
    """List all projects owned by the authenticated user."""
    projects = await project_service.list_user_projects(session, user.id)
    return [ProjectListResponse.model_validate(p) for p in projects]


@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_member(
    project_id: uuid.UUID,
    body: AddMemberRequest,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> ProjectMemberResponse:
    """Add a member to a project with a specified role."""
    member = await project_service.add_member(
        session,
        project_id=project_id,
        user_id=body.user_id,
        role_code=body.role_code,
    )
    return ProjectMemberResponse.model_validate(member)
