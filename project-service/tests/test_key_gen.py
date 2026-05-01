import uuid
from unittest.mock import AsyncMock, patch

import pytest


TEST_PROJECT_ID = uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")


class TestGenerateIssueKey:
    """Unit tests for services/key_gen.py."""

    @patch("app.services.key_gen.ProjectRepository")
    async def test_generate_issue_key_returns_formatted_key(self, MockProjectRepo):
        from app.services.key_gen import generate_issue_key

        mock_session = AsyncMock()
        mock_repo = MockProjectRepo.return_value
        mock_repo.increment_issue_seq = AsyncMock(return_value=42)

        result = await generate_issue_key(mock_session, TEST_PROJECT_ID, "BE")

        assert result == "BE-42"
        mock_repo.increment_issue_seq.assert_awaited_once_with(TEST_PROJECT_ID)

    @patch("app.services.key_gen.ProjectRepository")
    async def test_generate_issue_key_first_issue(self, MockProjectRepo):
        from app.services.key_gen import generate_issue_key

        mock_session = AsyncMock()
        mock_repo = MockProjectRepo.return_value
        mock_repo.increment_issue_seq = AsyncMock(return_value=1)

        result = await generate_issue_key(mock_session, TEST_PROJECT_ID, "FE")

        assert result == "FE-1"

    @patch("app.services.key_gen.ProjectRepository")
    async def test_generate_issue_key_large_sequence(self, MockProjectRepo):
        from app.services.key_gen import generate_issue_key

        mock_session = AsyncMock()
        mock_repo = MockProjectRepo.return_value
        mock_repo.increment_issue_seq = AsyncMock(return_value=9999)

        result = await generate_issue_key(mock_session, TEST_PROJECT_ID, "PROJ")

        assert result == "PROJ-9999"

    @patch("app.services.key_gen.ProjectRepository")
    async def test_generate_issue_key_propagates_db_error(self, MockProjectRepo):
        from app.exceptions import DatabaseException
        from app.services.key_gen import generate_issue_key

        mock_session = AsyncMock()
        mock_repo = MockProjectRepo.return_value
        mock_repo.increment_issue_seq = AsyncMock(
            side_effect=DatabaseException(detail="connection lost")
        )

        with pytest.raises(DatabaseException):
            await generate_issue_key(mock_session, TEST_PROJECT_ID, "BE")
