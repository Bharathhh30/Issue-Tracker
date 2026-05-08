import pytest

REGISTER_URL = "/api/v1/auth/register"
ME_URL = "/api/v1/users/me"

VALID_USER = {
    "email": "metest@example.com",
    "password": "StrongPass1!",
    "username": "meuser",
    "display_name": "Me User",
}


LOGIN_URL = "/api/v1/auth/login"


async def _register_and_get_token(client) -> str:
    await client.post(REGISTER_URL, json=VALID_USER)
    login = await client.post(
        LOGIN_URL,
        json={"email": VALID_USER["email"], "password": VALID_USER["password"]},
    )
    return login.json()["access_token"]


@pytest.mark.asyncio
async def test_get_me_success(client):
    token = await _register_and_get_token(client)
    response = await client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == VALID_USER["email"]
    assert body["username"] == VALID_USER["username"]
    assert body["role_code"] == "USER"


@pytest.mark.asyncio
async def test_get_me_no_token(client):
    response = await client.get(ME_URL)
    # HTTPBearer returns 403 when Authorization header is missing entirely
    assert response.status_code in (401, 403)


@pytest.mark.asyncio
async def test_get_me_invalid_token(client):
    response = await client.get(
        ME_URL, headers={"Authorization": "Bearer invalidtoken"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_update_me_display_name(client):
    token = await _register_and_get_token(client)
    response = await client.put(
        ME_URL,
        json={"display_name": "Updated Name"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["display_name"] == "Updated Name"


@pytest.mark.asyncio
async def test_update_me_no_fields(client):
    token = await _register_and_get_token(client)
    response = await client.put(
        ME_URL,
        json={},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["email"] == VALID_USER["email"]


@pytest.mark.asyncio
async def test_update_me_no_token(client):
    response = await client.put(ME_URL, json={"display_name": "X"})
    # HTTPBearer returns 403 when Authorization header is missing entirely
    assert response.status_code in (401, 403)
