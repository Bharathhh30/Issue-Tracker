import uuid

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies.auth import CurrentUser, get_current_user
from app.repositories.issue_repo import _UNSET
from app.schemas.issue import IssueCreate, IssueListItem, IssueResponse, IssueUpdate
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
    Returns 403 if user lacks write permission,
    404 if project not found or user is not a member.
    """
    issue = await issue_service.create_issue(
        session,
        project_id=body.project_id,
        title=body.title,
        description=body.description,
        status_id=body.status_id,
        priority_id=body.priority_id,
        reporter_id=user.id,
        assignee_id=body.assignee_id,
        due_date=body.due_date,
        story_points=body.story_points,
        tag_ids=body.tag_ids,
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


@router.patch(
    "/{issue_id}",
    response_model=DataResponse[IssueResponse],
)
async def update_issue(
    issue_id: uuid.UUID,
    body: IssueUpdate,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DataResponse[IssueResponse]:
    """Update an existing issue (partial update — only send changed fields).

    Requires the caller to be a project member with `can_write_issues` permission.
    Returns 404 if issue not found or user is not a project member,
    403 if user lacks write permission.
    """
    provided = body.model_fields_set

    issue = await issue_service.update_issue(
        session,
        issue_id=issue_id,
        user_id=user.id,
        title=body.title if "title" in provided else None,
        description=body.description if "description" in provided else _UNSET,
        status_id=body.status_id if "status_id" in provided else None,
        priority_id=body.priority_id if "priority_id" in provided else None,
        assignee_id=body.assignee_id if "assignee_id" in provided else _UNSET,
        due_date=body.due_date if "due_date" in provided else _UNSET,
        story_points=body.story_points if "story_points" in provided else _UNSET,
        tag_ids=body.tag_ids if "tag_ids" in provided else _UNSET,
    )
    return DataResponse(data=IssueResponse.model_validate(issue))


@router.delete(
    "/{issue_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_issue(
    issue_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> Response:
    """Soft-delete an issue by its UUID.

    Requires the caller to be a project member with `can_write_issues` permission.
    Returns 404 if issue not found or user is not a project member,
    403 if user lacks write permission.
    """
    await issue_service.delete_issue(session, issue_id, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
