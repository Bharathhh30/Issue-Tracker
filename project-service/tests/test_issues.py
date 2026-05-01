import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from unittest.mock import AsyncMock, patch

import pytest

from app.exceptions import (
    InsufficientPermissionException,
    InvalidPriorityCodeException,
    InvalidStatusCodeException,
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
class StubIssueTag:
    issue_id: uuid.UUID = TEST_ISSUE_ID
    tag: str = "backend"


@dataclass
class StubIssue:
    id: uuid.UUID = TEST_ISSUE_ID
    project_id: uuid.UUID = TEST_PROJECT_ID
    issue_key: str | None = None
    title: str = "Fix login bug"
    description: str | None = "Users cannot log in with email"
    status_id: uuid.UUID = TEST_STATUS_ID
    priority_id: uuid.UUID = TEST_PRIORITY_ID
    assignee_id: uuid.UUID | None = None
    reporter_id: uuid.UUID = TEST_USER_ID
    due_date: date | None = None
    story_points: int | None = None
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
    @patch(
        "app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock
    )
    async def test_create_issue_success(self, mock_create, client):
        mock_create.return_value = StubIssue()

        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Fix login bug",
                "description": "Users cannot log in with email",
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
        assert data["status"]["code"] == "TODO"
        assert data["status"]["label"] == "To Do"
        assert data["priority"]["code"] == "MEDIUM"
        assert data["priority"]["label"] == "Medium"
        assert data["reporter_id"] == str(TEST_USER_ID)
        mock_create.assert_awaited_once()

    @patch(
        "app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock
    )
    async def test_create_issue_with_all_fields(self, mock_create, client):
        stub = StubIssue(
            assignee_id=TEST_USER_ID,
            due_date=date(2026, 6, 15),
            story_points=5,
            tags=[StubIssueTag(tag="backend"), StubIssueTag(tag="urgent")],
        )
        mock_create.return_value = stub

        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Fix login bug",
                "status_code": "TODO",
                "priority_code": "MEDIUM",
                "assignee_id": str(TEST_USER_ID),
                "due_date": "2026-06-15",
                "story_points": 5,
                "tags": ["backend", "urgent"],
            },
        )

        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["assignee_id"] == str(TEST_USER_ID)
        assert data["due_date"] == "2026-06-15"
        assert data["story_points"] == 5
        assert data["tags"] == ["backend", "urgent"]

    @patch(
        "app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock
    )
    async def test_create_issue_defaults_status_and_priority(self, mock_create, client):
        mock_create.return_value = StubIssue()

        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "A simple task",
            },
        )

        assert resp.status_code == 201
        # Verify service was called with default codes
        call_kwargs = mock_create.call_args
        assert call_kwargs.kwargs["status_code"] == "TODO"
        assert call_kwargs.kwargs["priority_code"] == "MEDIUM"

    @patch(
        "app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock
    )
    async def test_create_issue_project_not_found(self, mock_create, client):
        mock_create.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Some issue",
            },
        )

        assert resp.status_code == 404
        error = resp.json()["error"]
        assert "not found" in error["message"].lower()

    @patch(
        "app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock
    )
    async def test_create_issue_insufficient_permission(self, mock_create, client):
        mock_create.side_effect = InsufficientPermissionException(action="create_issue")

        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Denied issue",
            },
        )

        assert resp.status_code == 403
        error = resp.json()["error"]
        assert "permission" in error["message"].lower()

    @patch(
        "app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock
    )
    async def test_create_issue_invalid_status_code(self, mock_create, client):
        mock_create.side_effect = InvalidStatusCodeException("INVALID")

        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Bad status",
                "status_code": "INVALID",
            },
        )

        assert resp.status_code == 400
        error = resp.json()["error"]
        assert "status" in error["message"].lower()
        assert error["detail"] == "status_code=INVALID"

    @patch(
        "app.routes.v1.issues.issue_service.create_issue", new_callable=AsyncMock
    )
    async def test_create_issue_invalid_priority_code(self, mock_create, client):
        mock_create.side_effect = InvalidPriorityCodeException("INVALID")

        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Bad priority",
                "priority_code": "INVALID",
            },
        )

        assert resp.status_code == 400
        error = resp.json()["error"]
        assert "priority" in error["message"].lower()
        assert error["detail"] == "priority_code=INVALID"

    # --- Validation errors (422) ---

    async def test_create_issue_missing_title(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={"project_id": str(TEST_PROJECT_ID)},
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_issue_empty_title(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={"project_id": str(TEST_PROJECT_ID), "title": ""},
        )
        assert resp.status_code == 422

    async def test_create_issue_title_too_long(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={"project_id": str(TEST_PROJECT_ID), "title": "x" * 256},
        )
        assert resp.status_code == 422

    async def test_create_issue_missing_project_id(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={"title": "No project"},
        )
        assert resp.status_code == 422

    async def test_create_issue_invalid_project_id_format(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={"project_id": "not-a-uuid", "title": "Bad ID"},
        )
        assert resp.status_code == 422

    async def test_create_issue_invalid_story_points(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Bad SP",
                "story_points": 4,
            },
        )
        assert resp.status_code == 422
        # 4 is not in {1, 2, 3, 5, 8, 13}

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
                    "story_points": 8,
                },
            )
            assert resp.status_code == 201

    async def test_create_issue_tag_too_long(self, client):
        resp = await client.post(
            "/api/v1/issues",
            json={
                "project_id": str(TEST_PROJECT_ID),
                "title": "Tag issue",
                "tags": ["x" * 101],
            },
        )
        assert resp.status_code == 422


# ===================================================================
# GET /api/v1/issues/{issue_id}
# ===================================================================


class TestGetIssue:
    @patch(
        "app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock
    )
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

    @patch(
        "app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock
    )
    async def test_get_issue_not_found(self, mock_get, client):
        non_existent = uuid.uuid4()
        mock_get.side_effect = IssueNotFoundException(str(non_existent))

        resp = await client.get(f"/api/v1/issues/{non_existent}")

        assert resp.status_code == 404
        error = resp.json()["error"]
        assert "not found" in error["message"].lower()

    @patch(
        "app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock
    )
    async def test_get_issue_not_project_member(self, mock_get, client):
        mock_get.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 404

    async def test_get_issue_invalid_uuid_format(self, client):
        resp = await client.get("/api/v1/issues/not-a-uuid")
        assert resp.status_code == 422

    @patch(
        "app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock
    )
    async def test_get_issue_includes_tags(self, mock_get, client):
        stub = StubIssue(
            tags=[StubIssueTag(tag="frontend"), StubIssueTag(tag="p1")],
        )
        mock_get.return_value = stub

        resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["tags"] == ["frontend", "p1"]


# ===================================================================
# GET /api/v1/issues?project_id=...
# ===================================================================


class TestListIssues:
    @patch(
        "app.routes.v1.issues.issue_service.list_issues_by_project",
        new_callable=AsyncMock,
    )
    async def test_list_issues_success(self, mock_list, client):
        mock_list.return_value = [
            StubIssue(id=TEST_ISSUE_ID, title="Issue 1"),
            StubIssue(
                id=uuid.UUID("44444444-4444-4444-4444-444444444444"),
                title="Issue 2",
            ),
        ]

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        assert len(body["data"]) == 2
        assert body["data"][0]["title"] == "Issue 1"
        assert body["data"][1]["title"] == "Issue 2"
        mock_list.assert_awaited_once()

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_by_project",
        new_callable=AsyncMock,
    )
    async def test_list_issues_empty(self, mock_list, client):
        mock_list.return_value = []

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        assert resp.status_code == 200
        assert resp.json()["data"] == []

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_by_project",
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
        "app.routes.v1.issues.issue_service.list_issues_by_project",
        new_callable=AsyncMock,
    )
    async def test_list_issues_not_member(self, mock_list, client):
        mock_list.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        assert resp.status_code == 404

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_by_project",
        new_callable=AsyncMock,
    )
    async def test_list_issues_excludes_description(self, mock_list, client):
        """List endpoint uses IssueListItem which omits description."""
        mock_list.return_value = [StubIssue(description="should not appear")]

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


# ===================================================================
# Service layer unit tests (mock repos, test business logic directly)
# ===================================================================


class TestIssueServiceCreateUnit:
    """Unit tests for issue_service.create_issue business logic."""

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_project_deleted(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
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
                status_code="TODO",
                priority_code="MEDIUM",
                reporter_id=TEST_USER_ID,
            )

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_project_not_found_none(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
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
                status_code="TODO",
                priority_code="MEDIUM",
                reporter_id=TEST_USER_ID,
            )

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_user_not_member(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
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
                status_code="TODO",
                priority_code="MEDIUM",
                reporter_id=TEST_USER_ID,
            )

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_viewer_cannot_write(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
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
                status_code="TODO",
                priority_code="MEDIUM",
                reporter_id=TEST_USER_ID,
            )

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_invalid_status(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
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
        mock_issue_repo.get_status_by_code = AsyncMock(return_value=None)

        with pytest.raises(InvalidStatusCodeException):
            await create_issue(
                mock_session,
                project_id=TEST_PROJECT_ID,
                title="Test",
                description=None,
                status_code="NONEXISTENT",
                priority_code="MEDIUM",
                reporter_id=TEST_USER_ID,
            )

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_invalid_priority(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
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
        mock_issue_repo.get_status_by_code = AsyncMock(
            return_value=StubIssueStatus()
        )
        mock_issue_repo.get_priority_by_code = AsyncMock(return_value=None)

        with pytest.raises(InvalidPriorityCodeException):
            await create_issue(
                mock_session,
                project_id=TEST_PROJECT_ID,
                title="Test",
                description=None,
                status_code="TODO",
                priority_code="NONEXISTENT",
                reporter_id=TEST_USER_ID,
            )

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_create_issue_commit_failure(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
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
        mock_issue_repo.get_status_by_code = AsyncMock(
            return_value=StubIssueStatus()
        )
        mock_issue_repo.get_priority_by_code = AsyncMock(
            return_value=StubIssuePriority()
        )
        mock_issue_repo.create = AsyncMock(return_value=StubIssue())

        mock_session.commit = AsyncMock(side_effect=Exception("DB down"))
        mock_session.rollback = AsyncMock()

        with pytest.raises(DatabaseException):
            await create_issue(
                mock_session,
                project_id=TEST_PROJECT_ID,
                title="Test",
                description=None,
                status_code="TODO",
                priority_code="MEDIUM",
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
    async def test_get_issue_user_not_member(self, MockMemberRepo, MockIssueRepo):
        from app.services.issue_service import get_issue_by_id

        mock_session = AsyncMock()
        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.get_by_id = AsyncMock(return_value=StubIssue())

        mock_member_repo = MockMemberRepo.return_value
        mock_member_repo.is_member = AsyncMock(return_value=False)

        with pytest.raises(ProjectNotFoundException):
            await get_issue_by_id(mock_session, TEST_ISSUE_ID, TEST_USER_ID)

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    async def test_get_issue_success(self, MockMemberRepo, MockIssueRepo):
        from app.services.issue_service import get_issue_by_id

        mock_session = AsyncMock()
        stub = StubIssue()

        mock_issue_repo = MockIssueRepo.return_value
        mock_issue_repo.get_by_id = AsyncMock(return_value=stub)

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
    async def test_list_success(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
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

    def test_invalid_status_code(self):
        exc = InvalidStatusCodeException("BAD")
        assert exc.status_code == 400
        assert exc.detail == "status_code=BAD"

    def test_invalid_priority_code(self):
        exc = InvalidPriorityCodeException("BAD")
        assert exc.status_code == 400
        assert exc.detail == "priority_code=BAD"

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
    def test_issue_create_defaults(self):
        from app.schemas.issue import IssueCreate

        data = IssueCreate(project_id=TEST_PROJECT_ID, title="Test")
        assert data.status_code == "TODO"
        assert data.priority_code == "MEDIUM"
        assert data.assignee_id is None
        assert data.due_date is None
        assert data.story_points is None
        assert data.tags is None

    def test_issue_create_all_story_points_valid(self):
        from app.schemas.issue import IssueCreate

        for sp in [1, 2, 3, 5, 8, 13]:
            data = IssueCreate(
                project_id=TEST_PROJECT_ID, title="Test", story_points=sp
            )
            assert data.story_points == sp

    def test_issue_create_story_points_invalid(self):
        from app.schemas.issue import IssueCreate

        with pytest.raises(Exception):
            IssueCreate(
                project_id=TEST_PROJECT_ID, title="Test", story_points=7
            )

    def test_issue_create_tags_trimmed(self):
        from app.schemas.issue import IssueCreate

        data = IssueCreate(
            project_id=TEST_PROJECT_ID,
            title="Test",
            tags=["  backend  ", "  frontend  "],
        )
        assert data.tags == ["backend", "frontend"]

    def test_issue_create_tags_empty_strings_removed(self):
        from app.schemas.issue import IssueCreate

        data = IssueCreate(
            project_id=TEST_PROJECT_ID,
            title="Test",
            tags=["valid", "  ", ""],
        )
        assert data.tags == ["valid"]

    def test_issue_create_tags_too_long_rejected(self):
        from app.schemas.issue import IssueCreate

        with pytest.raises(Exception):
            IssueCreate(
                project_id=TEST_PROJECT_ID,
                title="Test",
                tags=["x" * 101],
            )

    def test_issue_response_extracts_tags_from_orm(self):
        from app.schemas.issue import IssueResponse

        data = IssueResponse.model_validate(StubIssue(
            tags=[StubIssueTag(tag="a"), StubIssueTag(tag="b")]
        ))
        assert data.tags == ["a", "b"]

    def test_issue_response_empty_tags(self):
        from app.schemas.issue import IssueResponse

        data = IssueResponse.model_validate(StubIssue(tags=[]))
        assert data.tags == []

    def test_issue_list_item_excludes_description(self):
        from app.schemas.issue import IssueListItem

        data = IssueListItem.model_validate(StubIssue(description="hidden"))
        dumped = data.model_dump()
        assert "description" not in dumped
