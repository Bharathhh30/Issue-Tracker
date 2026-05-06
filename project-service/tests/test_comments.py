"""Tests for the Comments API.

Covers:
- POST /api/v1/issues/{id}/comments — create comment
- GET  /api/v1/issues/{id}/comments — list comments (paginated)
- PATCH /api/v1/issues/{id}/comments/{cid} — update comment
- DELETE /api/v1/issues/{id}/comments/{cid} — soft-delete comment
- Service unit tests: create, list, update, delete, guard logic
- Repository unit tests: create, get_by_id, get_by_issue, update, soft_delete
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.exceptions import (
    CannotEditCommentException,
    CommentNotFoundException,
    IssueNotFoundException,
    ProjectNotFoundException,
)
from tests.conftest import TEST_PROJECT_ID, TEST_USER_ID

# ---------------------------------------------------------------------------
# Fixed test IDs
# ---------------------------------------------------------------------------
TEST_ISSUE_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
TEST_COMMENT_ID = uuid.UUID("aaaabbbb-cccc-dddd-eeee-ffffaaaabbbb")
OTHER_USER_ID = uuid.UUID("eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee")

NOW = datetime(2025, 6, 1, 12, 0, 0, tzinfo=UTC)


# ---------------------------------------------------------------------------
# Stub objects
# ---------------------------------------------------------------------------
@dataclass
class StubComment:
    id: uuid.UUID = TEST_COMMENT_ID
    issue_id: uuid.UUID = TEST_ISSUE_ID
    author_id: uuid.UUID = TEST_USER_ID
    author_username: str | None = "testuser"
    content: str = "This is a comment"
    created_at: datetime = NOW
    updated_at: datetime = NOW


# ---------------------------------------------------------------------------
# Helper: build a CommentResponse-like dict for mocks that return schemas
# ---------------------------------------------------------------------------
def _stub_comment_response(**kwargs) -> StubComment:
    return StubComment(**kwargs)


# ===================================================================
# POST /api/v1/issues/{issue_id}/comments
# ===================================================================


class TestCreateComment:
    @patch(
        "app.routes.v1.comments.comment_service.create_comment",
        new_callable=AsyncMock,
    )
    async def test_create_comment_success(self, mock_create, client):
        """201 — comment created and returned with author_username."""
        mock_create.return_value = StubComment()

        resp = await client.post(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            json={"content": "This is a comment"},
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert data["id"] == str(TEST_COMMENT_ID)
        assert data["issue_id"] == str(TEST_ISSUE_ID)
        assert data["author_id"] == str(TEST_USER_ID)
        assert data["content"] == "This is a comment"
        assert data["author_username"] == "testuser"
        mock_create.assert_awaited_once()

    @patch(
        "app.routes.v1.comments.comment_service.create_comment",
        new_callable=AsyncMock,
    )
    async def test_create_comment_args_forwarded(self, mock_create, client):
        """Service is called with correct issue_id, author_id, content."""
        mock_create.return_value = StubComment()

        await client.post(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            json={"content": "Hello world"},
        )

        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["issue_id"] == TEST_ISSUE_ID
        assert call_kwargs["author_id"] == TEST_USER_ID
        assert call_kwargs["content"] == "Hello world"

    @patch(
        "app.routes.v1.comments.comment_service.create_comment",
        new_callable=AsyncMock,
    )
    async def test_create_comment_issue_not_found(self, mock_create, client):
        """404 — issue does not exist."""
        mock_create.side_effect = IssueNotFoundException(str(TEST_ISSUE_ID))

        resp = await client.post(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            json={"content": "Hello"},
        )

        assert resp.status_code == 404
        assert "not found" in resp.json()["error"]["message"].lower()

    @patch(
        "app.routes.v1.comments.comment_service.create_comment",
        new_callable=AsyncMock,
    )
    async def test_create_comment_not_a_member(self, mock_create, client):
        """404 — caller is not a member of the issue's project."""
        mock_create.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.post(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            json={"content": "Hello"},
        )

        assert resp.status_code == 404

    async def test_create_comment_no_auth(self, unauthed_client):
        """401 — no JWT provided."""
        resp = await unauthed_client.post(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            json={"content": "Hello"},
        )
        assert resp.status_code == 401

    async def test_create_comment_empty_content(self, client):
        """422 — content cannot be empty."""
        resp = await client.post(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            json={"content": ""},
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_comment_missing_content(self, client):
        """422 — content field is required."""
        resp = await client.post(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            json={},
        )
        assert resp.status_code == 422

    async def test_create_comment_content_too_long(self, client):
        """422 — content exceeds 10 000 chars."""
        resp = await client.post(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            json={"content": "x" * 10001},
        )
        assert resp.status_code == 422

    async def test_create_comment_invalid_issue_uuid(self, client):
        """422 — issue_id path param is not a valid UUID."""
        resp = await client.post(
            "/api/v1/issues/not-a-uuid/comments",
            json={"content": "Hello"},
        )
        assert resp.status_code == 422


# ===================================================================
# GET /api/v1/issues/{issue_id}/comments
# ===================================================================


class TestListComments:
    @patch(
        "app.routes.v1.comments.comment_service.list_comments",
        new_callable=AsyncMock,
    )
    async def test_list_comments_success(self, mock_list, client):
        """200 — returns paginated comment list."""
        mock_list.return_value = ([StubComment()], 1)

        resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}/comments")

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        assert body["total"] == 1
        assert body["has_next"] is False
        assert len(body["data"]) == 1
        data = body["data"][0]
        assert data["id"] == str(TEST_COMMENT_ID)
        assert data["content"] == "This is a comment"
        assert data["author_username"] == "testuser"

    @patch(
        "app.routes.v1.comments.comment_service.list_comments",
        new_callable=AsyncMock,
    )
    async def test_list_comments_empty(self, mock_list, client):
        """200 — returns empty list when no comments exist."""
        mock_list.return_value = ([], 0)

        resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}/comments")

        assert resp.status_code == 200
        body = resp.json()
        assert body["data"] == []
        assert body["total"] == 0
        assert body["has_next"] is False

    @patch(
        "app.routes.v1.comments.comment_service.list_comments",
        new_callable=AsyncMock,
    )
    async def test_list_comments_has_next_true(self, mock_list, client):
        """has_next is true when offset+limit < total."""
        mock_list.return_value = ([StubComment()], 10)

        resp = await client.get(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            params={"limit": 1, "offset": 0},
        )

        body = resp.json()
        assert body["total"] == 10
        assert body["has_next"] is True

    @patch(
        "app.routes.v1.comments.comment_service.list_comments",
        new_callable=AsyncMock,
    )
    async def test_list_comments_pagination_params_forwarded(self, mock_list, client):
        """limit and offset are forwarded to the service."""
        mock_list.return_value = ([], 0)

        await client.get(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            params={"limit": 5, "offset": 10},
        )

        call_kwargs = mock_list.call_args.kwargs
        assert call_kwargs["limit"] == 5
        assert call_kwargs["offset"] == 10

    @patch(
        "app.routes.v1.comments.comment_service.list_comments",
        new_callable=AsyncMock,
    )
    async def test_list_comments_issue_not_found(self, mock_list, client):
        """404 — issue does not exist."""
        mock_list.side_effect = IssueNotFoundException(str(TEST_ISSUE_ID))

        resp = await client.get(f"/api/v1/issues/{TEST_ISSUE_ID}/comments")

        assert resp.status_code == 404

    async def test_list_comments_no_auth(self, unauthed_client):
        """401 — no JWT provided."""
        resp = await unauthed_client.get(f"/api/v1/issues/{TEST_ISSUE_ID}/comments")
        assert resp.status_code == 401

    async def test_list_comments_limit_zero(self, client):
        """422 — limit must be at least 1."""
        resp = await client.get(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            params={"limit": 0},
        )
        assert resp.status_code == 422

    async def test_list_comments_limit_over_max(self, client):
        """422 — limit cannot exceed 100."""
        resp = await client.get(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            params={"limit": 101},
        )
        assert resp.status_code == 422

    async def test_list_comments_negative_offset(self, client):
        """422 — offset cannot be negative."""
        resp = await client.get(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments",
            params={"offset": -1},
        )
        assert resp.status_code == 422


# ===================================================================
# PATCH /api/v1/issues/{issue_id}/comments/{comment_id}
# ===================================================================


class TestUpdateComment:
    @patch(
        "app.routes.v1.comments.comment_service.update_comment",
        new_callable=AsyncMock,
    )
    async def test_update_comment_success(self, mock_update, client):
        """200 — comment updated and returned."""
        mock_update.return_value = StubComment(content="Updated content")

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}",
            json={"content": "Updated content"},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        assert body["data"]["content"] == "Updated content"
        mock_update.assert_awaited_once()

    @patch(
        "app.routes.v1.comments.comment_service.update_comment",
        new_callable=AsyncMock,
    )
    async def test_update_comment_args_forwarded(self, mock_update, client):
        """Service receives correct comment_id, user_id, content."""
        mock_update.return_value = StubComment()

        await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}",
            json={"content": "New text"},
        )

        call_kwargs = mock_update.call_args.kwargs
        assert call_kwargs["comment_id"] == TEST_COMMENT_ID
        assert call_kwargs["user_id"] == TEST_USER_ID
        assert call_kwargs["content"] == "New text"

    @patch(
        "app.routes.v1.comments.comment_service.update_comment",
        new_callable=AsyncMock,
    )
    async def test_update_comment_not_author(self, mock_update, client):
        """403 — caller is not the comment author."""
        mock_update.side_effect = CannotEditCommentException()

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}",
            json={"content": "Hacked"},
        )

        assert resp.status_code == 403
        assert "author" in resp.json()["error"]["message"].lower()

    @patch(
        "app.routes.v1.comments.comment_service.update_comment",
        new_callable=AsyncMock,
    )
    async def test_update_comment_not_found(self, mock_update, client):
        """404 — comment does not exist."""
        mock_update.side_effect = CommentNotFoundException(str(TEST_COMMENT_ID))

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}",
            json={"content": "Hello"},
        )

        assert resp.status_code == 404

    @patch(
        "app.routes.v1.comments.comment_service.update_comment",
        new_callable=AsyncMock,
    )
    async def test_update_comment_project_not_found(self, mock_update, client):
        """404 — caller is not a member of the project."""
        mock_update.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}",
            json={"content": "Hello"},
        )

        assert resp.status_code == 404

    async def test_update_comment_no_auth(self, unauthed_client):
        """401 — no JWT provided."""
        resp = await unauthed_client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}",
            json={"content": "Hello"},
        )
        assert resp.status_code == 401

    async def test_update_comment_empty_content(self, client):
        """422 — content cannot be empty."""
        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}",
            json={"content": ""},
        )
        assert resp.status_code == 422

    async def test_update_comment_invalid_comment_uuid(self, client):
        """422 — comment_id path param is not a valid UUID."""
        resp = await client.patch(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/bad-uuid",
            json={"content": "Hello"},
        )
        assert resp.status_code == 422


# ===================================================================
# DELETE /api/v1/issues/{issue_id}/comments/{comment_id}
# ===================================================================


class TestDeleteComment:
    @patch(
        "app.routes.v1.comments.comment_service.delete_comment",
        new_callable=AsyncMock,
    )
    async def test_delete_comment_success(self, mock_delete, client):
        """204 — comment soft-deleted, no body returned."""
        mock_delete.return_value = None

        resp = await client.delete(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}"
        )

        assert resp.status_code == 204
        assert resp.content == b""
        mock_delete.assert_awaited_once()

    @patch(
        "app.routes.v1.comments.comment_service.delete_comment",
        new_callable=AsyncMock,
    )
    async def test_delete_comment_not_author(self, mock_delete, client):
        """403 — caller is not the comment author."""
        mock_delete.side_effect = CannotEditCommentException()

        resp = await client.delete(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}"
        )

        assert resp.status_code == 403

    @patch(
        "app.routes.v1.comments.comment_service.delete_comment",
        new_callable=AsyncMock,
    )
    async def test_delete_comment_not_found(self, mock_delete, client):
        """404 — comment does not exist."""
        mock_delete.side_effect = CommentNotFoundException(str(TEST_COMMENT_ID))

        resp = await client.delete(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}"
        )

        assert resp.status_code == 404

    @patch(
        "app.routes.v1.comments.comment_service.delete_comment",
        new_callable=AsyncMock,
    )
    async def test_delete_comment_project_not_found(self, mock_delete, client):
        """404 — caller is not a member of the project."""
        mock_delete.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.delete(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}"
        )

        assert resp.status_code == 404

    async def test_delete_comment_no_auth(self, unauthed_client):
        """401 — no JWT provided."""
        resp = await unauthed_client.delete(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/{TEST_COMMENT_ID}"
        )
        assert resp.status_code == 401

    async def test_delete_comment_invalid_uuid(self, client):
        """422 — comment_id path param is not a valid UUID."""
        resp = await client.delete(
            f"/api/v1/issues/{TEST_ISSUE_ID}/comments/not-a-uuid"
        )
        assert resp.status_code == 422


# ===================================================================
# Service unit tests
# ===================================================================


class TestCommentServiceUnit:
    @patch("app.services.comment_service._resolve_issue", new_callable=AsyncMock)
    @patch("app.services.comment_service.CommentRepository", autospec=True)
    @patch("app.services.comment_service._enrich", new_callable=AsyncMock)
    async def test_create_comment_calls_repo_and_enriches(
        self, mock_enrich, mock_repo_cls, mock_resolve
    ):
        """create_comment calls repo.create, commits, and enriches response."""
        from app.services import comment_service

        mock_session = AsyncMock()
        mock_redis = AsyncMock()
        mock_settings = AsyncMock()

        mock_repo = AsyncMock()
        mock_repo_cls.return_value = mock_repo
        stub = StubComment()
        mock_repo.create.return_value = stub
        mock_repo.get_by_id.return_value = stub

        enriched = StubComment(author_username="testuser")
        mock_enrich.return_value = enriched

        result = await comment_service.create_comment(
            mock_session,
            issue_id=TEST_ISSUE_ID,
            author_id=TEST_USER_ID,
            content="Hello",
            redis=mock_redis,
            settings=mock_settings,
        )

        mock_resolve.assert_awaited_once()
        mock_repo.create.assert_awaited_once_with(
            issue_id=TEST_ISSUE_ID,
            author_id=TEST_USER_ID,
            content="Hello",
        )
        mock_session.commit.assert_awaited_once()
        mock_enrich.assert_awaited_once()
        assert result == enriched

    @patch("app.services.comment_service._resolve_issue", new_callable=AsyncMock)
    @patch("app.services.comment_service.CommentRepository", autospec=True)
    async def test_list_comments_calls_repo_and_enriches(
        self, mock_repo_cls, mock_resolve
    ):
        """list_comments validates, fetches page, and returns enriched list."""
        from app.services import comment_service

        mock_session = AsyncMock()
        mock_redis = AsyncMock()
        mock_settings = AsyncMock()

        mock_repo = AsyncMock()
        mock_repo_cls.return_value = mock_repo
        stub = StubComment()
        mock_repo.get_by_issue.return_value = ([stub], 1)

        with patch(
            "app.services.comment_service.resolve_usernames",
            new_callable=AsyncMock,
            return_value={TEST_USER_ID: "testuser"},
        ):
            items, total = await comment_service.list_comments(
                mock_session,
                issue_id=TEST_ISSUE_ID,
                user_id=TEST_USER_ID,
                redis=mock_redis,
                settings=mock_settings,
                limit=20,
                offset=0,
            )

        assert total == 1
        assert len(items) == 1
        mock_resolve.assert_awaited_once()
        mock_repo.get_by_issue.assert_awaited_once_with(
            TEST_ISSUE_ID, limit=20, offset=0
        )

    @patch("app.services.comment_service._resolve_issue", new_callable=AsyncMock)
    @patch("app.services.comment_service.CommentRepository", autospec=True)
    @patch("app.services.comment_service._enrich", new_callable=AsyncMock)
    async def test_update_comment_author_check(
        self, mock_enrich, mock_repo_cls, mock_resolve
    ):
        """update_comment raises 403 when caller is not the author."""
        from app.services import comment_service

        mock_session = AsyncMock()
        mock_repo = AsyncMock()
        mock_repo_cls.return_value = mock_repo
        # Comment authored by OTHER_USER_ID, but caller is TEST_USER_ID
        mock_repo.get_by_id.return_value = StubComment(author_id=OTHER_USER_ID)

        with pytest.raises(CannotEditCommentException):
            await comment_service.update_comment(
                mock_session,
                comment_id=TEST_COMMENT_ID,
                user_id=TEST_USER_ID,
                content="Hacked",
                redis=AsyncMock(),
                settings=AsyncMock(),
            )

    @patch("app.services.comment_service.CommentRepository", autospec=True)
    async def test_update_comment_not_found(self, mock_repo_cls):
        """update_comment raises 404 when comment does not exist."""
        from app.services import comment_service

        mock_repo = AsyncMock()
        mock_repo_cls.return_value = mock_repo
        mock_repo.get_by_id.return_value = None

        with pytest.raises(CommentNotFoundException):
            await comment_service.update_comment(
                AsyncMock(),
                comment_id=TEST_COMMENT_ID,
                user_id=TEST_USER_ID,
                content="x",
                redis=AsyncMock(),
                settings=AsyncMock(),
            )

    @patch("app.services.comment_service._resolve_issue", new_callable=AsyncMock)
    @patch("app.services.comment_service.CommentRepository", autospec=True)
    async def test_delete_comment_author_check(self, mock_repo_cls, mock_resolve):
        """delete_comment raises 403 when caller is not the author."""
        from app.services import comment_service

        mock_repo = AsyncMock()
        mock_repo_cls.return_value = mock_repo
        mock_repo.get_by_id.return_value = StubComment(author_id=OTHER_USER_ID)

        with pytest.raises(CannotEditCommentException):
            await comment_service.delete_comment(
                AsyncMock(),
                comment_id=TEST_COMMENT_ID,
                user_id=TEST_USER_ID,
            )

    @patch("app.services.comment_service.CommentRepository", autospec=True)
    async def test_delete_comment_not_found(self, mock_repo_cls):
        """delete_comment raises 404 when comment does not exist."""
        from app.services import comment_service

        mock_repo = AsyncMock()
        mock_repo_cls.return_value = mock_repo
        mock_repo.get_by_id.return_value = None

        with pytest.raises(CommentNotFoundException):
            await comment_service.delete_comment(
                AsyncMock(),
                comment_id=TEST_COMMENT_ID,
                user_id=TEST_USER_ID,
            )


# ===================================================================
# Repository unit tests
# ===================================================================


class TestCommentRepository:
    async def test_create_adds_and_flushes(self):
        """create() adds Comment to session and flushes."""
        from app.repositories.comment_repo import CommentRepository

        mock_session = AsyncMock()
        repo = CommentRepository(mock_session)

        stub = StubComment()
        mock_session.refresh = AsyncMock()

        # Patch Comment constructor so we get back something with an id
        with patch(
            "app.repositories.comment_repo.Comment",
            return_value=stub,
        ):
            result = await repo.create(
                issue_id=TEST_ISSUE_ID,
                author_id=TEST_USER_ID,
                content="Hello",
            )

        mock_session.add.assert_called_once_with(stub)
        mock_session.flush.assert_awaited_once()
        mock_session.refresh.assert_awaited_once_with(stub)
        assert result == stub

    async def test_get_by_id_returns_none_when_missing(self):
        """get_by_id returns None when no row matches."""
        from app.repositories.comment_repo import CommentRepository

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = CommentRepository(mock_session)
        result = await repo.get_by_id(TEST_COMMENT_ID)

        assert result is None

    async def test_get_by_issue_returns_tuple(self):
        """get_by_issue returns (list, count) tuple."""
        from app.repositories.comment_repo import CommentRepository

        mock_session = AsyncMock()

        count_result = MagicMock()
        count_result.scalar_one.return_value = 1

        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [StubComment()]
        rows_result = MagicMock()
        rows_result.scalars.return_value = mock_scalars

        mock_session.execute = AsyncMock(side_effect=[count_result, rows_result])

        repo = CommentRepository(mock_session)
        comments, total = await repo.get_by_issue(TEST_ISSUE_ID, limit=20, offset=0)

        assert total == 1
        assert len(comments) == 1

    async def test_soft_delete_sets_is_deleted(self):
        """soft_delete sets is_deleted=True and flushes."""
        from app.repositories.comment_repo import CommentRepository

        mock_session = AsyncMock()
        repo = CommentRepository(mock_session)

        stub = StubComment()
        stub.is_deleted = False  # type: ignore[attr-defined]

        await repo.soft_delete(stub)  # type: ignore[arg-type]

        assert stub.is_deleted is True
        mock_session.flush.assert_awaited_once()

    async def test_update_sets_content(self):
        """update() changes content and flushes."""
        from app.repositories.comment_repo import CommentRepository

        mock_session = AsyncMock()
        mock_session.refresh = AsyncMock()
        repo = CommentRepository(mock_session)

        stub = StubComment()
        await repo.update(stub, "New content")  # type: ignore[arg-type]

        assert stub.content == "New content"
        mock_session.flush.assert_awaited_once()
        mock_session.refresh.assert_awaited_once()
