"""Data access layer for the refresh_tokens table — no business logic."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.refresh_token import RefreshToken


class TokenRepository:
    """Async repository for refresh token persistence operations in auth_db.

    Stores and looks up tokens by their SHA-256 hash only — the raw token
    is never held server-side. All revocation logic sets revoked_at timestamp.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_refresh_token(
        self,
        user_id: uuid.UUID,
        token_hash: str,
        expires_at: datetime,
        device_info: dict | None = None,
    ) -> RefreshToken:
        """Persist a new refresh token record identified by its SHA-256 hash.

        Args:
            user_id: UUID of the owning user.
            token_hash: SHA-256 hex digest of the raw refresh token.
            expires_at: Absolute expiry timestamp (timezone-aware).
            device_info: Optional JSON blob describing the client device.

        Returns:
            The newly created RefreshToken with all DB-generated fields populated.
        """
        token = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            device_info=device_info,
        )
        self.session.add(token)
        await self.session.flush()
        await self.session.refresh(token)
        return token

    async def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        """Look up a refresh token by its SHA-256 hash.

        Args:
            token_hash: SHA-256 hex digest of the raw token sent by the client.

        Returns:
            The matching RefreshToken or None if not found.
        """
        result = await self.session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        return result.scalar_one_or_none()

    async def revoke(self, token: RefreshToken) -> None:
        """Soft-revoke a single refresh token by setting its revoked_at timestamp.

        Args:
            token: The RefreshToken ORM instance to revoke.
        """
        token.revoked_at = datetime.now(UTC)
        await self.session.flush()

    async def revoke_all_for_user(self, user_id: uuid.UUID) -> None:
        """Revoke all active refresh tokens belonging to a user.

        Used on password reset to invalidate every existing session across
        all devices. Only tokens with revoked_at=NULL are updated.

        Args:
            user_id: UUID of the user whose tokens should all be revoked.
        """
        await self.session.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(
                    None
                ),  # only revoke currently active tokens
            )
            .values(revoked_at=datetime.now(UTC))
        )
        await self.session.flush()
