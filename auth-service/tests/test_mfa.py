"""Tests for MFA TOTP endpoints — setup, verify-setup, challenge, disable."""

from unittest.mock import patch

import pyotp
import pytest
from cryptography.fernet import Fernet

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
MFA_SETUP_URL = "/api/v1/auth/mfa/setup"
MFA_VERIFY_SETUP_URL = "/api/v1/auth/mfa/verify-setup"
MFA_CHALLENGE_URL = "/api/v1/auth/mfa/challenge"
MFA_DISABLE_URL = "/api/v1/auth/mfa/disable"

_VALID_USER = {
    "email": "mfauser@example.com",
    "password": "StrongPass1!",
    "username": "mfauser",
    "display_name": "MFA User",
}

# Stable Fernet key for all tests
_TEST_FERNET_KEY = Fernet.generate_key().decode()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _register_and_login(client) -> str:
    """Register user and return Bearer access token."""
    await client.post(REGISTER_URL, json=_VALID_USER)
    resp = await client.post(
        LOGIN_URL,
        json={"email": _VALID_USER["email"], "password": _VALID_USER["password"]},
    )
    assert resp.status_code == 200
    return resp.json()["access_token"]


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# MFA Setup
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_mfa_setup_returns_secret_and_uri(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        resp = await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
    assert resp.status_code == 200
    body = resp.json()
    assert "secret" in body
    assert "otpauth_uri" in body
    assert body["otpauth_uri"].startswith("otpauth://totp/")
    assert len(body["secret"]) >= 16  # Base32 secrets are at least 16 chars


@pytest.mark.asyncio
async def test_mfa_setup_requires_auth(client):
    resp = await client.post(MFA_SETUP_URL)
    # HTTPBearer returns 403 when Authorization header is missing entirely
    assert resp.status_code in (401, 403)


# ---------------------------------------------------------------------------
# MFA Verify Setup
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_mfa_verify_setup_with_valid_code(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        setup_resp = await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        assert setup_resp.status_code == 200
        plain_secret = setup_resp.json()["secret"]

        valid_code = pyotp.TOTP(plain_secret).now()
        verify_resp = await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": valid_code},
            headers=_auth_headers(token),
        )
    assert verify_resp.status_code == 204


@pytest.mark.asyncio
async def test_mfa_verify_setup_with_invalid_code_returns_400(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        verify_resp = await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": "000000"},
            headers=_auth_headers(token),
        )
    assert verify_resp.status_code == 400


@pytest.mark.asyncio
async def test_mfa_verify_setup_without_prior_setup_returns_400(client):
    token = await _register_and_login(client)
    # Skip /setup — go straight to /verify-setup
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        resp = await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": "123456"},
            headers=_auth_headers(token),
        )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_mfa_verify_setup_already_enabled_returns_409(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        # First enable
        setup_resp = await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        plain_secret = setup_resp.json()["secret"]
        valid_code = pyotp.TOTP(plain_secret).now()
        await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": valid_code},
            headers=_auth_headers(token),
        )

        # Try to enable again
        await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        valid_code2 = pyotp.TOTP(plain_secret).now()
        resp = await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": valid_code2},
            headers=_auth_headers(token),
        )
    assert resp.status_code == 409


# ---------------------------------------------------------------------------
# Login → MFA required (202)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_login_returns_202_when_mfa_enabled(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        # Enable MFA
        setup_resp = await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        plain_secret = setup_resp.json()["secret"]
        valid_code = pyotp.TOTP(plain_secret).now()
        await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": valid_code},
            headers=_auth_headers(token),
        )

        # Re-login — should get 202
        login_resp = await client.post(
            LOGIN_URL,
            json={"email": _VALID_USER["email"], "password": _VALID_USER["password"]},
        )
    assert login_resp.status_code == 202
    body = login_resp.json()
    assert body["mfa_required"] is True
    assert "mfa_session_token" in body
    assert body["expires_in"] == 300


@pytest.mark.asyncio
async def test_login_returns_200_when_mfa_not_enabled(client):
    await client.post(REGISTER_URL, json=_VALID_USER)
    resp = await client.post(
        LOGIN_URL,
        json={"email": _VALID_USER["email"], "password": _VALID_USER["password"]},
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json()


# ---------------------------------------------------------------------------
# MFA Challenge
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_mfa_challenge_with_valid_code_returns_jwt(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        # Enable MFA
        setup_resp = await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        plain_secret = setup_resp.json()["secret"]
        code1 = pyotp.TOTP(plain_secret).now()
        await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": code1},
            headers=_auth_headers(token),
        )

        # Login → 202
        login_resp = await client.post(
            LOGIN_URL,
            json={"email": _VALID_USER["email"], "password": _VALID_USER["password"]},
        )
        assert login_resp.status_code == 202
        mfa_session_token = login_resp.json()["mfa_session_token"]

        # Challenge with valid code
        code2 = pyotp.TOTP(plain_secret).now()
        challenge_resp = await client.post(
            MFA_CHALLENGE_URL,
            json={"mfa_session_token": mfa_session_token, "code": code2},
        )
    assert challenge_resp.status_code == 200
    body = challenge_resp.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_mfa_challenge_with_invalid_code_returns_400(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        setup_resp = await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        plain_secret = setup_resp.json()["secret"]
        code1 = pyotp.TOTP(plain_secret).now()
        await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": code1},
            headers=_auth_headers(token),
        )

        login_resp = await client.post(
            LOGIN_URL,
            json={"email": _VALID_USER["email"], "password": _VALID_USER["password"]},
        )
        mfa_session_token = login_resp.json()["mfa_session_token"]

        resp = await client.post(
            MFA_CHALLENGE_URL,
            json={"mfa_session_token": mfa_session_token, "code": "000000"},
        )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_mfa_challenge_with_invalid_session_returns_401(client):
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        import uuid

        fake_user_id = str(uuid.uuid4())
        resp = await client.post(
            MFA_CHALLENGE_URL,
            json={
                "mfa_session_token": f"{fake_user_id}:not-a-real-token",
                "code": "123456",
            },
        )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_mfa_challenge_session_is_one_time_use(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        setup_resp = await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        plain_secret = setup_resp.json()["secret"]
        code1 = pyotp.TOTP(plain_secret).now()
        await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": code1},
            headers=_auth_headers(token),
        )

        login_resp = await client.post(
            LOGIN_URL,
            json={"email": _VALID_USER["email"], "password": _VALID_USER["password"]},
        )
        mfa_session_token = login_resp.json()["mfa_session_token"]
        code2 = pyotp.TOTP(plain_secret).now()

        # First use — success
        first = await client.post(
            MFA_CHALLENGE_URL,
            json={"mfa_session_token": mfa_session_token, "code": code2},
        )
        assert first.status_code == 200

        # Second use — session deleted, must fail
        code3 = pyotp.TOTP(plain_secret).now()
        second = await client.post(
            MFA_CHALLENGE_URL,
            json={"mfa_session_token": mfa_session_token, "code": code3},
        )
        assert second.status_code == 401


# ---------------------------------------------------------------------------
# Disable MFA
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_disable_mfa_with_valid_password_and_code(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        # Enable MFA
        setup_resp = await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        plain_secret = setup_resp.json()["secret"]
        code1 = pyotp.TOTP(plain_secret).now()
        await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": code1},
            headers=_auth_headers(token),
        )

        # Disable
        code2 = pyotp.TOTP(plain_secret).now()
        resp = await client.post(
            MFA_DISABLE_URL,
            json={"password": _VALID_USER["password"], "code": code2},
            headers=_auth_headers(token),
        )
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_disable_mfa_wrong_password_returns_401(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        setup_resp = await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        plain_secret = setup_resp.json()["secret"]
        code1 = pyotp.TOTP(plain_secret).now()
        await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": code1},
            headers=_auth_headers(token),
        )

        code2 = pyotp.TOTP(plain_secret).now()
        resp = await client.post(
            MFA_DISABLE_URL,
            json={"password": "WrongPass9!", "code": code2},
            headers=_auth_headers(token),
        )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_disable_mfa_invalid_code_returns_400(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        setup_resp = await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        plain_secret = setup_resp.json()["secret"]
        code1 = pyotp.TOTP(plain_secret).now()
        await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": code1},
            headers=_auth_headers(token),
        )

        resp = await client.post(
            MFA_DISABLE_URL,
            json={"password": _VALID_USER["password"], "code": "000000"},
            headers=_auth_headers(token),
        )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_disable_mfa_when_not_enabled_returns_400(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        resp = await client.post(
            MFA_DISABLE_URL,
            json={"password": _VALID_USER["password"], "code": "123456"},
            headers=_auth_headers(token),
        )
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_mfa_rate_limit_returns_429_after_5_attempts(client):
    token = await _register_and_login(client)
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        await client.post(MFA_SETUP_URL, headers=_auth_headers(token))

        # Submit 6 bad codes — 6th should be rate-limited
        for i in range(6):
            resp = await client.post(
                MFA_VERIFY_SETUP_URL,
                json={"code": "000000"},
                headers=_auth_headers(token),
            )

        assert resp.status_code == 429
        assert (
            resp.json()["error"]["message"]
            == "Too many MFA attempts. Try again in 5 minutes."
        )


# ---------------------------------------------------------------------------
# Edge cases — uncovered branches
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_mfa_challenge_malformed_session_token_returns_401(client):
    """Covers router line: bad compound token format (no ':' separator)."""
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        resp = await client.post(
            MFA_CHALLENGE_URL,
            json={"mfa_session_token": "not-a-valid-compound-token", "code": "123456"},
        )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_mfa_challenge_non_uuid_user_id_returns_401(client):
    """Covers router line: compound token with invalid UUID part."""
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", _TEST_FERNET_KEY):
        resp = await client.post(
            MFA_CHALLENGE_URL,
            json={"mfa_session_token": "not-a-uuid:some-token", "code": "123456"},
        )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_mfa_setup_without_encryption_key_returns_500(client):
    """Covers mfa_service line: MFA_ENCRYPTION_KEY empty → RuntimeError → 500."""
    token = await _register_and_login(client)
    # Clear the key so _get_fernet() raises RuntimeError
    with patch("app.config.settings.MFA_ENCRYPTION_KEY", ""):
        # Setup itself doesn't use Fernet — verify-setup does
        setup_resp = await client.post(MFA_SETUP_URL, headers=_auth_headers(token))
        assert setup_resp.status_code == 200
        plain_secret = setup_resp.json()["secret"]

        valid_code = pyotp.TOTP(plain_secret).now()
        resp = await client.post(
            MFA_VERIFY_SETUP_URL,
            json={"code": valid_code},
            headers=_auth_headers(token),
        )
    # RuntimeError from missing key bubbles up as 500
    assert resp.status_code == 500
