import pytest

REGISTER_URL = "/api/v1/auth/register"
LOGOUT_URL = "/api/v1/auth/logout"
REFRESH_URL = "/api/v1/auth/refresh"
JWKS_URL = "/.well-known/jwks.json"

VALID_USER = {
    "email": "logouttest@example.com",
    "password": "StrongPass1!",
    "username": "logoutuser",
    "display_name": "Logout User",
}


LOGIN_URL = "/api/v1/auth/login"


async def _register_and_login(client):
    """Register then login — returns the login response (has access_token + refresh_token cookie)."""
    await client.post(REGISTER_URL, json=VALID_USER)
    return await client.post(
        LOGIN_URL,
        json={"email": VALID_USER["email"], "password": VALID_USER["password"]},
    )


@pytest.mark.asyncio
async def test_logout_success(client):
    reg = await _register_and_login(client)
    token = reg.json()["access_token"]
    response = await client.post(
        LOGOUT_URL,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_logout_no_token(client):
    response = await client.post(LOGOUT_URL)
    # HTTPBearer returns 403 when Authorization header is missing entirely
    assert response.status_code in (401, 403)


@pytest.mark.asyncio
async def test_logout_invalid_token(client):
    response = await client.post(
        LOGOUT_URL,
        headers={"Authorization": "Bearer notavalidtoken"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_success(client):
    reg = await _register_and_login(client)
    refresh_token = reg.cookies.get("refresh_token")
    client.cookies.set("refresh_token", refresh_token)
    response = await client.post(REFRESH_URL)
    assert response.status_code == 200
    assert "access_token" in response.json()
    client.cookies.clear()


@pytest.mark.asyncio
async def test_refresh_no_cookie(client):
    response = await client.post(REFRESH_URL)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token_rotation(client):
    reg = await _register_and_login(client)
    refresh_token = reg.cookies.get("refresh_token")

    client.cookies.set("refresh_token", refresh_token)
    first = await client.post(REFRESH_URL)
    assert first.status_code == 200

    rotated_token = first.cookies.get("refresh_token") or refresh_token
    client.cookies.set("refresh_token", rotated_token)
    second = await client.post(REFRESH_URL)
    assert second.status_code == 200

    client.cookies.clear()
    assert first.json()["access_token"] != second.json()["access_token"]


@pytest.mark.asyncio
async def test_jwks_endpoint(client):
    response = await client.get(JWKS_URL)
    assert response.status_code == 200
    body = response.json()
    assert "keys" in body
    assert len(body["keys"]) > 0
    key = body["keys"][0]
    assert key["kty"] == "RSA"
    assert key["use"] == "sig"
    assert "n" in key
    assert "e" in key


@pytest.mark.asyncio
async def test_blacklisted_token_rejected(client):
    """After logout, the access token must be rejected with 401 (blacklist enforced)."""
    reg = await _register_and_login(client)
    token = reg.json()["access_token"]

    logout = await client.post(
        LOGOUT_URL,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert logout.status_code == 204

    # The same token must now be rejected — blacklist check enforced in get_current_user_id
    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Token has been revoked."
