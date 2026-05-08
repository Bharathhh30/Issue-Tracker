"""JWT validation dependency — decodes RS256 tokens and checks blacklist.

This is the gateway's single point of authentication. Protected routes
depend on `verify_jwt` which:
1. Extracts the Bearer token from the Authorization header
2. Decodes and validates using the RSA public key (RS256 only)
3. Checks Redis DB 1 for blacklisted JTIs (revoked on logout)
4. Returns the decoded claims for header injection

The gateway NEVER holds the private key — only the public key for verification.
"""

import logging
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.config import settings
from app.redis.client import get_blacklist_redis

ALGORITHM = "RS256"

bearer_scheme = HTTPBearer(auto_error=False)

logger = logging.getLogger("gateway.auth")


@dataclass(frozen=True, slots=True)
class TokenPayload:
    """Decoded JWT claims — injected into downstream service headers."""

    user_id: str
    email: str
    role: str
    jti: str


# Public routes that bypass JWT validation entirely
# Format: (METHOD, path_prefix)
PUBLIC_ROUTES: set[tuple[str, str]] = {
    ("POST", "/api/v1/auth/register"),
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/refresh"),
    ("POST", "/api/v1/auth/password-reset"),
    ("POST", "/api/v1/auth/password-reset/confirm"),
    ("POST", "/api/v1/auth/mfa/challenge"),
    ("GET", "/.well-known/jwks.json"),
}


def is_public_route(method: str, path: str) -> bool:
    """Check if the request matches a public route that skips JWT validation."""
    return (method.upper(), path.rstrip("/")) in PUBLIC_ROUTES


async def verify_jwt(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> TokenPayload | None:
    """Validate the JWT and return decoded claims, or None for public routes.

    For public routes: returns None (no auth required).
    For protected routes: validates token and returns TokenPayload.

    Raises:
        HTTPException 401: If token is missing, malformed, expired,
                           uses wrong algorithm, or is blacklisted.
    """
    # Skip validation for public routes
    if is_public_route(request.method, request.url.path):
        return None

    # Protected route — token is required
    if credentials is None:
        logger.warning("missing bearer token", extra={"path": request.url.path})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    public_key = settings.JWT_PUBLIC_KEY.replace("\\n", "\n")

    if not public_key.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="JWT validation not configured.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Decode and validate — RS256 only, reject HS256 or others
    try:
        payload = jwt.decode(token, public_key, algorithms=[ALGORITHM])
    except JWTError:
        logger.warning("jwt decode failed", extra={"path": request.url.path})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Validate required claims exist
    sub = payload.get("sub")
    email = payload.get("email")
    role = payload.get("role")
    jti = payload.get("jti")

    if not all([sub, email, role, jti]):
        logger.warning("jwt missing required claims", extra={"path": request.url.path})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is missing required claims.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check Redis blacklist (DB 1) — token revoked on logout
    blacklist_redis = await get_blacklist_redis()
    is_blacklisted = await blacklist_redis.exists(f"auth:blacklist:{jti}")
    if is_blacklisted:
        logger.warning(
            "blacklisted token used",
            extra={"jti": jti, "user_id": sub, "path": request.url.path},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenPayload(user_id=str(sub), email=email, role=role, jti=jti)
