import uuid
from dataclasses import dataclass

from fastapi import HTTPException, Request, status


@dataclass(frozen=True, slots=True)
class CurrentUser:
    id: uuid.UUID


async def get_current_user(request: Request) -> CurrentUser:
    """Extract the authenticated user from the X-User-ID header.

    The API Gateway validates the JWT and injects this header before
    forwarding requests to the project-service. This service must never
    be reachable without going through the gateway.
    """
    user_id_header = request.headers.get("X-User-ID")

    if not user_id_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing user identity header.",
        )

    try:
        parsed_id = uuid.UUID(user_id_header)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID in identity header.",
        )

    return CurrentUser(id=parsed_id)
