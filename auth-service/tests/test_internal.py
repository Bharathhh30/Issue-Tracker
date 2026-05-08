import pytest

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/users/me"
INTERNAL_USER_URL = "/internal/users/{}"
INTERNAL_BATCH_URL = "/internal/users/batch"

VALID_USER = {
    "email": "internaltest@example.com",
    "password": "StrongPass1!",
    "username": "internaluser",
    "display_name": "Internal User",
}


async def _register(client):
    """Register, login, then fetch /users/me to get the user ID."""
    await client.post(REGISTER_URL, json=VALID_USER)
    login = await client.post(
        LOGIN_URL,
        json={"email": VALID_USER["email"], "password": VALID_USER["password"]},
    )
    token = login.json()["access_token"]
    me = await client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
    return me.json()["id"]


@pytest.mark.asyncio
async def test_get_user_internal_success(client):
    user_id = await _register(client)
    response = await client.get(INTERNAL_USER_URL.format(user_id))
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == user_id
    assert body["username"] == VALID_USER["username"]
    assert body["is_active"] is True


@pytest.mark.asyncio
async def test_get_user_internal_not_found(client):
    response = await client.get(
        INTERNAL_USER_URL.format("00000000-0000-0000-0000-000000000000")
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_batch_users_success(client):
    user_id = await _register(client)
    response = await client.post(INTERNAL_BATCH_URL, json={"ids": [user_id]})
    assert response.status_code == 200
    body = response.json()
    assert "users" in body
    assert user_id in body["users"]
    assert body["users"][user_id]["username"] == VALID_USER["username"]


@pytest.mark.asyncio
async def test_batch_users_missing_ids(client):
    response = await client.post(
        INTERNAL_BATCH_URL,
        json={"ids": ["00000000-0000-0000-0000-000000000000"]},
    )
    assert response.status_code == 200
    assert response.json()["users"] == {}


@pytest.mark.asyncio
async def test_batch_users_empty(client):
    response = await client.post(INTERNAL_BATCH_URL, json={"ids": []})
    assert response.status_code == 200
    assert response.json()["users"] == {}
