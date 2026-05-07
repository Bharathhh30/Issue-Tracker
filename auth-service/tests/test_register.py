import pytest

REGISTER_URL = "/api/v1/auth/register"

VALID_PAYLOAD = {
    "email": "testuser@example.com",
    "password": "StrongPass1!",
    "username": "testuser",
    "display_name": "Test User",
}


@pytest.mark.asyncio
async def test_register_success(client):
    response = await client.post(REGISTER_URL, json=VALID_PAYLOAD)
    assert response.status_code == 201
    body = response.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    assert "user" in body
    assert body["user"]["email"] == VALID_PAYLOAD["email"]
    assert body["user"]["username"] == VALID_PAYLOAD["username"]
    assert body["user"]["role_code"] == "USER"
    assert body["user"]["role_label"] == "User"


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    await client.post(REGISTER_URL, json=VALID_PAYLOAD)
    duplicate = {**VALID_PAYLOAD, "username": "otheruser"}
    response = await client.post(REGISTER_URL, json=duplicate)
    assert response.status_code == 409
    assert "email" in response.json()["error"]["message"].lower()


@pytest.mark.asyncio
async def test_register_duplicate_username(client):
    await client.post(REGISTER_URL, json=VALID_PAYLOAD)
    duplicate = {**VALID_PAYLOAD, "email": "other@example.com"}
    response = await client.post(REGISTER_URL, json=duplicate)
    assert response.status_code == 409
    assert "username" in response.json()["error"]["message"].lower()


@pytest.mark.asyncio
async def test_register_weak_password(client):
    payload = {**VALID_PAYLOAD, "password": "short"}
    response = await client.post(REGISTER_URL, json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_invalid_email(client):
    payload = {**VALID_PAYLOAD, "email": "notanemail"}
    response = await client.post(REGISTER_URL, json=payload)
    assert response.status_code == 422
