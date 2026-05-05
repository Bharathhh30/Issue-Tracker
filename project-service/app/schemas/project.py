import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(None, max_length=5000)
    key_prefix: str = Field(..., pattern=r"^[A-Z]{2,10}$")


class ProjectUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = Field(None, max_length=5000)


class ProjectRoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    label: str
    project_id: uuid.UUID | None
    can_write_issues: bool
    can_delete_issues: bool
    can_delete_project: bool


class ProjectMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    role: ProjectRoleResponse
    joined_at: datetime


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    key_prefix: str
    issue_seq: int
    owner_id: uuid.UUID
    is_deleted: bool
    created_at: datetime
    updated_at: datetime


class ProjectListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    key_prefix: str
    owner_id: uuid.UUID
    is_deleted: bool
    created_at: datetime


class AddMemberRequest(BaseModel):
    user_id: uuid.UUID
    role_id: uuid.UUID


class UpdateMemberRoleRequest(BaseModel):
    role_id: uuid.UUID


class CreateRoleRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=50, pattern=r"^[A-Z_]+$")
    label: str = Field(..., min_length=1, max_length=100)
    can_write_issues: bool = False
    can_delete_issues: bool = False


class UpdateRoleRequest(BaseModel):
    label: str | None = Field(None, min_length=1, max_length=100)
    can_write_issues: bool | None = None
    can_delete_issues: bool | None = None


# ─────────────────────────────────────────────────────────────────────────────
# User projects response
# ─────────────────────────────────────────────────────────────────────────────


class ProjectSummaryResponse(BaseModel):
    """Project data embedded inside the user-projects response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    owner_id: uuid.UUID
    owner_name: str | None = None


class UserProjectsResponse(BaseModel):
    """Shaped response for GET /projects/me."""

    user_id: uuid.UUID
    username: str | None
    pm_projects: list[ProjectSummaryResponse]
    member_projects: list[ProjectSummaryResponse]
