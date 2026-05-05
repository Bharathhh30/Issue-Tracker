import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import pytest

from app.exceptions import (
    CannotModifySelfException,
    DuplicateKeyPrefixException,
    MemberAlreadyExistsException,
    MemberNotFoundException,
    NotProjectManagerException,
    ProjectAlreadyDeletedException,
    ProjectNotFoundException,
    ProjectRoleNotSeededException,
    RoleNotFoundException,
)
from tests.conftest import (
    OTHER_USER_ID,
    TEST_PROJECT_ID,
    TEST_ROLE_ID,
    TEST_USER_ID,
    StubProject,
    StubProjectMember,
    StubProjectRole,
)

# ===================================================================
# GET /health
# ===================================================================


class TestHealthCheck:
    async def test_health_returns_ok(self, client):
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "healthy"}


# ===================================================================
# POST /api/v1/projects
# ===================================================================


class TestCreateProject:
    @patch(
        "app.routes.v1.projects.project_service.create_project", new_callable=AsyncMock
    )
    async def test_create_project_success(self, mock_create, client):
        mock_create.return_value = StubProject()

        resp = await client.post(
            "/api/v1/projects",
            json={"name": "My Project", "key_prefix": "MP"},
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert data["name"] == "My Project"
        assert data["key_prefix"] == "MP"
        assert data["owner_id"] == str(TEST_USER_ID)
        assert data["issue_seq"] == 0
        assert data["is_deleted"] is False
        mock_create.assert_awaited_once()

    @patch(
        "app.routes.v1.projects.project_service.create_project", new_callable=AsyncMock
    )
    async def test_create_project_with_description(self, mock_create, client):
        stub = StubProject(description="Detailed description")
        mock_create.return_value = stub

        resp = await client.post(
            "/api/v1/projects",
            json={
                "name": "Described Project",
                "description": "Detailed description",
                "key_prefix": "DP",
            },
        )

        assert resp.status_code == 201
        assert resp.json()["data"]["description"] == "Detailed description"

    @patch(
        "app.routes.v1.projects.project_service.create_project", new_callable=AsyncMock
    )
    async def test_create_project_duplicate_key_prefix(self, mock_create, client):
        mock_create.side_effect = DuplicateKeyPrefixException("MP")

        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Another", "key_prefix": "MP"},
        )

        assert resp.status_code == 409
        error = resp.json()["error"]
        assert "already in use" in error["message"]
        assert error["detail"] == "key_prefix=MP"

    async def test_create_project_invalid_key_prefix_lowercase(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Bad Prefix", "key_prefix": "mp"},
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_project_invalid_key_prefix_too_short(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Bad Prefix", "key_prefix": "A"},
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_project_invalid_key_prefix_too_long(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Bad Prefix", "key_prefix": "ABCDEFGHIJK"},
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_project_invalid_key_prefix_with_digits(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Bad Prefix", "key_prefix": "AB12"},
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_project_empty_name(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "", "key_prefix": "XY"},
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_project_missing_name(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"key_prefix": "XY"},
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_project_missing_key_prefix(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "No Prefix"},
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_project_name_too_long(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "A" * 256, "key_prefix": "XY"},
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_project_description_too_long(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={
                "name": "Valid",
                "key_prefix": "XY",
                "description": "D" * 5001,
            },
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["message"] == "Invalid request data."

    async def test_create_project_no_auth(self, unauthed_client):
        resp = await unauthed_client.post(
            "/api/v1/projects",
            json={"name": "My Project", "key_prefix": "MP"},
        )
        assert resp.status_code in (401, 403)


# ===================================================================
# GET /api/v1/projects
# ===================================================================


class TestListProjects:
    @patch(
        "app.routes.v1.projects.project_service.list_user_projects",
        new_callable=AsyncMock,
    )
    async def test_list_projects_returns_results(self, mock_list, client):
        mock_list.return_value = [
            StubProject(),
            StubProject(
                id=uuid.uuid4(),
                name="Second",
                key_prefix="SC",
            ),
        ]

        resp = await client.get("/api/v1/projects")

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert len(data) == 2
        assert data[0]["name"] == "My Project"
        assert data[1]["name"] == "Second"

    @patch(
        "app.routes.v1.projects.project_service.list_user_projects",
        new_callable=AsyncMock,
    )
    async def test_list_projects_empty(self, mock_list, client):
        mock_list.return_value = []

        resp = await client.get("/api/v1/projects")

        assert resp.status_code == 200
        body = resp.json()
        assert body["data"] == []
        assert body["message"] == "Success"

    async def test_list_projects_no_auth(self, unauthed_client):
        resp = await unauthed_client.get("/api/v1/projects")
        assert resp.status_code in (401, 403)


# ===================================================================
# POST /api/v1/projects/{project_id}/members
# ===================================================================


STUB_ROLE_ID = uuid.UUID("dddddddd-dddd-dddd-dddd-dddddddddddd")


class TestAddMember:
    @patch("app.routes.v1.projects.project_service.add_member", new_callable=AsyncMock)
    async def test_add_member_success(self, mock_add, client):
        mock_add.return_value = StubProjectMember()

        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID), "role_id": str(STUB_ROLE_ID)},
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert data["user_id"] == str(OTHER_USER_ID)
        assert data["role"]["code"] == "PROJECT_MANAGER"
        mock_add.assert_awaited_once()

    @patch("app.routes.v1.projects.project_service.add_member", new_callable=AsyncMock)
    async def test_add_member_project_not_found(self, mock_add, client):
        fake_id = uuid.uuid4()
        mock_add.side_effect = ProjectNotFoundException(str(fake_id))

        resp = await client.post(
            f"/api/v1/projects/{fake_id}/members",
            json={"user_id": str(OTHER_USER_ID), "role_id": str(STUB_ROLE_ID)},
        )

        assert resp.status_code == 404
        error = resp.json()["error"]
        assert "not found" in error["message"]
        assert str(fake_id) in error["detail"]

    @patch("app.routes.v1.projects.project_service.add_member", new_callable=AsyncMock)
    async def test_add_member_duplicate(self, mock_add, client):
        mock_add.side_effect = MemberAlreadyExistsException(str(OTHER_USER_ID))

        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID), "role_id": str(STUB_ROLE_ID)},
        )

        assert resp.status_code == 409
        error = resp.json()["error"]
        assert "already a member" in error["message"]

    @patch("app.routes.v1.projects.project_service.add_member", new_callable=AsyncMock)
    async def test_add_member_role_not_found(self, mock_add, client):
        mock_add.side_effect = RoleNotFoundException(str(STUB_ROLE_ID))

        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID), "role_id": str(STUB_ROLE_ID)},
        )

        assert resp.status_code == 400
        error = resp.json()["error"]
        assert "does not exist" in error["message"]

    async def test_add_member_invalid_user_id(self, client):
        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": "not-a-uuid", "role_id": str(STUB_ROLE_ID)},
        )
        assert resp.status_code == 422

    async def test_add_member_missing_role_id(self, client):
        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID)},
        )
        assert resp.status_code == 422

    async def test_add_member_invalid_role_id(self, client):
        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID), "role_id": "not-a-uuid"},
        )
        assert resp.status_code == 422

    async def test_add_member_invalid_project_id(self, client):
        resp = await client.post(
            "/api/v1/projects/not-a-uuid/members",
            json={"user_id": str(OTHER_USER_ID), "role_id": str(STUB_ROLE_ID)},
        )
        assert resp.status_code == 422

    async def test_add_member_no_auth(self, unauthed_client):
        resp = await unauthed_client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID), "role_id": str(STUB_ROLE_ID)},
        )
        assert resp.status_code in (401, 403)


# ===================================================================
# GET /api/v1/projects/{project_id}
# ===================================================================


class TestGetProject:
    @patch("app.routes.v1.projects.project_service.get_project", new_callable=AsyncMock)
    async def test_get_project_success(self, mock_get, client):
        mock_get.return_value = StubProject()

        resp = await client.get(f"/api/v1/projects/{TEST_PROJECT_ID}")

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert data["id"] == str(TEST_PROJECT_ID)
        assert data["name"] == "My Project"
        assert data["key_prefix"] == "MP"
        mock_get.assert_awaited_once()

    @patch("app.routes.v1.projects.project_service.get_project", new_callable=AsyncMock)
    async def test_get_project_not_found(self, mock_get, client):
        fake_id = uuid.uuid4()
        mock_get.side_effect = ProjectNotFoundException(str(fake_id))

        resp = await client.get(f"/api/v1/projects/{fake_id}")

        assert resp.status_code == 404
        error = resp.json()["error"]
        assert "not found" in error["message"]

    async def test_get_project_invalid_id(self, client):
        resp = await client.get("/api/v1/projects/not-a-uuid")
        assert resp.status_code == 422

    async def test_get_project_no_auth(self, unauthed_client):
        resp = await unauthed_client.get(f"/api/v1/projects/{TEST_PROJECT_ID}")
        assert resp.status_code in (401, 403)


# ===================================================================
# DELETE /api/v1/projects/{project_id}
# ===================================================================


class TestDeleteProject:
    @patch(
        "app.routes.v1.projects.project_service.delete_project", new_callable=AsyncMock
    )
    async def test_delete_project_success(self, mock_delete, client):
        mock_delete.return_value = None

        resp = await client.delete(f"/api/v1/projects/{TEST_PROJECT_ID}")

        assert resp.status_code == 204
        assert resp.content == b""
        mock_delete.assert_awaited_once()

    @patch(
        "app.routes.v1.projects.project_service.delete_project", new_callable=AsyncMock
    )
    async def test_delete_project_not_found(self, mock_delete, client):
        fake_id = uuid.uuid4()
        mock_delete.side_effect = ProjectNotFoundException(str(fake_id))

        resp = await client.delete(f"/api/v1/projects/{fake_id}")

        assert resp.status_code == 404
        error = resp.json()["error"]
        assert "not found" in error["message"]

    @patch(
        "app.routes.v1.projects.project_service.delete_project", new_callable=AsyncMock
    )
    async def test_delete_project_already_deleted(self, mock_delete, client):
        mock_delete.side_effect = ProjectAlreadyDeletedException(str(TEST_PROJECT_ID))

        resp = await client.delete(f"/api/v1/projects/{TEST_PROJECT_ID}")

        assert resp.status_code == 409
        error = resp.json()["error"]
        assert "already deleted" in error["message"]

    @patch(
        "app.routes.v1.projects.project_service.delete_project", new_callable=AsyncMock
    )
    async def test_delete_project_not_manager(self, mock_delete, client):
        mock_delete.side_effect = NotProjectManagerException()

        resp = await client.delete(f"/api/v1/projects/{TEST_PROJECT_ID}")

        assert resp.status_code == 403
        error = resp.json()["error"]
        assert "project managers" in error["message"]

    async def test_delete_project_invalid_id(self, client):
        resp = await client.delete("/api/v1/projects/not-a-uuid")
        assert resp.status_code == 422

    async def test_delete_project_no_auth(self, unauthed_client):
        resp = await unauthed_client.delete(f"/api/v1/projects/{TEST_PROJECT_ID}")
        assert resp.status_code in (401, 403)


# ===================================================================
# Auth dependency tests (JWT validation via unauthed_client)
# ===================================================================


class TestAuthDependency:
    async def test_valid_token_authenticates(self, unauthed_client, make_token):
        """A properly signed JWT should pass auth and reach the route."""
        token = make_token()

        with patch(
            "app.routes.v1.projects.project_service.list_user_projects",
            new_callable=AsyncMock,
            return_value=[],
        ):
            resp = await unauthed_client.get(
                "/api/v1/projects",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 200

    async def test_expired_token_rejected(self, unauthed_client):
        """An expired JWT must be rejected with 401."""
        from datetime import datetime

        from jose import jwt as jose_jwt

        from tests.conftest import TEST_PRIVATE_PEM

        payload = {
            "sub": str(TEST_USER_ID),
            "iat": datetime(2020, 1, 1, tzinfo=UTC),
            "exp": datetime(2020, 1, 2, tzinfo=UTC),
        }
        expired_token = jose_jwt.encode(payload, TEST_PRIVATE_PEM, algorithm="RS256")

        resp = await unauthed_client.get(
            "/api/v1/projects",
            headers={"Authorization": f"Bearer {expired_token}"},
        )
        assert resp.status_code == 401

    async def test_invalid_signature_rejected(self, unauthed_client):
        """A JWT signed with a different key must be rejected."""
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from jose import jwt as jose_jwt

        other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        other_pem = other_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ).decode()

        payload = {
            "sub": str(TEST_USER_ID),
            "exp": datetime(2099, 1, 1, tzinfo=UTC),
        }
        bad_token = jose_jwt.encode(payload, other_pem, algorithm="RS256")

        resp = await unauthed_client.get(
            "/api/v1/projects",
            headers={"Authorization": f"Bearer {bad_token}"},
        )
        assert resp.status_code == 401

    async def test_missing_sub_in_token(self, unauthed_client):
        """A JWT missing the sub claim must be rejected."""
        from jose import jwt as jose_jwt

        from tests.conftest import TEST_PRIVATE_PEM

        payload = {
            "exp": datetime(2099, 1, 1, tzinfo=UTC),
        }
        token = jose_jwt.encode(payload, TEST_PRIVATE_PEM, algorithm="RS256")

        resp = await unauthed_client.get(
            "/api/v1/projects",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401

    async def test_invalid_uuid_in_token(self, unauthed_client):
        """A JWT with a non-UUID sub must be rejected."""
        from jose import jwt as jose_jwt

        from tests.conftest import TEST_PRIVATE_PEM

        payload = {
            "sub": "not-a-valid-uuid",
            "exp": datetime(2099, 1, 1, tzinfo=UTC),
        }
        token = jose_jwt.encode(payload, TEST_PRIVATE_PEM, algorithm="RS256")

        resp = await unauthed_client.get(
            "/api/v1/projects",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401

    async def test_no_bearer_header(self, unauthed_client):
        """A request with no Authorization header must be rejected."""
        resp = await unauthed_client.get("/api/v1/projects")
        assert resp.status_code in (401, 403)

    async def test_malformed_bearer_header(self, unauthed_client):
        """A request with a garbage Authorization header must be rejected."""
        resp = await unauthed_client.get(
            "/api/v1/projects",
            headers={"Authorization": "Bearer not.a.jwt"},
        )
        assert resp.status_code == 401


# ===================================================================
# Service layer unit tests
# ===================================================================


class TestProjectServiceUnit:
    """Tests for app.services.project_service functions with mocked repos."""

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_create_project_happy_path(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import create_project

        stub_project = StubProject()
        stub_role = StubProjectRole()

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_key_prefix = AsyncMock(return_value=None)
        proj_repo.create = AsyncMock(return_value=stub_project)

        member_repo = MockMemberRepo.return_value
        member_repo.get_role_by_code = AsyncMock(return_value=stub_role)
        member_repo.create_member = AsyncMock(return_value=StubProjectMember())

        mock_session = AsyncMock()
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()

        result = await create_project(
            mock_session,
            name="My Project",
            description="A test project",
            key_prefix="MP",
            owner_id=TEST_USER_ID,
        )

        assert result.name == "My Project"
        proj_repo.get_by_key_prefix.assert_awaited_once_with("MP")
        proj_repo.create.assert_awaited_once()
        member_repo.get_role_by_code.assert_awaited_once_with("PROJECT_MANAGER")
        member_repo.create_member.assert_awaited_once()
        mock_session.commit.assert_awaited_once()

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_create_project_duplicate_prefix(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import create_project

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_key_prefix = AsyncMock(return_value=StubProject())

        mock_session = AsyncMock()

        with pytest.raises(DuplicateKeyPrefixException):
            await create_project(
                mock_session,
                name="Dup",
                description=None,
                key_prefix="MP",
                owner_id=TEST_USER_ID,
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_create_project_role_missing(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import create_project

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_key_prefix = AsyncMock(return_value=None)
        proj_repo.create = AsyncMock(return_value=StubProject())

        member_repo = MockMemberRepo.return_value
        member_repo.get_role_by_code = AsyncMock(return_value=None)

        mock_session = AsyncMock()

        with pytest.raises(ProjectRoleNotSeededException):
            await create_project(
                mock_session,
                name="Project",
                description=None,
                key_prefix="PR",
                owner_id=TEST_USER_ID,
            )

    @patch("app.services.project_service.ProjectRepository")
    async def test_list_user_projects(self, MockProjRepo):
        from app.services.project_service import list_user_projects

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_user = AsyncMock(return_value=[StubProject(), StubProject()])

        mock_session = AsyncMock()

        result = await list_user_projects(mock_session, TEST_USER_ID)

        assert len(result) == 2
        proj_repo.get_by_user.assert_awaited_once_with(TEST_USER_ID)

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_add_member_happy_path(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import add_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        pm_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="PROJECT_MANAGER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(
            side_effect=[
                pm_member,  # RBAC check for current_user
                None,  # check target user not already a member
            ]
        )
        member_repo.get_role_by_id = AsyncMock(return_value=StubProjectRole())
        member_repo.create_member = AsyncMock(return_value=StubProjectMember())

        mock_session = AsyncMock()
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()

        result = await add_member(
            mock_session,
            project_id=TEST_PROJECT_ID,
            user_id=OTHER_USER_ID,
            role_id=uuid.uuid4(),
            current_user_id=TEST_USER_ID,
        )

        assert result.user_id == OTHER_USER_ID
        mock_session.commit.assert_awaited_once()

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_add_member_project_not_found(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import add_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=None)

        mock_session = AsyncMock()

        with pytest.raises(ProjectNotFoundException):
            await add_member(
                mock_session,
                project_id=uuid.uuid4(),
                user_id=OTHER_USER_ID,
                role_id=uuid.uuid4(),
                current_user_id=TEST_USER_ID,
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_add_member_already_exists(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import add_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        pm_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="PROJECT_MANAGER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(
            side_effect=[
                pm_member,  # RBAC check passes
                StubProjectMember(),  # target user already a member
            ]
        )

        mock_session = AsyncMock()

        with pytest.raises(MemberAlreadyExistsException):
            await add_member(
                mock_session,
                project_id=TEST_PROJECT_ID,
                user_id=OTHER_USER_ID,
                role_id=uuid.uuid4(),
                current_user_id=TEST_USER_ID,
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_add_member_role_not_found(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import add_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        pm_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="PROJECT_MANAGER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(
            side_effect=[
                pm_member,  # RBAC check passes
                None,  # target user not already a member
            ]
        )
        member_repo.get_role_by_id = AsyncMock(return_value=None)

        mock_session = AsyncMock()

        with pytest.raises(RoleNotFoundException):
            await add_member(
                mock_session,
                project_id=TEST_PROJECT_ID,
                user_id=OTHER_USER_ID,
                role_id=uuid.uuid4(),
                current_user_id=TEST_USER_ID,
            )


# ===================================================================
# Schema validation tests
# ===================================================================


class TestSchemaValidation:
    """Tests for Pydantic schema models directly."""

    def test_project_create_valid(self):
        from app.schemas.project import ProjectCreate

        pc = ProjectCreate(name="Hello", key_prefix="HE")
        assert pc.name == "Hello"
        assert pc.key_prefix == "HE"
        assert pc.description is None

    def test_project_create_with_description(self):
        from app.schemas.project import ProjectCreate

        pc = ProjectCreate(name="Hello", key_prefix="HE", description="Desc")
        assert pc.description == "Desc"

    def test_project_create_invalid_prefix_lowercase(self):
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate(name="Hello", key_prefix="he")

    def test_project_create_invalid_prefix_short(self):
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate(name="Hello", key_prefix="A")

    def test_project_create_invalid_prefix_long(self):
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate(name="Hello", key_prefix="ABCDEFGHIJK")

    def test_project_create_empty_name(self):
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate(name="", key_prefix="AB")

    def test_project_create_name_too_long(self):
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate(name="A" * 256, key_prefix="AB")

    def test_project_create_description_too_long(self):
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate(name="OK", key_prefix="AB", description="D" * 5001)

    def test_add_member_request_valid(self):
        from app.schemas.project import AddMemberRequest

        role_id = uuid.uuid4()
        req = AddMemberRequest(
            user_id=uuid.uuid4(),
            role_id=role_id,
        )
        assert req.role_id == role_id

    def test_add_member_request_invalid_role_id(self):
        from pydantic import ValidationError

        from app.schemas.project import AddMemberRequest

        with pytest.raises(ValidationError):
            AddMemberRequest(user_id=uuid.uuid4(), role_id="not-a-uuid")

    def test_project_response_from_attributes(self):
        from app.schemas.project import ProjectResponse

        stub = StubProject()
        pr = ProjectResponse.model_validate(stub, from_attributes=True)
        assert pr.id == TEST_PROJECT_ID
        assert pr.name == "My Project"
        assert pr.issue_seq == 0

    def test_project_list_response_from_attributes(self):
        from app.schemas.project import ProjectListResponse

        stub = StubProject()
        plr = ProjectListResponse.model_validate(stub, from_attributes=True)
        assert plr.id == TEST_PROJECT_ID

    def test_project_member_response_from_attributes(self):
        from app.schemas.project import ProjectMemberResponse

        stub = StubProjectMember()
        pmr = ProjectMemberResponse.model_validate(stub, from_attributes=True)
        assert pmr.user_id == OTHER_USER_ID
        assert pmr.role.code == "PROJECT_MANAGER"


# ===================================================================
# GET /api/v1/projects/me
# ===================================================================


class TestGetMyProjects:
    @patch(
        "app.routes.v1.projects.project_service.get_projects_for_user",
        new_callable=AsyncMock,
    )
    async def test_returns_pm_and_member_projects(self, mock_svc, client):
        from app.services.project_service import UserProjectsResult

        mock_svc.return_value = UserProjectsResult(
            pm_projects=[StubProject(name="PM Project")],
            member_projects=[StubProject(name="Member Project", id=uuid.uuid4())],
        )

        resp = await client.get("/api/v1/projects/me")

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert data["user_id"] == str(TEST_USER_ID)
        assert len(data["pm_projects"]) == 1
        assert len(data["member_projects"]) == 1
        assert data["pm_projects"][0]["name"] == "PM Project"
        assert data["member_projects"][0]["name"] == "Member Project"
        mock_svc.assert_awaited_once()

    @patch(
        "app.routes.v1.projects.project_service.get_projects_for_user",
        new_callable=AsyncMock,
    )
    async def test_empty_result(self, mock_svc, client):
        from app.services.project_service import UserProjectsResult

        mock_svc.return_value = UserProjectsResult()

        resp = await client.get("/api/v1/projects/me")

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["pm_projects"] == []
        assert data["member_projects"] == []

    @patch(
        "app.routes.v1.projects.project_service.get_projects_for_user",
        new_callable=AsyncMock,
    )
    async def test_response_shape(self, mock_svc, client):
        """Response must include user_id, username, pm_projects, member_projects."""
        from app.services.project_service import UserProjectsResult

        mock_svc.return_value = UserProjectsResult(pm_projects=[StubProject()])

        resp = await client.get("/api/v1/projects/me")

        data = resp.json()["data"]
        assert "user_id" in data
        assert "username" in data
        assert "pm_projects" in data
        assert "member_projects" in data
        project = data["pm_projects"][0]
        assert "id" in project
        assert "name" in project
        assert "description" in project
        assert "created_at" in project
        assert "owner_id" in project

    async def test_no_auth_returns_401(self, unauthed_client):
        resp = await unauthed_client.get("/api/v1/projects/me")
        assert resp.status_code in (401, 403)


# ===================================================================
# GET /api/v1/projects/{project_id}/roles
# ===================================================================


class TestGetProjectRoles:
    @patch(
        "app.routes.v1.projects.project_service.get_roles_for_project",
        new_callable=AsyncMock,
    )
    async def test_returns_roles(self, mock_svc, client):
        from dataclasses import dataclass

        @dataclass
        class FullRole:
            id: object = TEST_ROLE_ID
            code: str = "PROJECT_MANAGER"
            label: str = "Project Manager"
            project_id: object = None
            can_write_issues: bool = True
            can_delete_issues: bool = True
            can_delete_project: bool = True

        mock_svc.return_value = [FullRole()]

        resp = await client.get(f"/api/v1/projects/{TEST_PROJECT_ID}/roles")

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert len(data) == 1
        assert data[0]["code"] == "PROJECT_MANAGER"
        assert data[0]["label"] == "Project Manager"
        assert data[0]["project_id"] is None
        mock_svc.assert_awaited_once()

    @patch(
        "app.routes.v1.projects.project_service.get_roles_for_project",
        new_callable=AsyncMock,
    )
    async def test_returns_multiple_roles(self, mock_svc, client):
        from dataclasses import dataclass

        @dataclass
        class R:
            id: object
            code: str
            label: str
            project_id: object
            can_write_issues: bool = False
            can_delete_issues: bool = False
            can_delete_project: bool = False

        mock_svc.return_value = [
            R(
                id=uuid.uuid4(),
                code="PROJECT_MANAGER",
                label="Project Manager",
                project_id=None,
            ),
            R(
                id=uuid.uuid4(),
                code="DEVELOPER",
                label="Developer",
                project_id=TEST_PROJECT_ID,
            ),
        ]

        resp = await client.get(f"/api/v1/projects/{TEST_PROJECT_ID}/roles")

        data = resp.json()["data"]
        assert len(data) == 2
        assert data[1]["code"] == "DEVELOPER"
        assert data[1]["project_id"] == str(TEST_PROJECT_ID)

    @patch(
        "app.routes.v1.projects.project_service.get_roles_for_project",
        new_callable=AsyncMock,
    )
    async def test_project_not_found_returns_404(self, mock_svc, client):
        mock_svc.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.get(f"/api/v1/projects/{TEST_PROJECT_ID}/roles")

        assert resp.status_code == 404
        assert "not found" in resp.json()["error"]["message"]

    async def test_invalid_project_id_returns_422(self, client):
        resp = await client.get("/api/v1/projects/not-a-uuid/roles")
        assert resp.status_code == 422

    async def test_no_auth_returns_401(self, unauthed_client):
        resp = await unauthed_client.get(f"/api/v1/projects/{TEST_PROJECT_ID}/roles")
        assert resp.status_code in (401, 403)


# ===================================================================
# Service unit tests — get_projects_for_user / get_roles_for_project
# ===================================================================


class TestProjectServiceUserProjectsUnit:
    @patch("app.services.project_service.MemberRepository")
    async def test_pm_and_member_projects_split_correctly(self, MockMemberRepo):
        from app.services.project_service import get_projects_for_user

        pm_membership = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="PROJECT_MANAGER"),
            project_id=TEST_PROJECT_ID,
        )
        pm_membership.project = StubProject(name="PM Project")

        member_membership = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="DEVELOPER"),
            project_id=uuid.uuid4(),
        )
        member_membership.project = StubProject(name="Dev Project", id=uuid.uuid4())

        MockMemberRepo.return_value.get_memberships_for_user = AsyncMock(
            return_value=[pm_membership, member_membership]
        )

        mock_session = AsyncMock()
        result = await get_projects_for_user(mock_session, TEST_USER_ID)

        assert len(result.pm_projects) == 1
        assert len(result.member_projects) == 1
        assert result.pm_projects[0].name == "PM Project"
        assert result.member_projects[0].name == "Dev Project"

    @patch("app.services.project_service.MemberRepository")
    async def test_no_memberships_returns_empty_result(self, MockMemberRepo):
        from app.services.project_service import get_projects_for_user

        MockMemberRepo.return_value.get_memberships_for_user = AsyncMock(
            return_value=[]
        )

        mock_session = AsyncMock()
        result = await get_projects_for_user(mock_session, TEST_USER_ID)

        assert result.pm_projects == []
        assert result.member_projects == []

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_get_roles_for_project_success(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import get_roles_for_project

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        member_repo = MockMemberRepo.return_value
        member_repo.is_member = AsyncMock(return_value=True)
        stub_roles = [
            StubProjectRole(),
            StubProjectRole(code="DEVELOPER", project_id=TEST_PROJECT_ID),
        ]
        member_repo.get_roles_for_project = AsyncMock(return_value=stub_roles)

        mock_session = AsyncMock()
        result = await get_roles_for_project(
            mock_session, TEST_PROJECT_ID, TEST_USER_ID
        )

        assert result == stub_roles
        member_repo.get_roles_for_project.assert_awaited_once_with(TEST_PROJECT_ID)

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_get_roles_for_project_not_found(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import get_roles_for_project

        MockProjRepo.return_value.get_by_id = AsyncMock(return_value=None)

        mock_session = AsyncMock()
        with pytest.raises(ProjectNotFoundException):
            await get_roles_for_project(mock_session, TEST_PROJECT_ID, TEST_USER_ID)

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_get_roles_for_project_not_member(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import get_roles_for_project

        MockProjRepo.return_value.get_by_id = AsyncMock(return_value=StubProject())
        MockMemberRepo.return_value.is_member = AsyncMock(return_value=False)

        mock_session = AsyncMock()
        with pytest.raises(ProjectNotFoundException):
            await get_roles_for_project(mock_session, TEST_PROJECT_ID, TEST_USER_ID)

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_get_roles_for_deleted_project_raises_404(
        self, MockProjRepo, MockMemberRepo
    ):
        from app.services.project_service import get_roles_for_project

        MockProjRepo.return_value.get_by_id = AsyncMock(
            return_value=StubProject(is_deleted=True)
        )

        mock_session = AsyncMock()
        with pytest.raises(ProjectNotFoundException):
            await get_roles_for_project(mock_session, TEST_PROJECT_ID, TEST_USER_ID)


# ===================================================================
# PATCH /api/v1/projects/{project_id}
# ===================================================================


class TestUpdateProject:
    @patch(
        "app.routes.v1.projects.project_service.update_project", new_callable=AsyncMock
    )
    async def test_update_project_name_only(self, mock_update, client):
        mock_update.return_value = StubProject(name="Updated Name")

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}",
            json={"name": "Updated Name"},
        )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["name"] == "Updated Name"
        mock_update.assert_awaited_once()

    @patch(
        "app.routes.v1.projects.project_service.update_project", new_callable=AsyncMock
    )
    async def test_update_project_description_only(self, mock_update, client):
        mock_update.return_value = StubProject(description="New desc")

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}",
            json={"description": "New desc"},
        )

        assert resp.status_code == 200
        assert resp.json()["data"]["description"] == "New desc"

    @patch(
        "app.routes.v1.projects.project_service.update_project", new_callable=AsyncMock
    )
    async def test_update_project_both_fields(self, mock_update, client):
        mock_update.return_value = StubProject(name="New", description="Desc")

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}",
            json={"name": "New", "description": "Desc"},
        )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["name"] == "New"
        assert data["description"] == "Desc"

    @patch(
        "app.routes.v1.projects.project_service.update_project", new_callable=AsyncMock
    )
    async def test_update_project_set_description_to_null(self, mock_update, client):
        mock_update.return_value = StubProject(description=None)

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}",
            json={"description": None},
        )

        assert resp.status_code == 200
        assert resp.json()["data"]["description"] is None

    @patch(
        "app.routes.v1.projects.project_service.update_project", new_callable=AsyncMock
    )
    async def test_update_project_not_found(self, mock_update, client):
        mock_update.side_effect = ProjectNotFoundException(str(uuid.uuid4()))

        resp = await client.patch(
            f"/api/v1/projects/{uuid.uuid4()}",
            json={"name": "X"},
        )

        assert resp.status_code == 404
        assert "not found" in resp.json()["error"]["message"]

    @patch(
        "app.routes.v1.projects.project_service.update_project", new_callable=AsyncMock
    )
    async def test_update_project_forbidden_not_pm(self, mock_update, client):
        mock_update.side_effect = NotProjectManagerException()

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}",
            json={"name": "Hack"},
        )

        assert resp.status_code == 403
        assert "project managers" in resp.json()["error"]["message"]

    async def test_update_project_empty_name(self, client):
        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}",
            json={"name": ""},
        )
        assert resp.status_code == 422

    async def test_update_project_name_too_long(self, client):
        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}",
            json={"name": "A" * 256},
        )
        assert resp.status_code == 422

    async def test_update_project_description_too_long(self, client):
        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}",
            json={"description": "D" * 5001},
        )
        assert resp.status_code == 422

    async def test_update_project_invalid_project_id(self, client):
        resp = await client.patch(
            "/api/v1/projects/not-a-uuid",
            json={"name": "X"},
        )
        assert resp.status_code == 422

    async def test_update_project_no_auth(self, unauthed_client):
        resp = await unauthed_client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}",
            json={"name": "Hack"},
        )
        assert resp.status_code in (401, 403)

    @patch(
        "app.routes.v1.projects.project_service.update_project", new_callable=AsyncMock
    )
    async def test_update_project_empty_body(self, mock_update, client):
        """Empty body means no fields to update — still valid, returns unchanged."""
        mock_update.return_value = StubProject()

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}",
            json={},
        )

        assert resp.status_code == 200


# ===================================================================
# Service layer: update_project unit tests
# ===================================================================


class TestUpdateProjectServiceUnit:
    """Tests for app.services.project_service.update_project with mocked repos."""

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_update_project_happy_path(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import update_project

        stub_project = StubProject()
        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=stub_project)
        proj_repo.update = AsyncMock(return_value=StubProject(name="New Name"))

        pm_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="PROJECT_MANAGER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=pm_member)

        mock_session = AsyncMock()
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()

        result = await update_project(
            mock_session,
            project_id=TEST_PROJECT_ID,
            user_id=TEST_USER_ID,
            name="New Name",
        )

        assert result.name == "New Name"
        proj_repo.get_by_id.assert_awaited_once_with(TEST_PROJECT_ID)
        proj_repo.update.assert_awaited_once()
        mock_session.commit.assert_awaited_once()

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_update_project_not_found(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import update_project

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=None)

        mock_session = AsyncMock()

        with pytest.raises(ProjectNotFoundException):
            await update_project(
                mock_session,
                project_id=uuid.uuid4(),
                user_id=TEST_USER_ID,
                name="X",
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_update_project_forbidden_viewer(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import update_project

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        viewer_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="VIEWER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=viewer_member)

        mock_session = AsyncMock()

        with pytest.raises(NotProjectManagerException):
            await update_project(
                mock_session,
                project_id=TEST_PROJECT_ID,
                user_id=TEST_USER_ID,
                name="Hack",
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_update_project_forbidden_not_member(
        self, MockProjRepo, MockMemberRepo
    ):
        from app.services.project_service import update_project

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=None)

        mock_session = AsyncMock()

        with pytest.raises(NotProjectManagerException):
            await update_project(
                mock_session,
                project_id=TEST_PROJECT_ID,
                user_id=OTHER_USER_ID,
                name="Hack",
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_update_project_developer_forbidden(
        self, MockProjRepo, MockMemberRepo
    ):
        from app.services.project_service import update_project

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        dev_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="DEVELOPER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=dev_member)

        mock_session = AsyncMock()

        with pytest.raises(NotProjectManagerException):
            await update_project(
                mock_session,
                project_id=TEST_PROJECT_ID,
                user_id=TEST_USER_ID,
                name="Hack",
            )


# ===================================================================
# Service layer: add_member RBAC unit tests
# ===================================================================


class TestAddMemberRBACUnit:
    """Tests that add_member enforces PROJECT_MANAGER check."""

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_add_member_forbidden_viewer(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import add_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        viewer_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="VIEWER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=viewer_member)

        mock_session = AsyncMock()

        with pytest.raises(NotProjectManagerException):
            await add_member(
                mock_session,
                project_id=TEST_PROJECT_ID,
                user_id=OTHER_USER_ID,
                role_id=uuid.uuid4(),
                current_user_id=TEST_USER_ID,
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_add_member_forbidden_not_member(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import add_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=None)

        mock_session = AsyncMock()

        with pytest.raises(NotProjectManagerException):
            await add_member(
                mock_session,
                project_id=TEST_PROJECT_ID,
                user_id=OTHER_USER_ID,
                role_id=uuid.uuid4(),
                current_user_id=TEST_USER_ID,
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_add_member_forbidden_developer(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import add_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        dev_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="DEVELOPER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=dev_member)

        mock_session = AsyncMock()

        with pytest.raises(NotProjectManagerException):
            await add_member(
                mock_session,
                project_id=TEST_PROJECT_ID,
                user_id=OTHER_USER_ID,
                role_id=uuid.uuid4(),
                current_user_id=TEST_USER_ID,
            )


# ===================================================================
# Schema validation: ProjectUpdate
# ===================================================================


class TestProjectUpdateSchema:
    def test_project_update_name_only(self):
        from app.schemas.project import ProjectUpdate

        pu = ProjectUpdate(name="New Name")
        assert pu.name == "New Name"
        assert pu.description is None

    def test_project_update_description_only(self):
        from app.schemas.project import ProjectUpdate

        pu = ProjectUpdate(description="New desc")
        assert pu.description == "New desc"
        assert pu.name is None

    def test_project_update_empty_name_rejected(self):
        from pydantic import ValidationError

        from app.schemas.project import ProjectUpdate

        with pytest.raises(ValidationError):
            ProjectUpdate(name="")

    def test_project_update_name_too_long_rejected(self):
        from pydantic import ValidationError

        from app.schemas.project import ProjectUpdate

        with pytest.raises(ValidationError):
            ProjectUpdate(name="A" * 256)

    def test_project_update_description_too_long_rejected(self):
        from pydantic import ValidationError

        from app.schemas.project import ProjectUpdate

        with pytest.raises(ValidationError):
            ProjectUpdate(description="D" * 5001)

    def test_project_update_empty_body(self):
        from app.schemas.project import ProjectUpdate

        pu = ProjectUpdate()
        assert pu.name is None
        assert pu.description is None


# ===================================================================
# PATCH /api/v1/projects/{project_id}/members/{user_id}
# ===================================================================


class TestUpdateMemberRole:
    @patch(
        "app.routes.v1.projects.project_service.update_member_role",
        new_callable=AsyncMock,
    )
    async def test_update_role_success(self, mock_svc, client):
        mock_svc.return_value = StubProjectMember()

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
            json={"role_id": str(TEST_ROLE_ID)},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["message"] == "Success"
        data = body["data"]
        assert data["user_id"] == str(OTHER_USER_ID)
        assert data["role"]["code"] == "PROJECT_MANAGER"
        mock_svc.assert_awaited_once()

    @patch(
        "app.routes.v1.projects.project_service.update_member_role",
        new_callable=AsyncMock,
    )
    async def test_update_role_not_manager_returns_403(self, mock_svc, client):
        mock_svc.side_effect = NotProjectManagerException()

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
            json={"role_id": str(TEST_ROLE_ID)},
        )

        assert resp.status_code == 403
        assert "project managers" in resp.json()["error"]["message"]

    @patch(
        "app.routes.v1.projects.project_service.update_member_role",
        new_callable=AsyncMock,
    )
    async def test_update_role_self_returns_400(self, mock_svc, client):
        mock_svc.side_effect = CannotModifySelfException()

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{TEST_USER_ID}",
            json={"role_id": str(TEST_ROLE_ID)},
        )

        assert resp.status_code == 400
        assert "modify your own" in resp.json()["error"]["message"]

    @patch(
        "app.routes.v1.projects.project_service.update_member_role",
        new_callable=AsyncMock,
    )
    async def test_update_role_member_not_found_returns_404(self, mock_svc, client):
        mock_svc.side_effect = MemberNotFoundException(str(OTHER_USER_ID))

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
            json={"role_id": str(TEST_ROLE_ID)},
        )

        assert resp.status_code == 404
        assert "Member not found" in resp.json()["error"]["message"]

    @patch(
        "app.routes.v1.projects.project_service.update_member_role",
        new_callable=AsyncMock,
    )
    async def test_update_role_role_not_found_returns_400(self, mock_svc, client):
        mock_svc.side_effect = RoleNotFoundException(str(TEST_ROLE_ID))

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
            json={"role_id": str(TEST_ROLE_ID)},
        )

        assert resp.status_code == 400
        assert "does not exist" in resp.json()["error"]["message"]

    @patch(
        "app.routes.v1.projects.project_service.update_member_role",
        new_callable=AsyncMock,
    )
    async def test_update_role_project_not_found_returns_404(self, mock_svc, client):
        mock_svc.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
            json={"role_id": str(TEST_ROLE_ID)},
        )

        assert resp.status_code == 404
        assert "not found" in resp.json()["error"]["message"]

    async def test_update_role_missing_role_id_returns_422(self, client):
        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
            json={},
        )
        assert resp.status_code == 422

    async def test_update_role_invalid_role_id_returns_422(self, client):
        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
            json={"role_id": "not-a-uuid"},
        )
        assert resp.status_code == 422

    async def test_update_role_invalid_project_id_returns_422(self, client):
        resp = await client.patch(
            f"/api/v1/projects/not-a-uuid/members/{OTHER_USER_ID}",
            json={"role_id": str(TEST_ROLE_ID)},
        )
        assert resp.status_code == 422

    async def test_update_role_invalid_user_id_returns_422(self, client):
        resp = await client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/not-a-uuid",
            json={"role_id": str(TEST_ROLE_ID)},
        )
        assert resp.status_code == 422

    async def test_update_role_no_auth_returns_401(self, unauthed_client):
        resp = await unauthed_client.patch(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
            json={"role_id": str(TEST_ROLE_ID)},
        )
        assert resp.status_code in (401, 403)


# ===================================================================
# DELETE /api/v1/projects/{project_id}/members/{user_id}
# ===================================================================


class TestRemoveMember:
    @patch(
        "app.routes.v1.projects.project_service.remove_member",
        new_callable=AsyncMock,
    )
    async def test_remove_member_success(self, mock_svc, client):
        mock_svc.return_value = None

        resp = await client.delete(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
        )

        assert resp.status_code == 204
        assert resp.content == b""
        mock_svc.assert_awaited_once()

    @patch(
        "app.routes.v1.projects.project_service.remove_member",
        new_callable=AsyncMock,
    )
    async def test_remove_member_not_manager_returns_403(self, mock_svc, client):
        mock_svc.side_effect = NotProjectManagerException()

        resp = await client.delete(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
        )

        assert resp.status_code == 403
        assert "project managers" in resp.json()["error"]["message"]

    @patch(
        "app.routes.v1.projects.project_service.remove_member",
        new_callable=AsyncMock,
    )
    async def test_remove_member_self_returns_400(self, mock_svc, client):
        mock_svc.side_effect = CannotModifySelfException()

        resp = await client.delete(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{TEST_USER_ID}",
        )

        assert resp.status_code == 400
        assert "modify your own" in resp.json()["error"]["message"]

    @patch(
        "app.routes.v1.projects.project_service.remove_member",
        new_callable=AsyncMock,
    )
    async def test_remove_member_not_found_returns_404(self, mock_svc, client):
        mock_svc.side_effect = MemberNotFoundException(str(OTHER_USER_ID))

        resp = await client.delete(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
        )

        assert resp.status_code == 404
        assert "Member not found" in resp.json()["error"]["message"]

    @patch(
        "app.routes.v1.projects.project_service.remove_member",
        new_callable=AsyncMock,
    )
    async def test_remove_member_project_not_found_returns_404(self, mock_svc, client):
        mock_svc.side_effect = ProjectNotFoundException(str(TEST_PROJECT_ID))

        resp = await client.delete(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
        )

        assert resp.status_code == 404
        assert "not found" in resp.json()["error"]["message"]

    async def test_remove_member_invalid_project_id_returns_422(self, client):
        resp = await client.delete(
            f"/api/v1/projects/not-a-uuid/members/{OTHER_USER_ID}",
        )
        assert resp.status_code == 422

    async def test_remove_member_invalid_user_id_returns_422(self, client):
        resp = await client.delete(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/not-a-uuid",
        )
        assert resp.status_code == 422

    async def test_remove_member_no_auth_returns_401(self, unauthed_client):
        resp = await unauthed_client.delete(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members/{OTHER_USER_ID}",
        )
        assert resp.status_code in (401, 403)


# ===================================================================
# Service unit tests — update_member_role / remove_member
# ===================================================================


class TestMemberManagementServiceUnit:
    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_update_member_role_happy_path(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import update_member_role

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        pm_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="PROJECT_MANAGER"),
        )
        target_member = StubProjectMember(user_id=OTHER_USER_ID)
        updated_member = StubProjectMember(user_id=OTHER_USER_ID)

        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(side_effect=[pm_member, target_member])
        member_repo.get_role_by_id = AsyncMock(return_value=StubProjectRole())
        member_repo.update_member_role = AsyncMock(return_value=updated_member)

        mock_session = AsyncMock()
        mock_session.commit = AsyncMock()

        result = await update_member_role(
            mock_session,
            project_id=TEST_PROJECT_ID,
            target_user_id=OTHER_USER_ID,
            new_role_id=TEST_ROLE_ID,
            current_user_id=TEST_USER_ID,
        )

        assert result.user_id == OTHER_USER_ID
        member_repo.update_member_role.assert_awaited_once_with(
            target_member, TEST_ROLE_ID
        )
        mock_session.commit.assert_awaited_once()

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_update_member_role_not_manager_raises_403(
        self, MockProjRepo, MockMemberRepo
    ):
        from app.services.project_service import update_member_role

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        viewer_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="VIEWER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=viewer_member)

        mock_session = AsyncMock()

        with pytest.raises(NotProjectManagerException):
            await update_member_role(
                mock_session,
                project_id=TEST_PROJECT_ID,
                target_user_id=OTHER_USER_ID,
                new_role_id=TEST_ROLE_ID,
                current_user_id=TEST_USER_ID,
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_update_member_role_self_raises_400(
        self, MockProjRepo, MockMemberRepo
    ):
        from app.services.project_service import update_member_role

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        pm_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="PROJECT_MANAGER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=pm_member)

        mock_session = AsyncMock()

        with pytest.raises(CannotModifySelfException):
            await update_member_role(
                mock_session,
                project_id=TEST_PROJECT_ID,
                target_user_id=TEST_USER_ID,  # same as current_user_id
                new_role_id=TEST_ROLE_ID,
                current_user_id=TEST_USER_ID,
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_update_member_role_target_not_member_raises_404(
        self, MockProjRepo, MockMemberRepo
    ):
        from app.services.project_service import update_member_role

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        pm_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="PROJECT_MANAGER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(
            side_effect=[pm_member, None]  # caller is PM, target not found
        )
        member_repo.get_role_by_id = AsyncMock(return_value=StubProjectRole())

        mock_session = AsyncMock()

        with pytest.raises(MemberNotFoundException):
            await update_member_role(
                mock_session,
                project_id=TEST_PROJECT_ID,
                target_user_id=OTHER_USER_ID,
                new_role_id=TEST_ROLE_ID,
                current_user_id=TEST_USER_ID,
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_remove_member_happy_path(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import remove_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        pm_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="PROJECT_MANAGER"),
        )
        target_member = StubProjectMember(user_id=OTHER_USER_ID)

        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(side_effect=[pm_member, target_member])
        member_repo.delete_member = AsyncMock(return_value=None)

        mock_session = AsyncMock()
        mock_session.commit = AsyncMock()

        await remove_member(
            mock_session,
            project_id=TEST_PROJECT_ID,
            target_user_id=OTHER_USER_ID,
            current_user_id=TEST_USER_ID,
        )

        member_repo.delete_member.assert_awaited_once_with(target_member)
        mock_session.commit.assert_awaited_once()

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_remove_member_self_raises_400(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import remove_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        pm_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="PROJECT_MANAGER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=pm_member)

        mock_session = AsyncMock()

        with pytest.raises(CannotModifySelfException):
            await remove_member(
                mock_session,
                project_id=TEST_PROJECT_ID,
                target_user_id=TEST_USER_ID,  # same as current_user_id
                current_user_id=TEST_USER_ID,
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_remove_member_target_not_member_raises_404(
        self, MockProjRepo, MockMemberRepo
    ):
        from app.services.project_service import remove_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        pm_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="PROJECT_MANAGER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(
            side_effect=[pm_member, None]  # caller is PM, target not found
        )

        mock_session = AsyncMock()

        with pytest.raises(MemberNotFoundException):
            await remove_member(
                mock_session,
                project_id=TEST_PROJECT_ID,
                target_user_id=OTHER_USER_ID,
                current_user_id=TEST_USER_ID,
            )

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_remove_member_not_manager_raises_403(
        self, MockProjRepo, MockMemberRepo
    ):
        from app.services.project_service import remove_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        dev_member = StubProjectMember(
            user_id=TEST_USER_ID,
            role=StubProjectRole(code="DEVELOPER"),
        )
        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=dev_member)

        mock_session = AsyncMock()

        with pytest.raises(NotProjectManagerException):
            await remove_member(
                mock_session,
                project_id=TEST_PROJECT_ID,
                target_user_id=OTHER_USER_ID,
                current_user_id=TEST_USER_ID,
            )
