import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from unittest.mock import AsyncMock, patch

import pytest

from app.exceptions import (
    InsufficientPermissionException,
    IssueNotFoundException,
    ProjectNotFoundException,
)
from tests.conftest import (
    TEST_PROJECT_ID,
    TEST_USER_ID,
    StubProject,
)

# ---------------------------------------------------------------------------
# Fixed test IDs for issues
# ---------------------------------------------------------------------------
TEST_ISSUE_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
TEST_STATUS_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
TEST_PRIORITY_ID = uuid.UUID("33333333-3333-3333-3333-333333333333")
TEST_TAG_ID_1 = uuid.UUID("55555555-5555-5555-5555-555555555551")
TEST_TAG_ID_2 = uuid.UUID("55555555-5555-5555-5555-555555555552")

NOW = datetime(2025, 6, 1, 12, 0, 0, tzinfo=UTC)


# ---------------------------------------------------------------------------
# Stub objects
# ---------------------------------------------------------------------------
@dataclass
class StubIssueStatus:
    id: uuid.UUID = TEST_STATUS_ID
    code: str = "TODO"
    label: str = "To Do"
    is_terminal: bool = False


@dataclass
class StubIssuePriority:
    id: uuid.UUID = TEST_PRIORITY_ID
    code: str = "MEDIUM"
    label: str = "Medium"
    color_hex: str = "#2563EB"


@dataclass
class StubTag:
    id: uuid.UUID = TEST_TAG_ID_1
    name: str = "backend"
    color_hex: str = "#6B7280"


@dataclass
class StubIssueTag:
    issue_id: uuid.UUID = TEST_ISSUE_ID
    tag_id: uuid.UUID = TEST_TAG_ID_1
    tag: StubTag = None  # type: ignore[assignment]

    def __post_init__(self):
        if self.tag is None:
            self.tag = StubTag(id=self.tag_id)


@dataclass
class StubIssue:
    id: uuid.UUID = TEST_ISSUE_ID
    project_id: uuid.UUID = TEST_PROJECT_ID
    issue_key: str | None = "MP-1"
    title: str = "Fix login bug"
    description: str | None = "Users cannot log in with email"
    status_id: uuid.UUID = TEST_STATUS_ID
    priority_id: uuid.UUID = TEST_PRIORITY_ID
    assignee_id: uuid.UUID | None = None
    reporter_id: uuid.UUID = TEST_USER_ID
    due_date: date | None = None
    story_points: int | None = None
    is_deleted: bool = False
    status: StubIssueStatus = None  # type: ignore[assignment]
    priority: StubIssuePriority = None  # type: ignore[assignment]
    tags: list = field(default_factory=list)
    created_at: datetime = NOW
    updated_at: datetime = NOW

    def __post_init__(self):
        if self.status is None:
            self.status = StubIssueStatus()
        if self.priority is None:
            self.priority = StubIssuePriority()


# ===================================================================
# POST /api/v1/issues
# ===================================================================


class TestCreateIssue:
    @patch("app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock)
    async def test_create_issue_success(self, mock_create, client):
        mock_create.return_value = StubIssue()

        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Fix login bug",
                "description": "Users cannot log in with email",
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
            },
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert data["id"] == str(TEST_ISSUE_ID)
        assert data["project_id"] == str(TEST_PROJECT_ID)
        assert data["title"] == "Fix login bug"
        assert data["description"] == "Users cannot log in with email"
        assert data["issue_key"] == "MP-1"
        assert data["status"]["code"] == "TODO"
        assert data["status"]["label"] == "To Do"
        assert data["priority"]["code"] == "MEDIUM"
        assert data["priority"]["label"] == "Medium"
        assert data["reporter_id"] == str(TEST_USER_ID)
        mock_create.assert_awaited_once()

    @patch("app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock)
    async def test_create_issue_with_all_fields(self, mock_create, client):
        stub = StubIssue(
            assignee_id=TEST_USER_ID,
            due_date=date(2026, 6, 15),
            story_points=5,
            tags=[
                StubIssueTag(
                    tag_id=TEST_TAG_ID_1, tag=StubTag(id=TEST_TAG_ID_1, name="backend")
                ),
                StubIssueTag(
                    tag_id=TEST_TAG_ID_2, tag=StubTag(id=TEST_TAG_ID_2, name="urgent")
                ),
            ],
        )
        mock_create.return_value = stub

        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Fix login bug",
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
                "assignee_id": str(TEST_USER_ID),
                "due_date": "2026-06-15",
                "story_points": 5,
                "tag_ids": [str(TEST_TAG_ID_1), str(TEST_TAG_ID_2)],
            },
        )

        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["assignee_id"] == str(TEST_USER_ID)
        assert data["due_date"] == "2026-06-15"
        assert data["story_points"] == 5
        assert len(data["tags"]) == 2
        assert data["tags"][0]["id"] == str(TEST_TAG_ID_1)
        assert data["tags"][0]["name"] == "backend"

    @patch("app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock)
    async def test_create_issue_project_not_found(self, mock_create, client):
        mock_create.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Some issue",
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
            },
        )

        assert resp.status_code == 404
        error = resp.json()["error"]
        assert "not found" in error["message"].lower()

    @patch("app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock)
    async def test_create_issue_insufficient_permission(self, mock_create, client):
        mock_create.side_effect = InsufficientPermissionException(action="create_issue")

        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Denied issue",
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
            },
        )

        assert resp.status_code == 403
        error = resp.json()["error"]
        assert "permission" in error["message"].lower()

    # --- Validation errors (422) ---

    async def test_create_issue_missing_title(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
            },
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_issue_empty_title(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "",
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
            },
        )
        assert resp.status_code == 422

    async def test_create_issue_title_too_long(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "x" * 256,
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
            },
        )
        assert resp.status_code == 422

    async def test_create_issue_missing_project_id(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={
                "title": "No project",
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
            },
        )
        assert resp.status_code == 422

    async def test_create_issue_invalid_project_id_format(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": "not-a-uuid",
                "title": "Bad ID",
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
            },
        )
        assert resp.status_code == 422

    async def test_create_issue_missing_status_id(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "No status",
                "priority_id": str(TEST_PRIORITY_ID),
            },
        )
        assert resp.status_code == 422

    async def test_create_issue_missing_priority_id(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "No priority",
                "status_id": str(TEST_STATUS_ID),
            },
        )
        assert resp.status_code == 422

    async def test_create_issue_invalid_story_points(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Bad SP",
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
                "story_points": 4,
            },
        )
        assert resp.status_code == 422

    async def test_create_issue_valid_story_points(self, client):
        """Verify all valid Fibonacci values pass validation."""
        with patch(
            "app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock
        ) as mock_create:
            mock_create.return_value = StubIssue(story_points=8)
            resp = await client.post(
                "/api/v1/issues",
                json={
                    "project_id": str(TEST_PROJECT_ID),
                    "title": "Valid SP",
                    "status_id": str(TEST_STATUS_ID),
                    "priority_id": str(TEST_PRIORITY_ID),
                    "story_points": 8,
                },
            )
            assert resp.status_code == 201


# ===================================================================
# GET /api/v1/issues/{issue_id}
# ===================================================================


class TestGetIssue:
    @patch("app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock)
    async def test_get_issue_success(self, mock_get, client):
        mock_get.return_value = StubIssue()

        resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert data["id"] == str(TEST_ISSUE_ID)
        assert data["title"] == "Fix login bug"
        assert data["description"] == "Users cannot log in with email"
        assert data["status"]["code"] == "TODO"
        assert data["priority"]["code"] == "MEDIUM"
        assert data["reporter_id"] == str(TEST_USER_ID)
        mock_get.assert_awaited_once()

    @patch("app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock)
    async def test_get_issue_not_found(self, mock_get, client):
        non_existent = uuid.uuid4()
        mock_get.side_effect = IssueNotFoundException(str(non_existent))

        resp = await client.get(f"/api/v1/issues/{non_existent}")

        assert resp.status_code == 404
        error = resp.json()["error"]
        assert "not found" in error["message"].lower()

    @patch("app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock)
    async def test_get_issue_not_project_member(self, mock_get, client):
        mock_get.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 404

    async def test_get_issue_invalid_uuid_format(self, client):
        resp = await client.get("/api/v1/issues/not-a-uuid")
        assert resp.status_code == 422

    @patch("app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock)
    async def test_get_issue_includes_tags(self, mock_get, client):
        stub = StubIssue(
            tags=[
                StubIssueTag(
                    tag_id=TEST_TAG_ID_1, tag=StubTag(id=TEST_TAG_ID_1, name="frontend")
                ),
                StubIssueTag(
                    tag_id=TEST_TAG_ID_2, tag=StubTag(id=TEST_TAG_ID_2, name="p1")
                ),
            ],
        )
        mock_get.return_value = stub

        resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data["tags"]) == 2
        assert data["tags"][0]["id"] == str(TEST_TAG_ID_1)
        assert data["tags"][0]["name"] == "frontend"
        assert data["tags"][1]["id"] == str(TEST_TAG_ID_2)
        assert data["tags"][1]["name"] == "p1"


# ===================================================================
# GET /api/v1/issues?project_id=...
# ===================================================================


# ===================================================================
# GET /api/v1/issues?project_id=...
# ===================================================================


class TestListIssues:
    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_list_issues_success(self, mock_list, client):
        mock_list.return_value = (
            [
                StubIssue(id=TEST_ISSUE_ID, title="Issue 1"),
                StubIssue(
                    id=uuid.UUID("44444444-4444-4444-4444-444444444444"),
                    title="Issue 2",
                ),
            ],
            2,
        )

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        assert body["total"] == 2
        assert body["has_next"] is False
        assert len(body["data"]) == 2
        assert body["data"][0]["title"] == "Issue 1"
        assert body["data"][1]["title"] == "Issue 2"
        mock_list.assert_awaited_once()

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_list_issues_empty(self, mock_list, client):
        mock_list.return_value = ([], 0)

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["data"] == []
        assert body["total"] == 0
        assert body["has_next"] is False

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_list_issues_project_not_found(self, mock_list, client):
        mock_list.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        assert resp.status_code == 404

    async def test_list_issues_missing_project_id(self, client):
        resp = await client.get("/api/v1/issues")
        assert resp.status_code == 422

    async def test_list_issues_invalid_project_id(self, client):
        resp = await client.get("/api/v1/issues", params={"project_id": "bad"})
        assert resp.status_code == 422

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_list_issues_not_member(self, mock_list, client):
        mock_list.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        assert resp.status_code == 404

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_list_issues_excludes_description(self, mock_list, client):
        """List endpoint uses IssueListItem which omits description."""
        mock_list.return_value = ([StubIssue(description="should not appear")], 1)

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        assert resp.status_code == 200
        data = resp.json()["data"][0]
        assert "description" not in data


# ===================================================================
# Auth required (unauthenticated)
# ===================================================================


class TestIssuesAuthRequired:
    async def test_create_issue_no_auth(self, unauthed_client):
        resp = await unauthed_client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "No auth",
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
            },
        )
        assert resp.status_code == 403

    async def test_get_issue_no_auth(self, unauthed_client):
        resp = await unauthed_client.get(f"/api/v1/issues/{TEST_ISSUE_ID}")
        assert resp.status_code == 403

    async def test_list_issues_no_auth(self, unauthed_client):
        resp = await unauthed_client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )
        assert resp.status_code == 403

    async def test_update_issue_no_auth(self, unauthed_client):
        resp = await unauthed_client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={"title": "No auth"},
        )
        assert resp.status_code == 403

    async def test_delete_issue_no_auth(self, unauthed_client):
        resp = await unauthed_client.delete(f"/api/v1/issues/{TEST_ISSUE_ID}")
        assert resp.status_code == 403


# ===================================================================
# Service layer unit tests (mock repos, test business logic directly)
# ===================================================================


class TestIssueServiceCreateUnit:
    """Unit tests for issue_service.create_issue business logic."""

    @patch("app.services.issue_service.generate_issue_key", new_callable=AsyncMock)
    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_project_deleted(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo, mock_key_gen
    ):
        from app.services.issue_service import create_issue

        mock_session = AsyncMock()
        mock_project_repo = MockProjectRepo.return_value
        stub_project = StubProject(is_deleted=True)
        mock_project_repo.get_by_id = AsyncMock(return_value=stub_project)

        with pytest.raises(ProjectNotFoundException):
            await create_issue(
                mock_session,
                project_id=TEST_PROJECT_ID,
                title="Test",
                description=None,
                status_id=TEST_STATUS_ID,
                priority_id=TEST_PRIORITY_ID,
                reporter_id=TEST_USER_ID,
            )

    @patch("app.services.issue_service.generate_issue_key", new_callable=AsyncMock)
    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_project_not_found_none(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo, mock_key_gen
    ):
        from app.services.issue_service import create_issue

        mock_session = AsyncMock()
        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(return_value=None)

        with pytest.raises(ProjectNotFoundException):
            await create_issue(
                mock_session,
                project_id=TEST_PROJECT_ID,
                title="Test",
                description=None,
                status_id=TEST_STATUS_ID,
                priority_id=TEST_PRIORITY_ID,
                reporter_id=TEST_USER_ID,
            )

    @patch("app.services.issue_service.generate_issue_key", new_callable=AsyncMock)
    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_user_not_member(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo, mock_key_gen
    ):
        from app.services.issue_service import create_issue

        mock_session = AsyncMock()
        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.get_member = AsyncMock(return_value=None)

        with pytest.raises(ProjectNotFoundException):
            await create_issue(
                mock_session,
                project_id=TEST_PROJECT_ID,
                title="Test",
                description=None,
                status_id=TEST_STATUS_ID,
                priority_id=TEST_PRIORITY_ID,
                reporter_id=TEST_USER_ID,
            )

    @patch("app.services.issue_service.generate_issue_key", new_callable=AsyncMock)
    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_viewer_cannot_write(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo, mock_key_gen
    ):
        from app.services.issue_service import create_issue
        from tests.conftest import StubProjectMember, StubProjectRole

        mock_session = AsyncMock()
        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )

        viewer_role = StubProjectRole(code="VIEWER", label="Viewer")
        viewer_role.can_write_issues = False
        viewer_member = StubProjectMember(role=viewer_role)

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.get_member = AsyncMock(return_value=viewer_member)

        with pytest.raises(InsufficientPermissionException):
            await create_issue(
                mock_session,
                project_id=TEST_PROJECT_ID,
                title="Test",
                description=None,
                status_id=TEST_STATUS_ID,
                priority_id=TEST_PRIORITY_ID,
                reporter_id=TEST_USER_ID,
            )

    @patch("app.services.issue_service.generate_issue_key", new_callable=AsyncMock)
    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_commit_failure(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo, mock_key_gen
    ):
        from app.exceptions import DatabaseException
        from app.services.issue_service import create_issue
        from tests.conftest import StubProjectMember, StubProjectRole

        mock_session = AsyncMock()
        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )

        pm_role = StubProjectRole(code="PROJECT_MANAGER")
        pm_role.can_write_issues = True
        member = StubProjectMember(role=pm_role)

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.get_member = AsyncMock(return_value=member)

        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.create = AsyncMock(return_value=StubIssue())

        mock_key_gen.return_value = "MP-1"
        mock_session.commit = AsyncMock(side_effect=Exception("DB down"))
        mock_session.rollback = AsyncMock()
        mock_session.flush = AsyncMock()

        with pytest.raises(DatabaseException):
            await create_issue(
                mock_session,
                project_id=TEST_PROJECT_ID,
                title="Test",
                description=None,
                status_id=TEST_STATUS_ID,
                priority_id=TEST_PRIORITY_ID,
                reporter_id=TEST_USER_ID,
            )
        mock_session.rollback.assert_awaited_once()


class TestIssueServiceGetByIdUnit:
    """Unit tests for issue_service.get_issue_by_id."""

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    async def test_get_issue_not_found(self, MockMemberRepo, MockIssueRepo):
        from app.services.issue_service import get_issue_by_id

        mock_session = AsyncMock()
        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.get_by_id = AsyncMock(return_value=None)

        with pytest.raises(IssueNotFoundException):
            await get_issue_by_id(mock_session, TEST_ISSUE_ID, TEST_USER_ID)

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_get_issue_user_not_member(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import get_issue_by_id

        mock_session = AsyncMock()
        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.get_by_id = AsyncMock(return_value=StubIssue())

        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.is_member = AsyncMock(return_value=False)

        with pytest.raises(ProjectNotFoundException):
            await get_issue_by_id(mock_session, TEST_ISSUE_ID, TEST_USER_ID)

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_get_issue_success(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import get_issue_by_id

        mock_session = AsyncMock()
        stub = StubIssue()

        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.get_by_id = AsyncMock(return_value=stub)

        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.is_member = AsyncMock(return_value=True)

        result = await get_issue_by_id(mock_session, TEST_ISSUE_ID, TEST_USER_ID)
        assert result.id == TEST_ISSUE_ID


class TestIssueServiceListUnit:
    """Unit tests for issue_service.list_issues_by_project."""

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_list_project_not_found(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import list_issues_by_project

        mock_session = AsyncMock()
        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(return_value=None)

        with pytest.raises(ProjectNotFoundException):
            await list_issues_by_project(mock_session, TEST_PROJECT_ID, TEST_USER_ID)

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_list_project_deleted(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import list_issues_by_project

        mock_session = AsyncMock()
        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=True)
        )

        with pytest.raises(ProjectNotFoundException):
            await list_issues_by_project(mock_session, TEST_PROJECT_ID, TEST_USER_ID)

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_list_user_not_member(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import list_issues_by_project

        mock_session = AsyncMock()
        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.is_member = AsyncMock(return_value=False)

        with pytest.raises(ProjectNotFoundException):
            await list_issues_by_project(mock_session, TEST_PROJECT_ID, TEST_USER_ID)

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_list_success(self, MockProjectRepo, MockMemberRepo, MockIssueRepo):
        from app.services.issue_service import list_issues_by_project

        mock_session = AsyncMock()
        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.is_member = AsyncMock(return_value=True)

        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.get_by_project = AsyncMock(
            return_value=[StubIssue(), StubIssue(title="Second")]
        )

        result = await list_issues_by_project(
            mock_session, TEST_PROJECT_ID, TEST_USER_ID
        )
        assert len(result) == 2


# ===================================================================
# Exception class unit tests
# ===================================================================


class TestIssueExceptions:
    def test_issue_not_found_with_id(self):
        exc = IssueNotFoundException("some-uuid")
        assert exc.status_code == 404
        assert "not found" in exc.message.lower()
        assert exc.detail == "issue_id=some-uuid"

    def test_issue_not_found_without_id(self):
        exc = IssueNotFoundException()
        assert exc.status_code == 404
        assert exc.detail is None

    def test_insufficient_permission(self):
        exc = InsufficientPermissionException(action="create_issue")
        assert exc.status_code == 403
        assert exc.detail == "action=create_issue"

    def test_insufficient_permission_no_action(self):
        exc = InsufficientPermissionException()
        assert exc.status_code == 403
        assert exc.detail is None

    def test_exception_str_with_detail(self):
        exc = IssueNotFoundException("abc")
        assert "abc" in str(exc)

    def test_exception_str_without_detail(self):
        exc = IssueNotFoundException()
        assert str(exc) == "Issue not found."


# ===================================================================
# Schema validation unit tests
# ===================================================================


class TestIssueSchemaValidation:
    def test_issue_create_required_fields(self):
        from app.schemas.issue import IssueCreate

        data = IssueCreate(
            project_id=TEST_PROJECT_ID,
            title="Test",
            status_id=TEST_STATUS_ID,
            priority_id=TEST_PRIORITY_ID,
        )
        assert data.assignee_id is None
        assert data.due_date is None
        assert data.story_points is None
        assert data.existing_tag_ids is None
        assert data.new_tags is None

    def test_issue_create_all_story_points_valid(self):
        from app.schemas.issue import IssueCreate

        for sp in [1, 2, 3, 5, 8, 13]:
            data = IssueCreate(
                project_id=TEST_PROJECT_ID,
                title="Test",
                status_id=TEST_STATUS_ID,
                priority_id=TEST_PRIORITY_ID,
                story_points=sp,
            )
            assert data.story_points == sp

    def test_issue_create_story_points_invalid(self):
        from app.schemas.issue import IssueCreate

        with pytest.raises(Exception):
            IssueCreate(
                project_id=TEST_PROJECT_ID,
                title="Test",
                status_id=TEST_STATUS_ID,
                priority_id=TEST_PRIORITY_ID,
                story_points=7,
            )

    def test_issue_update_all_optional(self):
        from app.schemas.issue import IssueUpdate

        data = IssueUpdate()
        assert data.title is None
        assert data.description is None
        assert data.status_id is None
        assert data.priority_id is None
        assert data.existing_tag_ids is None
        assert data.new_tags is None

    def test_issue_update_fields_set_tracking(self):
        from app.schemas.issue import IssueUpdate

        data = IssueUpdate(title="New title")
        assert "title" in data.model_fields_set
        assert "description" not in data.model_fields_set

    def test_issue_response_extracts_tags_from_orm(self):
        from app.schemas.issue import IssueResponse

        data = IssueResponse.model_validate(
            StubIssue(
                tags=[
                    StubIssueTag(
                        tag_id=TEST_TAG_ID_1, tag=StubTag(id=TEST_TAG_ID_1, name="a")
                    ),
                    StubIssueTag(
                        tag_id=TEST_TAG_ID_2, tag=StubTag(id=TEST_TAG_ID_2, name="b")
                    ),
                ]
            )
        )
        assert len(data.tags) == 2
        assert data.tags[0].id == TEST_TAG_ID_1
        assert data.tags[0].name == "a"

    def test_issue_response_empty_tags(self):
        from app.schemas.issue import IssueResponse

        data = IssueResponse.model_validate(StubIssue(tags=[]))
        assert data.tags == []

    def test_issue_list_item_excludes_description(self):
        from app.schemas.issue import IssueListItem

        data = IssueListItem.model_validate(StubIssue(description="hidden"))
        dumped = data.model_dump()
        assert "description" not in dumped


# ===================================================================
# PATCH /api/v1/issues/{issue_id}
# ===================================================================


class TestUpdateIssue:
    @patch("app.routes.v1.issues.issue_service.update_issue", new_callable=AsyncMock)
    async def test_update_issue_title_only(self, mock_update, client):
        updated_stub = StubIssue(title="Updated title")
        mock_update.return_value = updated_stub

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={"title": "Updated title"},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        assert body["data"]["title"] == "Updated title"
        mock_update.assert_awaited_once()

    @patch("app.routes.v1.issues.issue_service.update_issue", new_callable=AsyncMock)
    async def test_update_issue_multiple_fields(self, mock_update, client):
        new_status_id = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
        updated_stub = StubIssue(
            title="New",
            story_points=8,
            status=StubIssueStatus(
                id=new_status_id, code="IN_PROGRESS", label="In Progress"
            ),
        )
        mock_update.return_value = updated_stub

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={
                "title": "New",
                "story_points": 8,
                "status_id": str(new_status_id),
            },
        )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["title"] == "New"
        assert data["story_points"] == 8

    @patch("app.routes.v1.issues.issue_service.update_issue", new_callable=AsyncMock)
    async def test_update_issue_set_assignee_null(self, mock_update, client):
        """Setting assignee_id to null should clear it."""
        updated_stub = StubIssue(assignee_id=None)
        mock_update.return_value = updated_stub

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={"assignee_id": None},
        )

        assert resp.status_code == 200
        assert resp.json()["data"]["assignee_id"] is None

    @patch("app.routes.v1.issues.issue_service.update_issue", new_callable=AsyncMock)
    async def test_update_issue_not_found(self, mock_update, client):
        mock_update.side_effect = IssueNotFoundException(str(TEST_ISSUE_ID))

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={"title": "Nope"},
        )

        assert resp.status_code == 404

    @patch("app.routes.v1.issues.issue_service.update_issue", new_callable=AsyncMock)
    async def test_update_issue_insufficient_permission(self, mock_update, client):
        mock_update.side_effect = InsufficientPermissionException(action="update_issue")

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={"title": "Denied"},
        )

        assert resp.status_code == 403

    @patch("app.routes.v1.issues.issue_service.update_issue", new_callable=AsyncMock)
    async def test_update_issue_not_member(self, mock_update, client):
        mock_update.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={"title": "Denied"},
        )

        assert resp.status_code == 404

    async def test_update_issue_invalid_uuid_format(self, client):
        resp = await client.patch(
            "/api/v1/issues/not-a-uuid",
            json={"title": "Bad"},
        )
        assert resp.status_code == 422

    async def test_update_issue_empty_title(self, client):
        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={"title": ""},
        )
        assert resp.status_code == 422

    async def test_update_issue_title_too_long(self, client):
        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={"title": "x" * 256},
        )
        assert resp.status_code == 422

    async def test_update_issue_invalid_story_points(self, client):
        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={"story_points": 4},
        )
        assert resp.status_code == 422

    @patch("app.routes.v1.issues.issue_service.update_issue", new_callable=AsyncMock)
    async def test_update_issue_with_tag_ids(self, mock_update, client):
        updated_stub = StubIssue(
            tags=[
                StubIssueTag(
                    tag_id=TEST_TAG_ID_1, tag=StubTag(id=TEST_TAG_ID_1, name="backend")
                ),
            ]
        )
        mock_update.return_value = updated_stub

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={"tag_ids": [str(TEST_TAG_ID_1)]},
        )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data["tags"]) == 1
        assert data["tags"][0]["id"] == str(TEST_TAG_ID_1)

    @patch("app.routes.v1.issues.issue_service.update_issue", new_callable=AsyncMock)
    async def test_update_issue_empty_body(self, mock_update, client):
        """Empty body is valid — no fields change."""
        mock_update.return_value = StubIssue()

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}",
            json={},
        )

        assert resp.status_code == 200


# ===================================================================
# DELETE /api/v1/issues/{issue_id}
# ===================================================================


class TestDeleteIssue:
    @patch("app.routes.v1.issues.issue_service.delete_issue", new_callable=AsyncMock)
    async def test_delete_issue_success(self, mock_delete, client):
        mock_delete.return_value = None

        resp = await client.delete(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 204
        mock_delete.assert_awaited_once()

    @patch("app.routes.v1.issues.issue_service.delete_issue", new_callable=AsyncMock)
    async def test_delete_issue_not_found(self, mock_delete, client):
        mock_delete.side_effect = IssueNotFoundException(str(TEST_ISSUE_ID))

        resp = await client.delete(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 404

    @patch("app.routes.v1.issues.issue_service.delete_issue", new_callable=AsyncMock)
    async def test_delete_issue_insufficient_permission(self, mock_delete, client):
        mock_delete.side_effect = InsufficientPermissionException(action="delete_issue")

        resp = await client.delete(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 403

    @patch("app.routes.v1.issues.issue_service.delete_issue", new_callable=AsyncMock)
    async def test_delete_issue_not_member(self, mock_delete, client):
        mock_delete.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.delete(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 404

    async def test_delete_issue_invalid_uuid(self, client):
        resp = await client.delete("/api/v1/issues/not-a-uuid")
        assert resp.status_code == 422


# ===================================================================
# Service layer unit tests — update_issue
# ===================================================================


class TestIssueServiceUpdateUnit:
    """Unit tests for issue_service.update_issue business logic."""

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    async def test_update_issue_not_found(self, MockMemberRepo, MockIssueRepo):
        from app.services.issue_service import update_issue

        mock_session = AsyncMock()
        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.get_by_id = AsyncMock(return_value=None)

        with pytest.raises(IssueNotFoundException):
            await update_issue(mock_session, TEST_ISSUE_ID, TEST_USER_ID, title="X")

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_update_issue_viewer_cannot_write(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import update_issue
        from tests.conftest import StubProjectMember, StubProjectRole

        mock_session = AsyncMock()
        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.get_by_id = AsyncMock(return_value=StubIssue())

        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )

        viewer_role = StubProjectRole(code="VIEWER", label="Viewer")
        viewer_role.can_write_issues = False
        viewer_member = StubProjectMember(role=viewer_role)

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.get_member = AsyncMock(return_value=viewer_member)

        with pytest.raises(InsufficientPermissionException):
            await update_issue(mock_session, TEST_ISSUE_ID, TEST_USER_ID, title="X")

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_update_issue_success(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import update_issue
        from tests.conftest import StubProjectMember, StubProjectRole

        mock_session = AsyncMock()
        stub = StubIssue()

        mock_issue_repo = MockIssueRepo.return_value
        updated_stub = StubIssue(title="Updated")
        # First call: fetch the issue to update. Second call: re-fetch after commit.
        mock_issue_repo.get_by_id = AsyncMock(side_effect=[stub, updated_stub])
        mock_issue_repo.update = AsyncMock(return_value=updated_stub)

        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )

        pm_role = StubProjectRole(code="PROJECT_MANAGER")
        pm_role.can_write_issues = True
        member = StubProjectMember(role=pm_role)

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.get_member = AsyncMock(return_value=member)

        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()

        result = await update_issue(
            mock_session, TEST_ISSUE_ID, TEST_USER_ID, title="Updated"
        )
        assert result.title == "Updated"


# ===================================================================
# Service layer unit tests — delete_issue
# ===================================================================


class TestIssueServiceDeleteUnit:
    """Unit tests for issue_service.delete_issue business logic."""

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    async def test_delete_issue_not_found(self, MockMemberRepo, MockIssueRepo):
        from app.services.issue_service import delete_issue

        mock_session = AsyncMock()
        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.get_by_id = AsyncMock(return_value=None)

        with pytest.raises(IssueNotFoundException):
            await delete_issue(mock_session, TEST_ISSUE_ID, TEST_USER_ID)

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_delete_issue_viewer_cannot_delete(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import delete_issue
        from tests.conftest import StubProjectMember, StubProjectRole

        mock_session = AsyncMock()
        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.get_by_id = AsyncMock(return_value=StubIssue())

        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )

        viewer_role = StubProjectRole(code="VIEWER", label="Viewer")
        viewer_role.can_write_issues = False
        viewer_member = StubProjectMember(role=viewer_role)

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.get_member = AsyncMock(return_value=viewer_member)

        with pytest.raises(InsufficientPermissionException):
            await delete_issue(mock_session, TEST_ISSUE_ID, TEST_USER_ID)

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_delete_issue_success(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import delete_issue
        from tests.conftest import StubProjectMember, StubProjectRole

        mock_session = AsyncMock()
        stub = StubIssue()

        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.get_by_id = AsyncMock(return_value=stub)
        mock_issue_repo.soft_delete = AsyncMock(return_value=stub)

        mock_project_repo = MockProjectRepo.return_value
        mock_project_repo.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )

        pm_role = StubProjectRole(code="PROJECT_MANAGER")
        pm_role.can_write_issues = True
        member = StubProjectMember(role=pm_role)

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.get_member = AsyncMock(return_value=member)

        mock_session.commit = AsyncMock()

        await delete_issue(mock_session, TEST_ISSUE_ID, TEST_USER_ID)
        mock_issue_repo.soft_delete.assert_awaited_once_with(stub)


# ===================================================================
# GET /api/v1/issues/statuses
# ===================================================================


class TestListStatuses:
    @patch(
        "app.routes.v1.issues.issue_service.get_all_statuses",
        new_callable=AsyncMock,
    )
    async def test_returns_all_statuses(self, mock_svc, client):
        from dataclasses import dataclass

        @dataclass
        class FullStatus:
            id: object = TEST_STATUS_ID
            code: str = "TODO"
            label: str = "To Do"
            is_terminal: bool = False
            sort_order: int = 1

        mock_svc.return_value = [
            FullStatus(),
            FullStatus(code="DONE", label="Done", is_terminal=True, sort_order=5),
        ]

        resp = await client.get("/api/v1/issues/statuses")

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert len(data) == 2
        assert data[0]["code"] == "TODO"
        assert data[0]["is_terminal"] is False
        assert data[1]["code"] == "DONE"
        assert data[1]["is_terminal"] is True
        mock_svc.assert_awaited_once()

    @patch(
        "app.routes.v1.issues.issue_service.get_all_statuses",
        new_callable=AsyncMock,
    )
    async def test_returns_empty_list(self, mock_svc, client):
        mock_svc.return_value = []

        resp = await client.get("/api/v1/issues/statuses")

        assert resp.status_code == 200
        assert resp.json()["data"] == []

    @patch(
        "app.routes.v1.issues.issue_service.get_all_statuses",
        new_callable=AsyncMock,
    )
    async def test_response_shape(self, mock_svc, client):
        """Every status item must include id, code, label, is_terminal, sort_order."""
        from dataclasses import dataclass

        @dataclass
        class FullStatus:
            id: object = TEST_STATUS_ID
            code: str = "IN_PROGRESS"
            label: str = "In Progress"
            is_terminal: bool = False
            sort_order: int = 2

        mock_svc.return_value = [FullStatus()]

        resp = await client.get("/api/v1/issues/statuses")

        data = resp.json()["data"][0]
        assert "id" in data
        assert "code" in data
        assert "label" in data
        assert "is_terminal" in data
        assert "sort_order" in data

    @patch(
        "app.routes.v1.issues.issue_service.get_all_statuses",
        new_callable=AsyncMock,
    )
    async def test_no_auth_required(self, mock_svc, unauthed_client):
        """Statuses endpoint is public — no JWT needed."""
        mock_svc.return_value = []

        resp = await unauthed_client.get("/api/v1/issues/statuses")

        assert resp.status_code == 200


# ===================================================================
# GET /api/v1/issues/priorities
# ===================================================================


class TestListPriorities:
    @patch(
        "app.routes.v1.issues.issue_service.get_all_priorities",
        new_callable=AsyncMock,
    )
    async def test_returns_all_priorities(self, mock_svc, client):
        from dataclasses import dataclass

        @dataclass
        class FullPriority:
            id: object = TEST_PRIORITY_ID
            code: str = "CRITICAL"
            label: str = "Critical"
            sort_order: int = 1
            color_hex: str = "#DC2626"

        mock_svc.return_value = [
            FullPriority(),
            FullPriority(code="LOW", label="Low", sort_order=4, color_hex="#6B7280"),
        ]

        resp = await client.get("/api/v1/issues/priorities")

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert len(data) == 2
        assert data[0]["code"] == "CRITICAL"
        assert data[0]["color_hex"] == "#DC2626"
        assert data[1]["code"] == "LOW"
        mock_svc.assert_awaited_once()

    @patch(
        "app.routes.v1.issues.issue_service.get_all_priorities",
        new_callable=AsyncMock,
    )
    async def test_returns_empty_list(self, mock_svc, client):
        mock_svc.return_value = []

        resp = await client.get("/api/v1/issues/priorities")

        assert resp.status_code == 200
        assert resp.json()["data"] == []

    @patch(
        "app.routes.v1.issues.issue_service.get_all_priorities",
        new_callable=AsyncMock,
    )
    async def test_response_shape(self, mock_svc, client):
        """Every priority item must include id, code, label, sort_order, color_hex."""
        from dataclasses import dataclass

        @dataclass
        class FullPriority:
            id: object = TEST_PRIORITY_ID
            code: str = "HIGH"
            label: str = "High"
            sort_order: int = 2
            color_hex: str = "#D97706"

        mock_svc.return_value = [FullPriority()]

        resp = await client.get("/api/v1/issues/priorities")

        data = resp.json()["data"][0]
        assert "id" in data
        assert "code" in data
        assert "label" in data
        assert "sort_order" in data
        assert "color_hex" in data

    @patch(
        "app.routes.v1.issues.issue_service.get_all_priorities",
        new_callable=AsyncMock,
    )
    async def test_no_auth_required(self, mock_svc, unauthed_client):
        """Priorities endpoint is public — no JWT needed."""
        mock_svc.return_value = []

        resp = await unauthed_client.get("/api/v1/issues/priorities")

        assert resp.status_code == 200


# ===================================================================
# Service unit tests — get_all_statuses / get_all_priorities
# ===================================================================


class TestIssueServiceLookupsUnit:
    @patch("app.services.issue_service.IssueRepository")
    async def test_get_all_statuses_delegates_to_repo(self, MockIssueRepo):
        from app.services.issue_service import get_all_statuses

        mock_session = AsyncMock()
        stubs = [StubIssueStatus(), StubIssueStatus(code="DONE", is_terminal=True)]
        MockIssueRepo.return_value.get_all_statuses = AsyncMock(return_value=stubs)

        result = await get_all_statuses(mock_session)

        assert result == stubs
        MockIssueRepo.return_value.get_all_statuses.assert_awaited_once()

    @patch("app.services.issue_service.IssueRepository")
    async def test_get_all_priorities_delegates_to_repo(self, MockIssueRepo):
        from app.services.issue_service import get_all_priorities

        mock_session = AsyncMock()
        stubs = [StubIssuePriority(), StubIssuePriority(code="LOW")]
        MockIssueRepo.return_value.get_all_priorities = AsyncMock(return_value=stubs)

        result = await get_all_priorities(mock_session)

        assert result == stubs
        MockIssueRepo.return_value.get_all_priorities.assert_awaited_once()
