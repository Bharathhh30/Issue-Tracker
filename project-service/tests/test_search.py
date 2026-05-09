"""Tests for filtering, search, pagination, and username enrichment.

Covers:
- GET /api/v1/issues — all filter/search/pagination query params
- Service: list_issues_filtered business logic
- Service: resolve_usernames Redis-first + auth-service fallback
- Repository: filter_by_project query construction
"""

import uuid
from datetime import UTC, date, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.exceptions import ProjectNotFoundException
from tests.conftest import (
    TEST_PROJECT_ID,
    TEST_USER_ID,
    StubProject,
)
from tests.test_issues import (
    TEST_ISSUE_ID,
    TEST_PRIORITY_ID,
    TEST_STATUS_ID,
    TEST_TAG_ID_1,
    StubIssue,
    StubIssueTag,
    StubTag,
)

NOW = datetime(2025, 6, 1, 12, 0, 0, tzinfo=UTC)

TEST_ASSIGNEE_ID = uuid.UUID("66666666-6666-6666-6666-666666666666")
TEST_ISSUE_ID_2 = uuid.UUID("77777777-7777-7777-7777-777777777777")


# ===================================================================
# GET /api/v1/issues — filtering, search, pagination (route layer)
# ===================================================================


class TestListIssuesFiltered:
    """Route-level integration tests for the filtered issue list endpoint."""

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_filter_by_status_id_passes_param(self, mock_list, client):
        """status_id query param is forwarded to the service."""
        mock_list.return_value = ([StubIssue()], 1)

        resp = await client.get(
            "/api/v1/issues",
            params={
                "project_id": str(TEST_PROJECT_ID),
                "status_id": str(TEST_STATUS_ID),
            },
        )

        assert resp.status_code == 200
        _kwargs = mock_list.call_args.kwargs
        assert _kwargs["status_id"] == TEST_STATUS_ID

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_filter_by_priority_id_passes_param(self, mock_list, client):
        """priority_id query param is forwarded to the service."""
        mock_list.return_value = ([StubIssue()], 1)

        resp = await client.get(
            "/api/v1/issues",
            params={
                "project_id": str(TEST_PROJECT_ID),
                "priority_id": str(TEST_PRIORITY_ID),
            },
        )

        assert resp.status_code == 200
        _kwargs = mock_list.call_args.kwargs
        assert _kwargs["priority_id"] == TEST_PRIORITY_ID

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_filter_by_assignee_id_passes_param(self, mock_list, client):
        """assignee_id query param is forwarded to the service."""
        mock_list.return_value = ([StubIssue(assignee_id=TEST_ASSIGNEE_ID)], 1)

        resp = await client.get(
            "/api/v1/issues",
            params={
                "project_id": str(TEST_PROJECT_ID),
                "assignee_id": str(TEST_ASSIGNEE_ID),
            },
        )

        assert resp.status_code == 200
        _kwargs = mock_list.call_args.kwargs
        assert _kwargs["assignee_id"] == TEST_ASSIGNEE_ID

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_multiple_filters_combined(self, mock_list, client):
        """All filter params can be combined in a single request."""
        mock_list.return_value = ([StubIssue()], 1)

        resp = await client.get(
            "/api/v1/issues",
            params={
                "project_id": str(TEST_PROJECT_ID),
                "status_id": str(TEST_STATUS_ID),
                "priority_id": str(TEST_PRIORITY_ID),
                "assignee_id": str(TEST_ASSIGNEE_ID),
            },
        )

        assert resp.status_code == 200
        _kwargs = mock_list.call_args.kwargs
        assert _kwargs["status_id"] == TEST_STATUS_ID
        assert _kwargs["priority_id"] == TEST_PRIORITY_ID
        assert _kwargs["assignee_id"] == TEST_ASSIGNEE_ID

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_search_query_passes_param(self, mock_list, client):
        """search query param is forwarded to the service."""
        mock_list.return_value = ([StubIssue()], 1)

        resp = await client.get(
            "/api/v1/issues",
            params={
                "project_id": str(TEST_PROJECT_ID),
                "search": "login bug",
            },
        )

        assert resp.status_code == 200
        _kwargs = mock_list.call_args.kwargs
        assert _kwargs["search"] == "login bug"

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_filters_and_search_combined(self, mock_list, client):
        """Filters and search can be used together."""
        mock_list.return_value = ([StubIssue()], 1)

        resp = await client.get(
            "/api/v1/issues",
            params={
                "project_id": str(TEST_PROJECT_ID),
                "status_id": str(TEST_STATUS_ID),
                "search": "login",
            },
        )

        assert resp.status_code == 200
        _kwargs = mock_list.call_args.kwargs
        assert _kwargs["status_id"] == TEST_STATUS_ID
        assert _kwargs["search"] == "login"

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_default_pagination_applied(self, mock_list, client):
        """Default limit=20 and offset=0 are applied when not specified."""
        mock_list.return_value = ([], 0)

        await client.get("/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)})

        _kwargs = mock_list.call_args.kwargs
        assert _kwargs["limit"] == 20
        assert _kwargs["offset"] == 0

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_custom_limit_and_offset(self, mock_list, client):
        """Custom limit and offset are forwarded to the service."""
        mock_list.return_value = ([StubIssue()], 50)

        resp = await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID), "limit": 10, "offset": 30},
        )

        assert resp.status_code == 200
        _kwargs = mock_list.call_args.kwargs
        assert _kwargs["limit"] == 10
        assert _kwargs["offset"] == 30

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_has_next_true_when_more_pages_exist(self, mock_list, client):
        """has_next is True when offset+limit < total."""
        mock_list.return_value = ([StubIssue()], 100)

        resp = await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID), "limit": 10, "offset": 0},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == 100
        assert body["has_next"] is True

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_has_next_false_on_last_page(self, mock_list, client):
        """has_next is False when offset+limit >= total."""
        mock_list.return_value = ([StubIssue()], 5)

        resp = await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID), "limit": 10, "offset": 0},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == 5
        assert body["has_next"] is False

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_has_next_false_on_exact_boundary(self, mock_list, client):
        """has_next is False when offset+limit == total exactly."""
        mock_list.return_value = ([StubIssue()], 20)

        resp = await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID), "limit": 20, "offset": 0},
        )

        body = resp.json()
        assert body["has_next"] is False

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_response_contains_all_issue_fields(self, mock_list, client):
        """Response includes all required issue data fields."""
        stub = StubIssue(
            assignee_id=TEST_ASSIGNEE_ID,
            due_date=date(2026, 6, 15),
            story_points=5,
            tags=[StubIssueTag(tag_id=TEST_TAG_ID_1, tag=StubTag())],
        )
        mock_list.return_value = ([stub], 1)

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        assert resp.status_code == 200
        item = resp.json()["data"][0]
        assert item["id"] == str(TEST_ISSUE_ID)
        assert item["project_id"] == str(TEST_PROJECT_ID)
        assert item["issue_key"] == "MP-1"
        assert item["title"] == "Fix login bug"
        assert item["status"]["code"] == "TODO"
        assert item["priority"]["code"] == "MEDIUM"
        assert item["assignee_id"] == str(TEST_ASSIGNEE_ID)
        assert item["reporter_id"] == str(TEST_USER_ID)
        assert item["due_date"] == "2026-06-15"
        assert item["story_points"] == 5
        assert len(item["tags"]) == 1
        # description must NOT be in list items
        assert "description" not in item

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_username_enrichment_present_in_response(self, mock_list, client):
        """reporter_username and assignee_username are included in each list item.

        The conftest mock Redis returns 'testuser' for all UUIDs (cache hit path).
        """
        stub = StubIssue(assignee_id=TEST_ASSIGNEE_ID)
        mock_list.return_value = ([stub], 1)

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        assert resp.status_code == 200
        item = resp.json()["data"][0]
        assert item["reporter_username"] == "testuser"
        assert item["assignee_username"] == "testuser"

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_assignee_username_none_when_no_assignee(self, mock_list, client):
        """assignee_username is None when assignee_id is None."""
        stub = StubIssue(assignee_id=None)
        mock_list.return_value = ([stub], 1)

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        assert resp.status_code == 200
        item = resp.json()["data"][0]
        assert item["assignee_username"] is None

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_usernames_resolved_in_single_batch(self, mock_list, client):
        """All user IDs across the page are resolved in one resolve_usernames call."""
        issues = [
            StubIssue(id=TEST_ISSUE_ID, assignee_id=TEST_ASSIGNEE_ID),
            StubIssue(id=TEST_ISSUE_ID_2, assignee_id=TEST_ASSIGNEE_ID),
        ]
        mock_list.return_value = (issues, 2)

        with patch(
            "app.routes.v1.issues.resolve_usernames", new_callable=AsyncMock
        ) as mock_resolve:
            mock_resolve.return_value = {
                TEST_USER_ID: "reporter",
                TEST_ASSIGNEE_ID: "assignee",
            }
            resp = await client.get(
                "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
            )

        assert resp.status_code == 200
        # resolve_usernames called exactly once for the whole page
        mock_resolve.assert_awaited_once()
        called_ids = mock_resolve.call_args.args[0]
        assert TEST_USER_ID in called_ids
        assert TEST_ASSIGNEE_ID in called_ids

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_username_falls_back_to_none_on_enrichment_failure(
        self, mock_list, client
    ):
        """If resolve_usernames returns no entry, username fields are None."""
        mock_list.return_value = ([StubIssue()], 1)

        with patch(
            "app.routes.v1.issues.resolve_usernames", new_callable=AsyncMock
        ) as mock_resolve:
            mock_resolve.return_value = {}
            resp = await client.get(
                "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
            )

        assert resp.status_code == 200
        item = resp.json()["data"][0]
        assert item["reporter_username"] is None
        assert item["assignee_username"] is None

    # --- Validation: invalid query params ---

    async def test_invalid_status_id_format(self, client):
        resp = await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID), "status_id": "bad-uuid"},
        )
        assert resp.status_code == 422

    async def test_invalid_priority_id_format(self, client):
        resp = await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID), "priority_id": "not-a-uuid"},
        )
        assert resp.status_code == 422

    async def test_invalid_assignee_id_format(self, client):
        resp = await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID), "assignee_id": "nope"},
        )
        assert resp.status_code == 422

    async def test_limit_zero_rejected(self, client):
        resp = await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID), "limit": 0},
        )
        assert resp.status_code == 422

    async def test_limit_above_max_rejected(self, client):
        resp = await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID), "limit": 101},
        )
        assert resp.status_code == 422

    async def test_negative_offset_rejected(self, client):
        resp = await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID), "offset": -1},
        )
        assert resp.status_code == 422

    async def test_search_query_too_long_rejected(self, client):
        resp = await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID), "search": "x" * 501},
        )
        assert resp.status_code == 422

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_consistent_response_format(self, mock_list, client):
        """Response always has data, total, has_next, message."""
        mock_list.return_value = ([], 0)

        resp = await client.get(
            "/api/v1/issues", params={"project_id": str(TEST_PROJECT_ID)}
        )

        body = resp.json()
        assert "data" in body
        assert "total" in body
        assert "has_next" in body
        assert "message" in body


# ===================================================================
# GET /api/v1/issues/{id} — username enrichment
# ===================================================================


class TestGetIssueEnrichment:
    """Tests that GET single issue returns username fields."""

    @patch("app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock)
    async def test_get_issue_includes_reporter_username(self, mock_get, client):
        """reporter_username is populated from Redis cache."""
        mock_get.return_value = StubIssue()

        resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["reporter_username"] == "testuser"

    @patch("app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock)
    async def test_get_issue_includes_assignee_username(self, mock_get, client):
        """assignee_username is populated when assignee_id is set."""
        mock_get.return_value = StubIssue(assignee_id=TEST_ASSIGNEE_ID)

        resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["assignee_username"] == "testuser"

    @patch("app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock)
    async def test_get_issue_assignee_username_none_when_no_assignee(
        self, mock_get, client
    ):
        mock_get.return_value = StubIssue(assignee_id=None)

        resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 200
        assert resp.json()["data"]["assignee_username"] is None

    @patch("app.routes.v1.issues.issue_service.get_issue_by_id", new_callable=AsyncMock)
    async def test_get_issue_username_none_on_enrichment_failure(
        self, mock_get, client
    ):
        """If resolve_usernames returns nothing, username fields are None."""
        mock_get.return_value = StubIssue()

        with patch(
            "app.routes.v1.issues.resolve_usernames", new_callable=AsyncMock
        ) as mock_resolve:
            mock_resolve.return_value = {}
            resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}")

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["reporter_username"] is None


# ===================================================================
# Service unit tests: list_issues_filtered
# ===================================================================


class TestListIssuesFilteredService:
    """Unit tests for issue_service.list_issues_filtered."""

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_project_not_found_raises(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import list_issues_filtered

        mock_session = AsyncMock()
        MockProjectRepo.return_value.get_by_id = AsyncMock(return_value=None)

        with pytest.raises(ProjectNotFoundException):
            await list_issues_filtered(mock_session, TEST_PROJECT_ID, TEST_USER_ID)

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_deleted_project_raises(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import list_issues_filtered

        mock_session = AsyncMock()
        MockProjectRepo.return_value.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=True)
        )

        with pytest.raises(ProjectNotFoundException):
            await list_issues_filtered(mock_session, TEST_PROJECT_ID, TEST_USER_ID)

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_non_member_raises(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        from app.services.issue_service import list_issues_filtered

        mock_session = AsyncMock()
        MockProjectRepo.return_value.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )
        MockMemberRepo.return_value.is_member = AsyncMock(return_value=False)

        with pytest.raises(ProjectNotFoundException):
            await list_issues_filtered(mock_session, TEST_PROJECT_ID, TEST_USER_ID)

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_passes_all_params_to_repo(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        """Service forwards all filter/pagination params to the repository."""
        from app.services.issue_service import list_issues_filtered

        mock_session = AsyncMock()
        MockProjectRepo.return_value.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )
        MockMemberRepo.return_value.is_member = AsyncMock(return_value=True)
        mock_repo = MockIssueRepo.return_value
        mock_repo.filter_by_project = AsyncMock(return_value=([StubIssue()], 1))

        issues, total = await list_issues_filtered(
            mock_session,
            TEST_PROJECT_ID,
            TEST_USER_ID,
            status_id=TEST_STATUS_ID,
            priority_id=TEST_PRIORITY_ID,
            assignee_id=TEST_ASSIGNEE_ID,
            search="login",
            limit=5,
            offset=10,
        )

        mock_repo.filter_by_project.assert_awaited_once_with(
            TEST_PROJECT_ID,
            status_id=TEST_STATUS_ID,
            priority_id=TEST_PRIORITY_ID,
            assignee_id=TEST_ASSIGNEE_ID,
            tag_ids=None,
            search="login",
            limit=5,
            offset=10,
        )
        assert total == 1
        assert len(issues) == 1

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_no_filters_passes_defaults(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        """Service passes None for all optional filters when not provided."""
        from app.services.issue_service import list_issues_filtered

        mock_session = AsyncMock()
        MockProjectRepo.return_value.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )
        MockMemberRepo.return_value.is_member = AsyncMock(return_value=True)
        mock_repo = MockIssueRepo.return_value
        mock_repo.filter_by_project = AsyncMock(return_value=([], 0))

        await list_issues_filtered(mock_session, TEST_PROJECT_ID, TEST_USER_ID)

        mock_repo.filter_by_project.assert_awaited_once_with(
            TEST_PROJECT_ID,
            status_id=None,
            priority_id=None,
            assignee_id=None,
            tag_ids=None,
            search=None,
            limit=20,
            offset=0,
        )


# ===================================================================
# Service unit tests: resolve_usernames
# ===================================================================


class TestResolveUsernames:
    """Unit tests for the Redis-first username resolution helper."""

    async def test_empty_set_returns_empty_dict(self):
        from app.services.user_enrichment import resolve_usernames

        mock_redis = AsyncMock()
        mock_settings = MagicMock()
        result = await resolve_usernames(set(), mock_redis, mock_settings)
        assert result == {}
        mock_redis.get.assert_not_called()

    async def test_all_cache_hits_skip_auth_service(self):
        """When all UUIDs are in Redis, auth-service is never called."""
        from app.services.user_enrichment import resolve_usernames

        uid1 = TEST_USER_ID
        uid2 = TEST_ASSIGNEE_ID
        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(side_effect=["alice", "bob"])
        mock_settings = MagicMock()

        with patch(
            "app.services.user_enrichment.fetch_users_batch", new_callable=AsyncMock
        ) as mock_fetch:
            result = await resolve_usernames({uid1, uid2}, mock_redis, mock_settings)

        mock_fetch.assert_not_called()
        assert result[uid1] in ("alice", "bob")
        assert result[uid2] in ("alice", "bob")

    async def test_cache_miss_calls_auth_service(self):
        """Cache misses trigger a fetch_users_batch call."""
        from app.services.user_enrichment import resolve_usernames

        uid = TEST_USER_ID
        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value=None)  # cache miss
        mock_redis.set = AsyncMock()
        mock_settings = MagicMock()

        with patch(
            "app.services.user_enrichment.fetch_users_batch", new_callable=AsyncMock
        ) as mock_fetch:
            mock_fetch.return_value = {str(uid): "alice"}
            result = await resolve_usernames({uid}, mock_redis, mock_settings)

        mock_fetch.assert_awaited_once()
        assert result[uid] == "alice"

    async def test_fetched_usernames_are_cached_in_redis(self):
        """After fetching from auth-service, result is stored in Redis."""
        from app.services.user_enrichment import resolve_usernames

        uid = TEST_USER_ID
        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value=None)
        mock_redis.set = AsyncMock()
        mock_settings = MagicMock()

        with patch(
            "app.services.user_enrichment.fetch_users_batch", new_callable=AsyncMock
        ) as mock_fetch:
            mock_fetch.return_value = {str(uid): "alice"}
            await resolve_usernames({uid}, mock_redis, mock_settings)

        # set must be called with the fetched username
        mock_redis.set.assert_awaited_once()
        set_args = mock_redis.set.call_args
        assert "alice" in set_args.args or "alice" in set_args.kwargs.values()

    async def test_auth_service_failure_returns_none_for_misses(self):
        """When auth-service call fails, missing UUIDs map to None."""
        from app.services.user_enrichment import resolve_usernames

        uid = TEST_USER_ID
        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value=None)
        mock_redis.set = AsyncMock()
        mock_settings = MagicMock()

        with patch(
            "app.services.user_enrichment.fetch_users_batch", new_callable=AsyncMock
        ) as mock_fetch:
            mock_fetch.side_effect = Exception("connection refused")
            result = await resolve_usernames({uid}, mock_redis, mock_settings)

        assert result[uid] is None

    async def test_partial_cache_hit(self):
        """One user in cache, one miss — only miss goes to auth-service."""
        from app.services.user_enrichment import resolve_usernames

        uid_cached = TEST_USER_ID
        uid_miss = TEST_ASSIGNEE_ID

        # Key-based lookup so set iteration order doesn't matter
        _cache = {
            f"user:cache:{uid_cached}": "alice",
            f"user:cache:{uid_miss}": None,
        }

        async def _get(key: str):
            return _cache.get(key)

        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(side_effect=_get)
        mock_redis.set = AsyncMock()
        mock_settings = MagicMock()

        with patch(
            "app.services.user_enrichment.fetch_users_batch", new_callable=AsyncMock
        ) as mock_fetch:
            mock_fetch.return_value = {str(uid_miss): "bob"}
            result = await resolve_usernames(
                {uid_cached, uid_miss}, mock_redis, mock_settings
            )

        # Only the miss was sent to auth-service
        called_ids = mock_fetch.call_args.args[0]
        assert len(called_ids) == 1

        # Both UUIDs are resolved correctly
        assert result[uid_cached] == "alice"
        assert result[uid_miss] == "bob"

    async def test_user_absent_from_auth_service_maps_to_none(self):
        """If auth-service doesn't return a UUID, it maps to None."""
        from app.services.user_enrichment import resolve_usernames

        uid = TEST_USER_ID
        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value=None)
        mock_redis.set = AsyncMock()
        mock_settings = MagicMock()

        with patch(
            "app.services.user_enrichment.fetch_users_batch", new_callable=AsyncMock
        ) as mock_fetch:
            mock_fetch.return_value = {}  # user not found
            result = await resolve_usernames({uid}, mock_redis, mock_settings)

        assert result[uid] is None


# ===================================================================
# Repository unit tests: filter_by_project
# ===================================================================


class TestFilterByProjectRepo:
    """Unit tests for IssueRepository.filter_by_project."""

    def _make_session(self) -> AsyncMock:
        session = AsyncMock()
        session.execute = AsyncMock()
        return session

    def _build_mock_execute(self, count: int, rows: list):
        """Return side_effect list for two sequential session.execute calls."""
        count_result = MagicMock()
        count_result.scalar_one.return_value = count

        rows_result = MagicMock()
        rows_result.scalars.return_value.all.return_value = rows

        return [count_result, rows_result]

    async def test_returns_tuple_of_list_and_count(self):
        from app.repositories.issue_repo import IssueRepository

        session = self._make_session()
        stub = StubIssue()
        session.execute.side_effect = self._build_mock_execute(1, [stub])

        repo = IssueRepository(session)
        result = await repo.filter_by_project(TEST_PROJECT_ID)

        assert isinstance(result, tuple)
        issues, total = result
        assert total == 1
        assert issues == [stub]

    async def test_empty_result(self):
        from app.repositories.issue_repo import IssueRepository

        session = self._make_session()
        session.execute.side_effect = self._build_mock_execute(0, [])

        repo = IssueRepository(session)
        issues, total = await repo.filter_by_project(TEST_PROJECT_ID)

        assert total == 0
        assert issues == []

    async def test_operational_error_raises_db_connection_exception(self):
        from sqlalchemy.exc import OperationalError

        from app.exceptions import DatabaseConnectionException
        from app.repositories.issue_repo import IssueRepository

        session = self._make_session()
        session.execute.side_effect = OperationalError("conn", None, None)

        repo = IssueRepository(session)
        with pytest.raises(DatabaseConnectionException):
            await repo.filter_by_project(TEST_PROJECT_ID)

    async def test_sqlalchemy_error_raises_db_exception(self):
        from sqlalchemy.exc import SQLAlchemyError

        from app.exceptions import DatabaseException
        from app.repositories.issue_repo import IssueRepository

        session = self._make_session()
        session.execute.side_effect = SQLAlchemyError("generic")

        repo = IssueRepository(session)
        with pytest.raises(DatabaseException):
            await repo.filter_by_project(TEST_PROJECT_ID)

    async def test_two_execute_calls_made(self):
        """filter_by_project runs exactly two queries: COUNT then SELECT."""
        from app.repositories.issue_repo import IssueRepository

        session = self._make_session()
        session.execute.side_effect = self._build_mock_execute(3, [StubIssue()] * 3)

        repo = IssueRepository(session)
        await repo.filter_by_project(TEST_PROJECT_ID)

        assert session.execute.call_count == 2


# ===================================================================
# Route-level tests: tag filter and tag search
# ===================================================================

TEST_TAG_ID_2 = uuid.UUID("88888888-8888-8888-8888-888888888888")


class TestTagFilterRoute:
    """Route-level tests for tag_ids filter and tag name search."""

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_single_tag_id_forwarded_to_service(self, mock_list, client):
        """A single tag_ids param is forwarded as a list to the service."""
        mock_list.return_value = ([StubIssue()], 1)

        resp = await client.get(
            "/api/v1/issues",
            params={
                "project_id": str(TEST_PROJECT_ID),
                "tag_ids": str(TEST_TAG_ID_1),
            },
        )

        assert resp.status_code == 200
        call_kwargs = mock_list.call_args.kwargs
        assert call_kwargs["tag_ids"] == [TEST_TAG_ID_1]

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_multiple_tag_ids_forwarded_to_service(self, mock_list, client):
        """Multiple tag_ids params are all forwarded to the service."""
        mock_list.return_value = ([StubIssue()], 1)

        resp = await client.get(
            "/api/v1/issues",
            params=[
                ("project_id", str(TEST_PROJECT_ID)),
                ("tag_ids", str(TEST_TAG_ID_1)),
                ("tag_ids", str(TEST_TAG_ID_2)),
            ],
        )

        assert resp.status_code == 200
        call_kwargs = mock_list.call_args.kwargs
        assert set(call_kwargs["tag_ids"]) == {TEST_TAG_ID_1, TEST_TAG_ID_2}

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_no_tag_ids_passes_none_to_service(self, mock_list, client):
        """When no tag_ids are provided, service receives None."""
        mock_list.return_value = ([], 0)

        await client.get(
            "/api/v1/issues",
            params={"project_id": str(TEST_PROJECT_ID)},
        )

        call_kwargs = mock_list.call_args.kwargs
        assert call_kwargs["tag_ids"] is None

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_tag_ids_combined_with_other_filters(self, mock_list, client):
        """tag_ids can be combined with status, priority, and search filters."""
        mock_list.return_value = ([StubIssue()], 1)

        resp = await client.get(
            "/api/v1/issues",
            params={
                "project_id": str(TEST_PROJECT_ID),
                "status_id": str(TEST_STATUS_ID),
                "tag_ids": str(TEST_TAG_ID_1),
                "search": "login",
            },
        )

        assert resp.status_code == 200
        call_kwargs = mock_list.call_args.kwargs
        assert call_kwargs["status_id"] == TEST_STATUS_ID
        assert call_kwargs["tag_ids"] == [TEST_TAG_ID_1]
        assert call_kwargs["search"] == "login"

    async def test_invalid_tag_id_format_rejected(self, client):
        """Non-UUID value for tag_ids returns 422."""
        resp = await client.get(
            "/api/v1/issues",
            params={
                "project_id": str(TEST_PROJECT_ID),
                "tag_ids": "not-a-uuid",
            },
        )
        assert resp.status_code == 422

    @patch(
        "app.routes.v1.issues.issue_service.list_issues_filtered",
        new_callable=AsyncMock,
    )
    async def test_tag_search_param_forwarded(self, mock_list, client):
        """search param (which now also matches tag names) is forwarded correctly."""
        mock_list.return_value = ([StubIssue()], 1)

        resp = await client.get(
            "/api/v1/issues",
            params={
                "project_id": str(TEST_PROJECT_ID),
                "search": "backend",
            },
        )

        assert resp.status_code == 200
        call_kwargs = mock_list.call_args.kwargs
        assert call_kwargs["search"] == "backend"


# ===================================================================
# Service unit tests: tag_ids forwarding
# ===================================================================


class TestTagFilterService:
    """Unit tests for tag_ids passthrough in list_issues_filtered."""

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_tag_ids_forwarded_to_repo(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        """tag_ids list is passed as-is to filter_by_project."""
        from app.services.issue_service import list_issues_filtered

        mock_session = AsyncMock()
        MockProjectRepo.return_value.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )
        MockMemberRepo.return_value.is_member = AsyncMock(return_value=True)
        mock_repo = MockIssueRepo.return_value
        mock_repo.filter_by_project = AsyncMock(return_value=([], 0))

        await list_issues_filtered(
            mock_session,
            TEST_PROJECT_ID,
            TEST_USER_ID,
            tag_ids=[TEST_TAG_ID_1, TEST_TAG_ID_2],
        )

        call_kwargs = mock_repo.filter_by_project.call_args.kwargs
        assert call_kwargs["tag_ids"] == [TEST_TAG_ID_1, TEST_TAG_ID_2]

    @patch("app.services.issue_service.IssueRepository")
    @patch("app.services.issue_service.MemberRepository")
    @patch("app.services.issue_service.ProjectRepository")
    async def test_empty_tag_ids_passes_none_to_repo(
        self, MockProjectRepo, MockMemberRepo, MockIssueRepo
    ):
        """Empty list for tag_ids is normalized to None before repo call."""
        from app.services.issue_service import list_issues_filtered

        mock_session = AsyncMock()
        MockProjectRepo.return_value.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=False)
        )
        MockMemberRepo.return_value.is_member = AsyncMock(return_value=True)
        mock_repo = MockIssueRepo.return_value
        mock_repo.filter_by_project = AsyncMock(return_value=([], 0))

        await list_issues_filtered(
            mock_session,
            TEST_PROJECT_ID,
            TEST_USER_ID,
            tag_ids=[],
        )

        call_kwargs = mock_repo.filter_by_project.call_args.kwargs
        assert call_kwargs["tag_ids"] is None
