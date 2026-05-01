"""Unit tests for repository layer — issue_repo, member_repo, project_repo.

Tests exercise both happy paths and exception branches by mocking
the AsyncSession and raising SQLAlchemy exceptions.
"""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError

from app.exceptions import (
    DatabaseConnectionException,
    DatabaseException,
    DatabaseIntegrityException,
)
from app.repositories.issue_repo import IssueRepository
from app.repositories.member_repo import MemberRepository
from app.repositories.project_repo import ProjectRepository

TEST_UUID = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
TEST_UUID_2 = uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
TEST_UUID_3 = uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccccccc")


# ---------------------------------------------------------------------------
# Helpers for mocking session
# ---------------------------------------------------------------------------


def _make_session() -> AsyncMock:
    session = AsyncMock()
    session.add = MagicMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    session.rollback = AsyncMock()
    return session


def _mock_result_scalar(value):
    """Create a mock result whose .scalar_one_or_none() returns value."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = value
    return mock_result


def _mock_result_scalar_one(value):
    """Create a mock result whose .scalar_one() returns value."""
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = value
    return mock_result


def _mock_result_scalars_all(values):
    """Create a mock result whose .scalars().all() returns list."""
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = values
    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars
    return mock_result


def _make_integrity_error():
    orig = Exception("unique constraint violated")
    return IntegrityError("INSERT", {}, orig)


def _make_operational_error():
    orig = Exception("connection refused")
    return OperationalError("SELECT", {}, orig)


def _make_sqlalchemy_error():
    return SQLAlchemyError("generic error")


# ===================================================================
# IssueRepository tests
# ===================================================================


class TestIssueRepoCreate:
    async def test_create_success_no_tags(self):
        session = _make_session()
        repo = IssueRepository(session)

        # flush and refresh work fine
        stub_issue = MagicMock()
        stub_issue.id = TEST_UUID

        # Patch Issue constructor
        with patch("app.repositories.issue_repo.Issue", return_value=stub_issue):
            session.refresh = AsyncMock()
            result = await repo.create(
                project_id=TEST_UUID_2,
                title="Test",
                description=None,
                status_id=TEST_UUID_3,
                priority_id=TEST_UUID_3,
                reporter_id=TEST_UUID,
                tags=None,
            )

        session.add.assert_called_once_with(stub_issue)
        assert session.flush.await_count == 1  # only one flush (no tags)

    async def test_create_success_with_tags(self):
        session = _make_session()
        repo = IssueRepository(session)

        stub_issue = MagicMock()
        stub_issue.id = TEST_UUID

        with patch("app.repositories.issue_repo.Issue", return_value=stub_issue):
            with patch("app.repositories.issue_repo.IssueTag") as MockTag:
                MockTag.return_value = MagicMock()
                await repo.create(
                    project_id=TEST_UUID_2,
                    title="Test",
                    description=None,
                    status_id=TEST_UUID_3,
                    priority_id=TEST_UUID_3,
                    reporter_id=TEST_UUID,
                    tags=["backend", "urgent"],
                )

        assert session.flush.await_count == 2  # issue flush + tags flush

    async def test_create_integrity_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_integrity_error())
        repo = IssueRepository(session)

        with patch("app.repositories.issue_repo.Issue", return_value=MagicMock()):
            with pytest.raises(DatabaseIntegrityException):
                await repo.create(
                    project_id=TEST_UUID_2,
                    title="Test",
                    description=None,
                    status_id=TEST_UUID_3,
                    priority_id=TEST_UUID_3,
                    reporter_id=TEST_UUID,
                )
        session.rollback.assert_awaited_once()

    async def test_create_operational_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_operational_error())
        repo = IssueRepository(session)

        with patch("app.repositories.issue_repo.Issue", return_value=MagicMock()):
            with pytest.raises(DatabaseConnectionException):
                await repo.create(
                    project_id=TEST_UUID_2,
                    title="Test",
                    description=None,
                    status_id=TEST_UUID_3,
                    priority_id=TEST_UUID_3,
                    reporter_id=TEST_UUID,
                )
        session.rollback.assert_awaited_once()

    async def test_create_generic_sqlalchemy_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = IssueRepository(session)

        with patch("app.repositories.issue_repo.Issue", return_value=MagicMock()):
            with pytest.raises(DatabaseException):
                await repo.create(
                    project_id=TEST_UUID_2,
                    title="Test",
                    description=None,
                    status_id=TEST_UUID_3,
                    priority_id=TEST_UUID_3,
                    reporter_id=TEST_UUID,
                )
        session.rollback.assert_awaited_once()


class TestIssueRepoGetById:
    async def test_get_by_id_found(self):
        session = _make_session()
        stub_issue = MagicMock()
        session.execute = AsyncMock(return_value=_mock_result_scalar(stub_issue))
        repo = IssueRepository(session)

        result = await repo.get_by_id(TEST_UUID)
        assert result == stub_issue

    async def test_get_by_id_not_found(self):
        session = _make_session()
        session.execute = AsyncMock(return_value=_mock_result_scalar(None))
        repo = IssueRepository(session)

        result = await repo.get_by_id(TEST_UUID)
        assert result is None

    async def test_get_by_id_operational_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_operational_error())
        repo = IssueRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.get_by_id(TEST_UUID)

    async def test_get_by_id_sqlalchemy_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = IssueRepository(session)

        with pytest.raises(DatabaseException):
            await repo.get_by_id(TEST_UUID)


class TestIssueRepoGetByProject:
    async def test_get_by_project_returns_list(self):
        session = _make_session()
        stubs = [MagicMock(), MagicMock()]
        session.execute = AsyncMock(return_value=_mock_result_scalars_all(stubs))
        repo = IssueRepository(session)

        result = await repo.get_by_project(TEST_UUID_2)
        assert len(result) == 2

    async def test_get_by_project_empty(self):
        session = _make_session()
        session.execute = AsyncMock(return_value=_mock_result_scalars_all([]))
        repo = IssueRepository(session)

        result = await repo.get_by_project(TEST_UUID_2)
        assert result == []

    async def test_get_by_project_operational_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_operational_error())
        repo = IssueRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.get_by_project(TEST_UUID_2)

    async def test_get_by_project_sqlalchemy_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = IssueRepository(session)

        with pytest.raises(DatabaseException):
            await repo.get_by_project(TEST_UUID_2)


class TestIssueRepoGetStatusByCode:
    async def test_status_found(self):
        session = _make_session()
        stub = MagicMock()
        session.execute = AsyncMock(return_value=_mock_result_scalar(stub))
        repo = IssueRepository(session)

        result = await repo.get_status_by_code("TODO")
        assert result == stub

    async def test_status_not_found(self):
        session = _make_session()
        session.execute = AsyncMock(return_value=_mock_result_scalar(None))
        repo = IssueRepository(session)

        result = await repo.get_status_by_code("INVALID")
        assert result is None

    async def test_status_operational_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_operational_error())
        repo = IssueRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.get_status_by_code("TODO")

    async def test_status_sqlalchemy_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = IssueRepository(session)

        with pytest.raises(DatabaseException):
            await repo.get_status_by_code("TODO")


class TestIssueRepoGetPriorityByCode:
    async def test_priority_found(self):
        session = _make_session()
        stub = MagicMock()
        session.execute = AsyncMock(return_value=_mock_result_scalar(stub))
        repo = IssueRepository(session)

        result = await repo.get_priority_by_code("HIGH")
        assert result == stub

    async def test_priority_not_found(self):
        session = _make_session()
        session.execute = AsyncMock(return_value=_mock_result_scalar(None))
        repo = IssueRepository(session)

        result = await repo.get_priority_by_code("INVALID")
        assert result is None

    async def test_priority_operational_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_operational_error())
        repo = IssueRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.get_priority_by_code("HIGH")

    async def test_priority_sqlalchemy_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = IssueRepository(session)

        with pytest.raises(DatabaseException):
            await repo.get_priority_by_code("HIGH")


# ===================================================================
# MemberRepository tests
# ===================================================================


class TestMemberRepoGetRoleByCode:
    async def test_get_role_global_found(self):
        session = _make_session()
        stub = MagicMock()
        session.execute = AsyncMock(return_value=_mock_result_scalar(stub))
        repo = MemberRepository(session)

        result = await repo.get_role_by_code("PROJECT_MANAGER")
        assert result == stub

    async def test_get_role_with_project_id(self):
        session = _make_session()
        stub = MagicMock()
        session.execute = AsyncMock(return_value=_mock_result_scalar(stub))
        repo = MemberRepository(session)

        result = await repo.get_role_by_code("DEVELOPER", project_id=TEST_UUID_2)
        assert result == stub

    async def test_get_role_not_found(self):
        session = _make_session()
        session.execute = AsyncMock(return_value=_mock_result_scalar(None))
        repo = MemberRepository(session)

        result = await repo.get_role_by_code("NONEXISTENT")
        assert result is None

    async def test_get_role_operational_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_operational_error())
        repo = MemberRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.get_role_by_code("PM")

    async def test_get_role_sqlalchemy_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = MemberRepository(session)

        with pytest.raises(DatabaseException):
            await repo.get_role_by_code("PM")


class TestMemberRepoCreateMember:
    async def test_create_member_success(self):
        session = _make_session()
        repo = MemberRepository(session)

        with patch(
            "app.repositories.member_repo.ProjectMember", return_value=MagicMock()
        ):
            result = await repo.create_member(
                project_id=TEST_UUID_2,
                user_id=TEST_UUID,
                role_id=TEST_UUID_3,
            )

        session.add.assert_called_once()
        session.flush.assert_awaited_once()
        session.refresh.assert_awaited_once()

    async def test_create_member_integrity_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_integrity_error())
        repo = MemberRepository(session)

        with patch(
            "app.repositories.member_repo.ProjectMember", return_value=MagicMock()
        ):
            with pytest.raises(DatabaseIntegrityException):
                await repo.create_member(
                    project_id=TEST_UUID_2,
                    user_id=TEST_UUID,
                    role_id=TEST_UUID_3,
                )
        session.rollback.assert_awaited_once()

    async def test_create_member_operational_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_operational_error())
        repo = MemberRepository(session)

        with patch(
            "app.repositories.member_repo.ProjectMember", return_value=MagicMock()
        ):
            with pytest.raises(DatabaseConnectionException):
                await repo.create_member(
                    project_id=TEST_UUID_2,
                    user_id=TEST_UUID,
                    role_id=TEST_UUID_3,
                )
        session.rollback.assert_awaited_once()

    async def test_create_member_sqlalchemy_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = MemberRepository(session)

        with patch(
            "app.repositories.member_repo.ProjectMember", return_value=MagicMock()
        ):
            with pytest.raises(DatabaseException):
                await repo.create_member(
                    project_id=TEST_UUID_2,
                    user_id=TEST_UUID,
                    role_id=TEST_UUID_3,
                )
        session.rollback.assert_awaited_once()


class TestMemberRepoGetMember:
    async def test_get_member_found(self):
        session = _make_session()
        stub = MagicMock()
        session.execute = AsyncMock(return_value=_mock_result_scalar(stub))
        repo = MemberRepository(session)

        result = await repo.get_member(TEST_UUID_2, TEST_UUID)
        assert result == stub

    async def test_get_member_not_found(self):
        session = _make_session()
        session.execute = AsyncMock(return_value=_mock_result_scalar(None))
        repo = MemberRepository(session)

        result = await repo.get_member(TEST_UUID_2, TEST_UUID)
        assert result is None

    async def test_get_member_operational_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_operational_error())
        repo = MemberRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.get_member(TEST_UUID_2, TEST_UUID)

    async def test_get_member_sqlalchemy_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = MemberRepository(session)

        with pytest.raises(DatabaseException):
            await repo.get_member(TEST_UUID_2, TEST_UUID)


class TestMemberRepoIsMember:
    async def test_is_member_true(self):
        session = _make_session()
        session.execute = AsyncMock(return_value=_mock_result_scalar_one(True))
        repo = MemberRepository(session)

        result = await repo.is_member(TEST_UUID_2, TEST_UUID)
        assert result is True

    async def test_is_member_false(self):
        session = _make_session()
        session.execute = AsyncMock(return_value=_mock_result_scalar_one(False))
        repo = MemberRepository(session)

        result = await repo.is_member(TEST_UUID_2, TEST_UUID)
        assert result is False

    async def test_is_member_operational_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_operational_error())
        repo = MemberRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.is_member(TEST_UUID_2, TEST_UUID)

    async def test_is_member_sqlalchemy_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = MemberRepository(session)

        with pytest.raises(DatabaseException):
            await repo.is_member(TEST_UUID_2, TEST_UUID)


# ===================================================================
# ProjectRepository tests
# ===================================================================


class TestProjectRepoCreate:
    async def test_create_success(self):
        session = _make_session()
        repo = ProjectRepository(session)

        with patch(
            "app.repositories.project_repo.Project", return_value=MagicMock()
        ) as MockProject:
            result = await repo.create(
                name="Test", description=None, key_prefix="TP", owner_id=TEST_UUID
            )

        session.add.assert_called_once()
        session.flush.assert_awaited_once()
        session.refresh.assert_awaited_once()

    async def test_create_integrity_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_integrity_error())
        repo = ProjectRepository(session)

        with patch(
            "app.repositories.project_repo.Project", return_value=MagicMock()
        ):
            with pytest.raises(DatabaseIntegrityException):
                await repo.create(
                    name="Test", description=None, key_prefix="TP", owner_id=TEST_UUID
                )
        session.rollback.assert_awaited_once()

    async def test_create_operational_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_operational_error())
        repo = ProjectRepository(session)

        with patch(
            "app.repositories.project_repo.Project", return_value=MagicMock()
        ):
            with pytest.raises(DatabaseConnectionException):
                await repo.create(
                    name="Test", description=None, key_prefix="TP", owner_id=TEST_UUID
                )
        session.rollback.assert_awaited_once()

    async def test_create_sqlalchemy_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = ProjectRepository(session)

        with patch(
            "app.repositories.project_repo.Project", return_value=MagicMock()
        ):
            with pytest.raises(DatabaseException):
                await repo.create(
                    name="Test", description=None, key_prefix="TP", owner_id=TEST_UUID
                )
        session.rollback.assert_awaited_once()


class TestProjectRepoGetById:
    async def test_get_by_id_found(self):
        session = _make_session()
        stub = MagicMock()
        session.execute = AsyncMock(return_value=_mock_result_scalar(stub))
        repo = ProjectRepository(session)

        result = await repo.get_by_id(TEST_UUID)
        assert result == stub

    async def test_get_by_id_not_found(self):
        session = _make_session()
        session.execute = AsyncMock(return_value=_mock_result_scalar(None))
        repo = ProjectRepository(session)

        result = await repo.get_by_id(TEST_UUID)
        assert result is None

    async def test_get_by_id_operational_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_operational_error())
        repo = ProjectRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.get_by_id(TEST_UUID)

    async def test_get_by_id_sqlalchemy_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = ProjectRepository(session)

        with pytest.raises(DatabaseException):
            await repo.get_by_id(TEST_UUID)


class TestProjectRepoGetByKeyPrefix:
    async def test_get_by_key_prefix_found(self):
        session = _make_session()
        stub = MagicMock()
        session.execute = AsyncMock(return_value=_mock_result_scalar(stub))
        repo = ProjectRepository(session)

        result = await repo.get_by_key_prefix("TP")
        assert result == stub

    async def test_get_by_key_prefix_not_found(self):
        session = _make_session()
        session.execute = AsyncMock(return_value=_mock_result_scalar(None))
        repo = ProjectRepository(session)

        result = await repo.get_by_key_prefix("XY")
        assert result is None

    async def test_get_by_key_prefix_operational_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_operational_error())
        repo = ProjectRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.get_by_key_prefix("TP")

    async def test_get_by_key_prefix_sqlalchemy_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = ProjectRepository(session)

        with pytest.raises(DatabaseException):
            await repo.get_by_key_prefix("TP")


class TestProjectRepoUpdate:
    async def test_update_name(self):
        session = _make_session()
        project = MagicMock()
        repo = ProjectRepository(session)

        result = await repo.update(project, name="New Name")
        assert project.name == "New Name"
        session.flush.assert_awaited_once()

    async def test_update_description(self):
        session = _make_session()
        project = MagicMock()
        repo = ProjectRepository(session)

        result = await repo.update(project, description="New desc")
        assert project.description == "New desc"

    async def test_update_description_to_none(self):
        session = _make_session()
        project = MagicMock()
        repo = ProjectRepository(session)

        result = await repo.update(project, description=None)
        assert project.description is None

    async def test_update_no_changes(self):
        session = _make_session()
        project = MagicMock()
        project.name = "Original"
        project.description = "Orig desc"
        repo = ProjectRepository(session)

        # name=None means don't change, description=_UNSET means don't change
        result = await repo.update(project, name=None)
        # name should not have been touched
        assert project.name == "Original"

    async def test_update_integrity_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_integrity_error())
        project = MagicMock()
        repo = ProjectRepository(session)

        with pytest.raises(DatabaseIntegrityException):
            await repo.update(project, name="Dup")
        session.rollback.assert_awaited_once()

    async def test_update_operational_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_operational_error())
        project = MagicMock()
        repo = ProjectRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.update(project, name="X")
        session.rollback.assert_awaited_once()

    async def test_update_sqlalchemy_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_sqlalchemy_error())
        project = MagicMock()
        repo = ProjectRepository(session)

        with pytest.raises(DatabaseException):
            await repo.update(project, name="X")
        session.rollback.assert_awaited_once()


class TestProjectRepoSoftDelete:
    async def test_soft_delete_success(self):
        session = _make_session()
        project = MagicMock()
        repo = ProjectRepository(session)

        result = await repo.soft_delete(project)
        assert project.is_deleted is True
        session.flush.assert_awaited_once()

    async def test_soft_delete_operational_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_operational_error())
        project = MagicMock()
        repo = ProjectRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.soft_delete(project)
        session.rollback.assert_awaited_once()

    async def test_soft_delete_sqlalchemy_error(self):
        session = _make_session()
        session.flush = AsyncMock(side_effect=_make_sqlalchemy_error())
        project = MagicMock()
        repo = ProjectRepository(session)

        with pytest.raises(DatabaseException):
            await repo.soft_delete(project)
        session.rollback.assert_awaited_once()


class TestProjectRepoGetByUser:
    async def test_get_by_user_returns_list(self):
        session = _make_session()
        stubs = [MagicMock(), MagicMock()]
        session.execute = AsyncMock(return_value=_mock_result_scalars_all(stubs))
        repo = ProjectRepository(session)

        result = await repo.get_by_user(TEST_UUID)
        assert len(result) == 2

    async def test_get_by_user_empty(self):
        session = _make_session()
        session.execute = AsyncMock(return_value=_mock_result_scalars_all([]))
        repo = ProjectRepository(session)

        result = await repo.get_by_user(TEST_UUID)
        assert result == []

    async def test_get_by_user_operational_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_operational_error())
        repo = ProjectRepository(session)

        with pytest.raises(DatabaseConnectionException):
            await repo.get_by_user(TEST_UUID)

    async def test_get_by_user_sqlalchemy_error(self):
        session = _make_session()
        session.execute = AsyncMock(side_effect=_make_sqlalchemy_error())
        repo = ProjectRepository(session)

        with pytest.raises(DatabaseException):
            await repo.get_by_user(TEST_UUID)
