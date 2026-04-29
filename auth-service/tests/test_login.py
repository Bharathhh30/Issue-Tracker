import pytest

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"

VALID_USER = {
    "email": "logintest@example.com",
    "password": "StrongPass1!",
    "username": "loginuser",
    "display_name": "Login User",
}


async def _register(client):
    await client.post(REGISTER_URL, json=VALID_USER)


@pytest.mark.asyncio
async def test_login_success(client):
    await _register(client)
    response = await client.post(
        LOGIN_URL,
        json={"email": VALID_USER["email"], "password": VALID_USER["password"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    await _register(client)
    response = await client.post(
        LOGIN_URL,
        json={"email": VALID_USER["email"], "password": "WrongPass9!"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_email(client):
    response = await client.post(
        LOGIN_URL,
        json={"email": "nobody@example.com", "password": "StrongPass1!"},
    )
    assert response.status_code == 401
    # Must not reveal user doesn't exist � same message as wrong password
    assert "detail" in response.json()


@pytest.mark.asyncio
async def test_login_inactive_user(client, db_session):
    await _register(client)

    from sqlalchemy import update

    from app.models.user import User

    await db_session.execute(
        update(User).where(User.email == VALID_USER["email"]).values(is_active=False)
    )
    await db_session.commit()

    response = await client.post(
        LOGIN_URL,
        json={"email": VALID_USER["email"], "password": VALID_USER["password"]},
    )
    assert response.status_code == 401
