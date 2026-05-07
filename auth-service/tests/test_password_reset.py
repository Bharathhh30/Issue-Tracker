from unittest.mock import AsyncMock, patch

import pytest

REGISTER_URL = "/api/v1/auth/register"
RESET_REQUEST_URL = "/api/v1/auth/password-reset"
RESET_CONFIRM_URL = "/api/v1/auth/password-reset/confirm"

VALID_USER = {
    "email": "resettest@example.com",
    "password": "StrongPass1!",
    "username": "resetuser",
    "display_name": "Reset User",
}


async def _register(client):
    await client.post(REGISTER_URL, json=VALID_USER)


@pytest.mark.asyncio
async def test_password_reset_request_existing_email(client, monkeypatch):
    monkeypatch.setattr("app.config.settings.ENVIRONMENT", "development")
    await _register(client)
    with patch(
        "app.services.auth_service.send_password_reset_email",
        new_callable=AsyncMock,
    ):
        response = await client.post(
            RESET_REQUEST_URL, json={"email": VALID_USER["email"]}
        )
    assert response.status_code == 202
    body = response.json()
    assert "message" in body
    assert "dev_token" in body


@pytest.mark.asyncio
async def test_password_reset_request_nonexistent_email(client):
    response = await client.post(RESET_REQUEST_URL, json={"email": "ghost@example.com"})
    # Must return 202 regardless � no email enumeration
    assert response.status_code == 202
    assert "message" in response.json()


@pytest.mark.asyncio
async def test_password_reset_confirm_success(client, monkeypatch):
    monkeypatch.setattr("app.config.settings.ENVIRONMENT", "development")
    await _register(client)

    with patch(
        "app.services.auth_service.send_password_reset_email",
        new_callable=AsyncMock,
    ):
        reset_resp = await client.post(
            RESET_REQUEST_URL, json={"email": VALID_USER["email"]}
        )
    dev_token = reset_resp.json()["dev_token"]

    confirm_resp = await client.post(
        RESET_CONFIRM_URL,
        json={"token": dev_token, "new_password": "NewSecure2@"},
    )
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["message"] == "Password updated successfully."


@pytest.mark.asyncio
async def test_password_reset_confirm_expired_token(client):
    response = await client.post(
        RESET_CONFIRM_URL,
        json={
            "token": "invalid-token-that-does-not-exist",
            "new_password": "NewSecure2@",
        },
    )
    assert response.status_code == 410
