import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException, status

from tests.conftest import (
    OTHER_USER_ID,
    TEST_PROJECT_ID,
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
        "app.routers.projects.project_service.create_project", new_callable=AsyncMock
    )
    async def test_create_project_success(self, mock_create, client):
        mock_create.return_value = StubProject()

        resp = await client.post(
            "/api/v1/projects",
            json={"name": "My Project", "key_prefix": "MP"},
        )

        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "My Project"
        assert data["key_prefix"] == "MP"
        assert data["owner_id"] == str(TEST_USER_ID)
        assert data["issue_seq"] == 0
        assert data["is_archived"] is False
        mock_create.assert_awaited_once()

    @patch(
        "app.routers.projects.project_service.create_project", new_callable=AsyncMock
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
        assert resp.json()["description"] == "Detailed description"

    @patch(
        "app.routers.projects.project_service.create_project", new_callable=AsyncMock
    )
    async def test_create_project_duplicate_key_prefix(self, mock_create, client):
        mock_create.side_effect = HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Key prefix 'MP' is already in use.",
        )

        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Another", "key_prefix": "MP"},
        )

        assert resp.status_code == 409
        assert "already in use" in resp.json()["detail"]

    async def test_create_project_invalid_key_prefix_lowercase(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Bad Prefix", "key_prefix": "mp"},
        )
        assert resp.status_code == 422

    async def test_create_project_invalid_key_prefix_too_short(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Bad Prefix", "key_prefix": "A"},
        )
        assert resp.status_code == 422

    async def test_create_project_invalid_key_prefix_too_long(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Bad Prefix", "key_prefix": "ABCDEFGHIJK"},
        )
        assert resp.status_code == 422

    async def test_create_project_invalid_key_prefix_with_digits(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Bad Prefix", "key_prefix": "AB12"},
        )
        assert resp.status_code == 422

    async def test_create_project_empty_name(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "", "key_prefix": "XY"},
        )
        assert resp.status_code == 422

    async def test_create_project_missing_name(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"key_prefix": "XY"},
        )
        assert resp.status_code == 422

    async def test_create_project_missing_key_prefix(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "No Prefix"},
        )
        assert resp.status_code == 422

    async def test_create_project_name_too_long(self, client):
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "A" * 256, "key_prefix": "XY"},
        )
        assert resp.status_code == 422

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
        "app.routers.projects.project_service.list_user_projects",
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
        data = resp.json()
        assert len(data) == 2
        assert data[0]["name"] == "My Project"
        assert data[1]["name"] == "Second"

    @patch(
        "app.routers.projects.project_service.list_user_projects",
        new_callable=AsyncMock,
    )
    async def test_list_projects_empty(self, mock_list, client):
        mock_list.return_value = []

        resp = await client.get("/api/v1/projects")

        assert resp.status_code == 200
        assert resp.json() == []

    async def test_list_projects_no_auth(self, unauthed_client):
        resp = await unauthed_client.get("/api/v1/projects")
        assert resp.status_code in (401, 403)


# ===================================================================
# POST /api/v1/projects/{project_id}/members
# ===================================================================


class TestAddMember:
    @patch("app.routers.projects.project_service.add_member", new_callable=AsyncMock)
    async def test_add_member_success(self, mock_add, client):
        mock_add.return_value = StubProjectMember()

        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID), "role_code": "DEVELOPER"},
        )

        assert resp.status_code == 201
        data = resp.json()
        assert data["user_id"] == str(OTHER_USER_ID)
        assert data["role"]["code"] == "PROJECT_MANAGER"
        mock_add.assert_awaited_once()

    @patch("app.routers.projects.project_service.add_member", new_callable=AsyncMock)
    async def test_add_member_project_not_found(self, mock_add, client):
        mock_add.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

        resp = await client.post(
            f"/api/v1/projects/{uuid.uuid4()}/members",
            json={"user_id": str(OTHER_USER_ID), "role_code": "DEVELOPER"},
        )

        assert resp.status_code == 404
        assert resp.json()["detail"] == "Project not found."

    @patch("app.routers.projects.project_service.add_member", new_callable=AsyncMock)
    async def test_add_member_duplicate(self, mock_add, client):
        mock_add.side_effect = HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this project.",
        )

        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID), "role_code": "DEVELOPER"},
        )

        assert resp.status_code == 409
        assert "already a member" in resp.json()["detail"]

    @patch("app.routers.projects.project_service.add_member", new_callable=AsyncMock)
    async def test_add_member_role_not_found(self, mock_add, client):
        mock_add.side_effect = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Role 'BADCODE' does not exist for this project. "
            "Create the role for this project first.",
        )

        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID), "role_code": "BADCODE"},
        )

        assert resp.status_code == 400
        assert "does not exist" in resp.json()["detail"]

    async def test_add_member_invalid_user_id(self, client):
        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": "not-a-uuid", "role_code": "DEVELOPER"},
        )
        assert resp.status_code == 422

    async def test_add_member_missing_role_code(self, client):
        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID)},
        )
        assert resp.status_code == 422

    async def test_add_member_empty_role_code(self, client):
        resp = await client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID), "role_code": ""},
        )
        assert resp.status_code == 422

    async def test_add_member_invalid_project_id(self, client):
        resp = await client.post(
            "/api/v1/projects/not-a-uuid/members",
            json={"user_id": str(OTHER_USER_ID), "role_code": "DEVELOPER"},
        )
        assert resp.status_code == 422

    async def test_add_member_no_auth(self, unauthed_client):
        resp = await unauthed_client.post(
            f"/api/v1/projects/{TEST_PROJECT_ID}/members",
            json={"user_id": str(OTHER_USER_ID), "role_code": "DEVELOPER"},
        )
        assert resp.status_code in (401, 403)


# ===================================================================
# Auth dependency tests (JWT validation via unauthed_client)
# ===================================================================


class TestAuthDependency:
    async def test_valid_token_authenticates(self, unauthed_client, make_token):
        """A properly signed JWT should pass auth and reach the route."""
        token = make_token()

        with patch(
            "app.routers.projects.project_service.list_user_projects",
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
        from datetime import datetime, timezone

        from jose import jwt as jose_jwt

        from tests.conftest import TEST_PRIVATE_PEM

        payload = {
            "user_id": str(TEST_USER_ID),
            "role": "USER",
            "iat": datetime(2020, 1, 1, tzinfo=timezone.utc),
            "exp": datetime(2020, 1, 2, tzinfo=timezone.utc),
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
            "user_id": str(TEST_USER_ID),
            "role": "USER",
            "exp": datetime(2099, 1, 1, tzinfo=timezone.utc),
        }
        bad_token = jose_jwt.encode(payload, other_pem, algorithm="RS256")

        resp = await unauthed_client.get(
            "/api/v1/projects",
            headers={"Authorization": f"Bearer {bad_token}"},
        )
        assert resp.status_code == 401

    async def test_missing_user_id_in_token(self, unauthed_client):
        """A JWT missing the user_id claim must be rejected."""
        from jose import jwt as jose_jwt

        from tests.conftest import TEST_PRIVATE_PEM

        payload = {
            "role": "USER",
            "exp": datetime(2099, 1, 1, tzinfo=timezone.utc),
        }
        token = jose_jwt.encode(payload, TEST_PRIVATE_PEM, algorithm="RS256")

        resp = await unauthed_client.get(
            "/api/v1/projects",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401

    async def test_missing_role_in_token(self, unauthed_client):
        """A JWT missing the role claim must be rejected."""
        from jose import jwt as jose_jwt

        from tests.conftest import TEST_PRIVATE_PEM

        payload = {
            "user_id": str(TEST_USER_ID),
            "exp": datetime(2099, 1, 1, tzinfo=timezone.utc),
        }
        token = jose_jwt.encode(payload, TEST_PRIVATE_PEM, algorithm="RS256")

        resp = await unauthed_client.get(
            "/api/v1/projects",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401

    async def test_invalid_uuid_in_token(self, unauthed_client):
        """A JWT with a non-UUID user_id must be rejected."""
        from jose import jwt as jose_jwt

        from tests.conftest import TEST_PRIVATE_PEM

        payload = {
            "user_id": "not-a-valid-uuid",
            "role": "USER",
            "exp": datetime(2099, 1, 1, tzinfo=timezone.utc),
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

        with pytest.raises(HTTPException) as exc_info:
            await create_project(
                mock_session,
                name="Dup",
                description=None,
                key_prefix="MP",
                owner_id=TEST_USER_ID,
            )

        assert exc_info.value.status_code == 409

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

        with pytest.raises(HTTPException) as exc_info:
            await create_project(
                mock_session,
                name="Project",
                description=None,
                key_prefix="PR",
                owner_id=TEST_USER_ID,
            )

        assert exc_info.value.status_code == 500
        assert "PROJECT_MANAGER" in exc_info.value.detail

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

        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=None)
        member_repo.get_role_by_code = AsyncMock(return_value=StubProjectRole())
        member_repo.create_member = AsyncMock(return_value=StubProjectMember())

        mock_session = AsyncMock()
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()

        result = await add_member(
            mock_session,
            project_id=TEST_PROJECT_ID,
            user_id=OTHER_USER_ID,
            role_code="DEVELOPER",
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

        with pytest.raises(HTTPException) as exc_info:
            await add_member(
                mock_session,
                project_id=uuid.uuid4(),
                user_id=OTHER_USER_ID,
                role_code="DEVELOPER",
            )

        assert exc_info.value.status_code == 404

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_add_member_already_exists(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import add_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=StubProjectMember())

        mock_session = AsyncMock()

        with pytest.raises(HTTPException) as exc_info:
            await add_member(
                mock_session,
                project_id=TEST_PROJECT_ID,
                user_id=OTHER_USER_ID,
                role_code="DEVELOPER",
            )

        assert exc_info.value.status_code == 409

    @patch("app.services.project_service.MemberRepository")
    @patch("app.services.project_service.ProjectRepository")
    async def test_add_member_role_not_found(self, MockProjRepo, MockMemberRepo):
        from app.services.project_service import add_member

        proj_repo = MockProjRepo.return_value
        proj_repo.get_by_id = AsyncMock(return_value=StubProject())

        member_repo = MockMemberRepo.return_value
        member_repo.get_member = AsyncMock(return_value=None)
        member_repo.get_role_by_code = AsyncMock(return_value=None)

        mock_session = AsyncMock()

        with pytest.raises(HTTPException) as exc_info:
            await add_member(
                mock_session,
                project_id=TEST_PROJECT_ID,
                user_id=OTHER_USER_ID,
                role_code="BADCODE",
            )

        assert exc_info.value.status_code == 400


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

        req = AddMemberRequest(
            user_id=uuid.uuid4(),
            role_code="DEVELOPER",
        )
        assert req.role_code == "DEVELOPER"

    def test_add_member_request_empty_role_code(self):
        from pydantic import ValidationError

        from app.schemas.project import AddMemberRequest

        with pytest.raises(ValidationError):
            AddMemberRequest(user_id=uuid.uuid4(), role_code="")

    def test_add_member_request_role_code_too_long(self):
        from pydantic import ValidationError

        from app.schemas.project import AddMemberRequest

        with pytest.raises(ValidationError):
            AddMemberRequest(user_id=uuid.uuid4(), role_code="A" * 51)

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
