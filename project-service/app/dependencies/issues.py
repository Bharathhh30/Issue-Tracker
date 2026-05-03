import uuid

from fastapi import Query


class IssueFilterParams:
    """Query-parameter dependency for issue list filtering and pagination.

    Inject with `Depends(IssueFilterParams)` in route handlers.
    All filter fields are optional; omitting them returns all issues.
    """

    def __init__(
        self,
        status_id: uuid.UUID | None = Query(
            None,
            description="Filter by status UUID",
        ),
        priority_id: uuid.UUID | None = Query(
            None,
            description="Filter by priority UUID",
        ),
        assignee_id: uuid.UUID | None = Query(
            None,
            description="Filter by assignee UUID",
        ),
        search: str | None = Query(
            None,
            max_length=500,
            description="Case-insensitive LIKE search across title and description",
        ),
        limit: int = Query(
            20,
            ge=1,
            le=100,
            description="Maximum number of results to return",
        ),
        offset: int = Query(
            0,
            ge=0,
            description="Number of results to skip (for pagination)",
        ),
    ) -> None:
        self.status_id = status_id
        self.priority_id = priority_id
        self.assignee_id = assignee_id
        self.search = search
        self.limit = limit
        self.offset = offset
