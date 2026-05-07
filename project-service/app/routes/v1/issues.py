import uuid

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db.session import get_db
from app.dependencies.auth import CurrentUser, get_current_user
from app.dependencies.issues import IssueFilterParams
from app.redis.client import get_redis
from app.repositories.issue_repo import _UNSET
from app.schemas.issue import (
    IssueCreate,
    IssueListItem,
    IssuePriorityDetail,
    IssueResponse,
    IssueStatusDetail,
    IssueUpdate,
)
from app.schemas.response import DataResponse, PaginatedResponse
from app.services import issue_service
from app.services.user_enrichment import resolve_usernames

router = APIRouter(prefix="/issues", tags=["issues"])


@router.get(
    "/statuses",
    response_model=DataResponse[list[IssueStatusDetail]],
)
async def list_statuses(
    session: AsyncSession = Depends(get_db),
) -> DataResponse[list[IssueStatusDetail]]:
    """Return all issue statuses sorted by sort_order. Read-only, no auth required."""
    statuses = await issue_service.get_all_statuses(session)
    return DataResponse(data=[IssueStatusDetail.model_validate(s) for s in statuses])


@router.get(
    "/priorities",
    response_model=DataResponse[list[IssuePriorityDetail]],
)
async def list_priorities(
    session: AsyncSession = Depends(get_db),
) -> DataResponse[list[IssuePriorityDetail]]:
    """Return all issue priorities sorted by sort_order. Read-only, no auth required."""
    priorities = await issue_service.get_all_priorities(session)
    return DataResponse(
        data=[IssuePriorityDetail.model_validate(p) for p in priorities]
    )


def _collect_user_ids_from_issue(issue: IssueResponse) -> set[uuid.UUID]:
    ids: set[uuid.UUID] = {issue.reporter_id}
    if issue.assignee_id is not None:
        ids.add(issue.assignee_id)
    return ids


async def _enrich_issue(
    issue_data: IssueResponse,
    redis: Redis,
    settings: Settings,
) -> IssueResponse:
    """Resolve assignee + reporter usernames and patch them into the response."""
    user_ids = _collect_user_ids_from_issue(issue_data)
    usernames = await resolve_usernames(user_ids, redis, settings)
    return issue_data.model_copy(
        update={
            "reporter_username": usernames.get(issue_data.reporter_id),
            "assignee_username": usernames.get(issue_data.assignee_id)
            if issue_data.assignee_id
            else None,
        }
    )


@router.post(
    "",
    response_model=DataResponse[IssueResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_issue(
    body: IssueCreate,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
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
        existing_tag_ids=body.existing_tag_ids,
        new_tags=[{"name": t.name, "color": t.color} for t in body.new_tags]
        if body.new_tags
        else None,
    )
    issue_out = IssueResponse.model_validate(issue)
    issue_out = await _enrich_issue(issue_out, redis, settings)
    return DataResponse(data=issue_out)


@router.get(
    "/{issue_id}",
    response_model=DataResponse[IssueResponse],
)
async def get_issue(
    issue_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> DataResponse[IssueResponse]:
    """Get a single issue by its UUID.

    Requires the caller to be a member of the issue's project (any role).
    Returns 404 if issue not found or user is not a project member.
    """
    issue = await issue_service.get_issue_by_id(session, issue_id, user.id)
    issue_out = IssueResponse.model_validate(issue)
    issue_out = await _enrich_issue(issue_out, redis, settings)
    return DataResponse(data=issue_out)


@router.get(
    "",
    response_model=PaginatedResponse[IssueListItem],
)
async def list_issues(
    project_id: uuid.UUID = Query(..., description="The project to list issues for"),
    filters: IssueFilterParams = Depends(),
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> PaginatedResponse[IssueListItem]:
    """List issues for a project with optional filtering, search, and pagination.

    Filter query params (all optional, combinable):
    - `status_id`   — UUID of the status to filter by
    - `priority_id` — UUID of the priority to filter by
    - `assignee_id` — UUID of the assignee to filter by
    - `search`      — case-insensitive LIKE across title and description

    Pagination:
    - `limit`  (1–100, default 20)
    - `offset` (default 0)

    Response includes `total` (matching count) and `has_next`.
    """
    issues, total = await issue_service.list_issues_filtered(
        session,
        project_id=project_id,
        user_id=user.id,
        status_id=filters.status_id,
        priority_id=filters.priority_id,
        assignee_id=filters.assignee_id,
        tag_ids=filters.tag_ids or None,
        search=filters.search,
        limit=filters.limit,
        offset=filters.offset,
    )

    # Collect all unique user IDs across the page in one batch
    all_user_ids: set[uuid.UUID] = set()
    for issue in issues:
        all_user_ids.add(issue.reporter_id)
        if issue.assignee_id is not None:
            all_user_ids.add(issue.assignee_id)

    usernames = await resolve_usernames(all_user_ids, redis, settings)

    items = []
    for issue in issues:
        item = IssueListItem.model_validate(issue)
        item = item.model_copy(
            update={
                "reporter_username": usernames.get(issue.reporter_id),
                "assignee_username": usernames.get(issue.assignee_id)
                if issue.assignee_id
                else None,
            }
        )
        items.append(item)

    return PaginatedResponse(
        data=items,
        total=total,
        has_next=(filters.offset + filters.limit) < total,
    )


@router.patch(
    "/{issue_id}",
    response_model=DataResponse[IssueResponse],
)
async def update_issue(
    issue_id: uuid.UUID,
    body: IssueUpdate,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> DataResponse[IssueResponse]:
    """Update an existing issue (partial update — only send changed fields).

    Requires the caller to be a project member with `can_write_issues` permission.
    Returns 404 if issue not found or user is not a project member,
    403 if user lacks write permission.
    """
    provided = body.model_fields_set
    tags_provided = "existing_tag_ids" in provided or "new_tags" in provided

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
        existing_tag_ids=body.existing_tag_ids if tags_provided else _UNSET,
        new_tags=[{"name": t.name, "color": t.color} for t in body.new_tags]
        if (tags_provided and body.new_tags)
        else ([] if tags_provided else _UNSET),
    )
    issue_out = IssueResponse.model_validate(issue)
    issue_out = await _enrich_issue(issue_out, redis, settings)
    return DataResponse(data=issue_out)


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
