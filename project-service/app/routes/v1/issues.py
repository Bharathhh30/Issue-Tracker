import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies.auth import CurrentUser, get_current_user
from app.schemas.issue import IssueCreate, IssueListItem, IssueResponse
from app.schemas.response import DataResponse
from app.services import issue_service

router = APIRouter(prefix="/issues", tags=["issues"])


@router.post(
    "",
    response_model=DataResponse[IssueResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_issue(
    body: IssueCreate,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[IssueResponse]:
    """Create a new issue in the specified project.

    Requires the caller to be a project member with `can_write_issues` permission.
    Validates status_code and priority_code against lookup tables.
    Returns 400 for invalid codes, 403 if user lacks write permission,
    404 if project not found or user is not a member.
    """
    issue = await issue_service.create_issue(
        session,
        project_id=body.project_id,
        title=body.title,
        description=body.description,
        status_code=body.status_code,
        priority_code=body.priority_code,
        reporter_id=user.id,
        assignee_id=body.assignee_id,
        due_date=body.due_date,
        story_points=body.story_points,
        tags=body.tags,
    )
    return DataResponse(data=IssueResponse.model_validate(issue))


@router.get(
    "/{issue_id}",
    response_model=DataResponse[IssueResponse],
)
async def get_issue(
    issue_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[IssueResponse]:
    """Get a single issue by its UUID.

    Requires the caller to be a member of the issue's project (any role).
    Returns 404 if issue not found or user is not a project member.
    """
    issue = await issue_service.get_issue_by_id(session, issue_id, user.id)
    return DataResponse(data=IssueResponse.model_validate(issue))


@router.get(
    "",
    response_model=DataResponse[list[IssueListItem]],
)
async def list_issues(
    project_id: uuid.UUID = Query(..., description="The project to list issues for"),
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[list[IssueListItem]]:
    """List all issues for a project.

    Requires `project_id` as a query parameter.
    Requires the caller to be a member of the project (any role).
    Returns 404 if project not found or user is not a member.
    """
    issues = await issue_service.list_issues_by_project(session, project_id, user.id)
    return DataResponse(data=[IssueListItem.model_validate(i) for i in issues])
