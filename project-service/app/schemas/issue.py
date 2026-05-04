import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

VALID_STORY_POINTS = {1, 2, 3, 5, 8, 13}


class NewTagInput(BaseModel):
    """Input for creating a new tag on the fly during issue create/update."""

    name: str = Field(..., min_length=1, max_length=100)
    color: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")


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


# Full-detail schemas for the lookup list endpoints
class IssueStatusDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    label: str
    is_terminal: bool
    sort_order: int


class IssuePriorityDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    label: str
    sort_order: int
    color_hex: str


# ─────────────────────────────────────────────────────────────────────────────
# Request schemas
# ─────────────────────────────────────────────────────────────────────────────


class IssueCreate(BaseModel):
    project_id: uuid.UUID
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(None, max_length=10000)
    status_id: uuid.UUID
    priority_id: uuid.UUID
    assignee_id: uuid.UUID | None = None
    due_date: date | None = None
    story_points: int | None = None
    existing_tag_ids: list[uuid.UUID] | None = None
    new_tags: list[NewTagInput] | None = None

    @field_validator("story_points")
    @classmethod
    def validate_story_points(cls, v: int | None) -> int | None:
        if v is not None and v not in VALID_STORY_POINTS:
            raise ValueError(
                f"story_points must be one of {sorted(VALID_STORY_POINTS)}"
            )
        return v


class IssueUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    status_id: uuid.UUID | None = None
    priority_id: uuid.UUID | None = None
    assignee_id: uuid.UUID | None = None
    due_date: date | None = None
    story_points: int | None = None
    existing_tag_ids: list[uuid.UUID] | None = None
    new_tags: list[NewTagInput] | None = None

    @field_validator("story_points")
    @classmethod
    def validate_story_points(cls, v: int | None) -> int | None:
        if v is not None and v not in VALID_STORY_POINTS:
            raise ValueError(
                f"story_points must be one of {sorted(VALID_STORY_POINTS)}"
            )
        return v


# ─────────────────────────────────────────────────────────────────────────────
# Response schemas
# ─────────────────────────────────────────────────────────────────────────────


class TagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    color_hex: str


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
    assignee_username: str | None = None
    reporter_id: uuid.UUID
    reporter_username: str | None = None
    due_date: date | None
    story_points: int | None
    tags: list[TagResponse] = []
    created_at: datetime
    updated_at: datetime

    @field_validator("tags", mode="before")
    @classmethod
    def extract_tags(cls, v: list) -> list:
        """Convert list of IssueTag ORM objects to TagResponse-compatible dicts."""
        if not v:
            return []
        # Already dicts or TagResponse instances
        if isinstance(v[0], dict):
            return v
        # ORM IssueTag objects have a .tag relationship (Tag model)
        return [
            {"id": item.tag.id, "name": item.tag.name, "color_hex": item.tag.color_hex}
            for item in v
        ]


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
    assignee_username: str | None = None
    reporter_id: uuid.UUID
    reporter_username: str | None = None
    due_date: date | None
    story_points: int | None
    tags: list[TagResponse] = []
    created_at: datetime
    updated_at: datetime

    @field_validator("tags", mode="before")
    @classmethod
    def extract_tags(cls, v: list) -> list:
        if not v:
            return []
        if isinstance(v[0], dict):
            return v
        return [
            {"id": item.tag.id, "name": item.tag.name, "color_hex": item.tag.color_hex}
            for item in v
        ]
