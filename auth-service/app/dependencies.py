"""FastAPI dependencies for JWT extraction and validation."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.services.jwt_handler import verify_token

bearer_scheme = HTTPBearer()


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> str:
    """Extract the authenticated user's UUID from a Bearer JWT.

    Args:
        credentials: The Authorization header parsed by HTTPBearer.

    Returns:
        The `sub` claim (user UUID as string) from the validated token.

    Raises:
        401 Unauthorized — token missing, malformed, expired, or invalid signature.
    """
    try:
        payload = verify_token(credentials.credentials)
        return str(payload["sub"])
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )


async def get_current_token_payload(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    """Extract and return the full decoded JWT payload.

    Used by endpoints that need more than just the user ID — e.g. logout
    needs the `jti` and `exp` claims to blacklist the token correctly.

    Args:
        credentials: The Authorization header parsed by HTTPBearer.

    Returns:
        The full decoded claims dict (sub, email, role, jti, iat, exp).

    Raises:
        401 Unauthorized — token missing, malformed, expired, or invalid signature.
    """
    try:
        return verify_token(credentials.credentials)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )
