"""RS256 JWT issuance, verification, and JWKS public key endpoint."""

import base64
import uuid
from datetime import UTC, datetime, timedelta

from jose import jwt

from app.config import settings

ALGORITHM = "RS256"


def validate_rsa_keys() -> None:
    """Validate that both RSA keys are well-formed PEM at service startup.

    Raises:
        ValueError: If either key is a placeholder, empty, or not a valid PEM.
    """
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.rsa import (
        RSAPrivateKey,
        RSAPublicKey,
    )

    private_pem = settings.JWT_PRIVATE_KEY.replace("\\n", "\n").encode()
    public_pem = settings.JWT_PUBLIC_KEY.replace("\\n", "\n").encode()

    try:
        private_key = serialization.load_pem_private_key(private_pem, password=None)
        if not isinstance(private_key, RSAPrivateKey):
            raise ValueError("JWT_PRIVATE_KEY is not an RSA private key.")
    except Exception as exc:
        raise ValueError(
            f"Invalid JWT_PRIVATE_KEY — service cannot start: {exc}"
        ) from exc

    try:
        public_key = serialization.load_pem_public_key(public_pem)
        if not isinstance(public_key, RSAPublicKey):
            raise ValueError("JWT_PUBLIC_KEY is not an RSA public key.")
    except Exception as exc:
        raise ValueError(
            f"Invalid JWT_PUBLIC_KEY — service cannot start: {exc}"
        ) from exc


def issue_access_token(user_id: str, email: str, role: str) -> str:
    """Sign and return an RS256 access token with the standard claim set.

    Claims issued per the inter-service JWT contract:
        sub, email, role, jti, iat, exp

    Args:
        user_id: The user's UUID string — stored in the `sub` claim.
        email: The user's email — stored in the `email` claim.
        role: The platform role code (USER / ADMIN) — stored in `role` claim.

    Returns:
        A signed JWT string. Lifetime is ACCESS_TOKEN_EXPIRE_SECONDS (900s).
    """
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + timedelta(seconds=settings.ACCESS_TOKEN_EXPIRE_SECONDS),
    }
    # PEM keys are stored with literal \n in .env — convert before use
    private_key = settings.JWT_PRIVATE_KEY.replace("\\n", "\n")
    return jwt.encode(claims, private_key, algorithm=ALGORITHM)


def verify_token(token: str) -> dict:
    """Verify an RS256 JWT signature and return the decoded payload.

    Args:
        token: The raw JWT string from the Authorization header.

    Returns:
        The decoded claims dict if the signature and expiry are valid.

    Raises:
        jose.JWTError: If the token is malformed, expired, or has an invalid signature.
    """
    public_key = settings.JWT_PUBLIC_KEY.replace("\\n", "\n")
    return jwt.decode(token, public_key, algorithms=[ALGORITHM])


def get_jwks() -> dict:
    """Build the JWKS response from the configured RSA public key.

    Consumed by the Gateway and project-service to verify access tokens
    without holding the private key. Served at /.well-known/jwks.json.

    Returns:
        A JWKS dict containing the RSA public key components in JWK format.
    """
    from cryptography.hazmat.primitives import serialization

    public_key_pem = settings.JWT_PUBLIC_KEY.replace("\\n", "\n").encode()
    public_key = serialization.load_pem_public_key(public_key_pem)
    pub_numbers = public_key.public_numbers()  # type: ignore[union-attr]

    def _int_to_base64url(n: int) -> str:
        byte_length = (n.bit_length() + 7) // 8
        return (
            base64.urlsafe_b64encode(n.to_bytes(byte_length, "big"))
            .rstrip(b"=")
            .decode()
        )

    return {
        "keys": [
            {
                "kty": "RSA",
                "use": "sig",
                "alg": "RS256",
                "kid": "key-v1",
                "n": _int_to_base64url(pub_numbers.n),
                "e": _int_to_base64url(pub_numbers.e),
            }
        ]
    }
