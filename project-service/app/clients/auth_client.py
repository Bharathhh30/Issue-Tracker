import uuid

import httpx

from app.config import Settings


async def fetch_users_batch(
    user_ids: list[uuid.UUID],
    settings: Settings,
) -> dict[str, str]:
    """Call POST /internal/users/batch on auth-service.

    Returns a mapping of user_id (str) -> username for every found user.
    Missing users are absent from the returned dict.
    Raises httpx.HTTPError on a non-2xx response.
    """
    if not user_ids:
        return {}

    url = f"{settings.AUTH_SERVICE_URL}/internal/users/batch"
    payload = {"ids": [str(uid) for uid in user_ids]}

    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        data = response.json()

    # Response shape: { "users": { "uuid-str": { "username": "...", ... } } }
    return {
        uid_str: profile["username"]
        for uid_str, profile in data.get("users", {}).items()
        if profile.get("username")
    }
