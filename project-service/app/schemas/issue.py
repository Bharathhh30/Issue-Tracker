import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

VALID_STORY_POINTS = {1, 2, 3, 5, 8, 13}


# ─────────────────────────────────────────────────────────────────────────────
# Nested lookup response objects (never return raw codes)
# ─────────────────────────────────────────────────────────────────────────────


class IssueStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    label: str
    is_terminal: bool


class IssuePriorityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    label: str
    color_hex: str


# ─────────────────────────────────────────────────────────────────────────────
# Request schemas
# ─────────────────────────────────────────────────────────────────────────────


class IssueCreate(BaseModel):
    project_id: uuid.UUID
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(None, max_length=10000)
    status_code: str = Field(default="TODO", max_length=50)
    priority_code: str = Field(default="MEDIUM", max_length=50)
    assignee_id: uuid.UUID | None = None
    due_date: date | None = None
    story_points: int | None = None
    tags: list[str] | None = None

    @field_validator("story_points")
    @classmethod
    def validate_story_points(cls, v: int | None) -> int | None:
        if v is not None and v not in VALID_STORY_POINTS:
            raise ValueError(
                f"story_points must be one of {sorted(VALID_STORY_POINTS)}"
            )
        return v

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, v: list[str] | None) -> list[str] | None:
        if v is not None:
            cleaned = [tag.strip() for tag in v if tag.strip()]
            if any(len(tag) > 100 for tag in cleaned):
                raise ValueError("Each tag must be at most 100 characters.")
            return cleaned
        return v


# ─────────────────────────────────────────────────────────────────────────────
# Response schemas
# ─────────────────────────────────────────────────────────────────────────────


class IssueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    issue_key: str | None
    title: str
    description: str | None
    status: IssueStatusResponse
    priority: IssuePriorityResponse
    assignee_id: uuid.UUID | None
    reporter_id: uuid.UUID
    due_date: date | None
    story_points: int | None
    tags: list[str] = []
    created_at: datetime
    updated_at: datetime

    @field_validator("tags", mode="before")
    @classmethod
    def extract_tags(cls, v: list) -> list[str]:
        """Convert list of IssueTag ORM objects to plain strings."""
        if not v:
            return []
        if isinstance(v[0], str):
            return v
        # ORM IssueTag objects have a .tag attribute
        return [item.tag for item in v]


class IssueListItem(BaseModel):
    """Lightweight issue representation for list endpoints (no description)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    issue_key: str | None
    title: str
    status: IssueStatusResponse
    priority: IssuePriorityResponse
    assignee_id: uuid.UUID | None
    reporter_id: uuid.UUID
    due_date: date | None
    story_points: int | None
    tags: list[str] = []
    created_at: datetime
    updated_at: datetime

    @field_validator("tags", mode="before")
    @classmethod
    def extract_tags(cls, v: list) -> list[str]:
        if not v:
            return []
        if isinstance(v[0], str):
            return v
        return [item.tag for item in v]

