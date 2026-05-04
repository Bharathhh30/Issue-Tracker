"""Data access layer for the users table — no business logic."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    """Async repository for all user record operations in auth_db.

    Every method delegates directly to the database — no business rules,
    no password hashing, no token logic. That belongs in the service layer.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_email(self, email: str) -> User | None:
        """Fetch a user by email address (case-insensitive via lowercase normalisation).

        Args:
            email: The email address to look up. Lowercased before querying.

        Returns:
            The matching User or None if not found.
        """
        result = await self.session.execute(
            select(User).where(User.email == email.lower())
        )
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        """Fetch a user by their unique username.

        Args:
            username: Exact username to look up (case-sensitive).

        Returns:
            The matching User or None if not found.
        """
        result = await self.session.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: uuid.UUID | str) -> User | None:
        """Fetch a user by their UUID primary key.

        Accepts both a UUID object and a raw UUID string — converts internally
        so callers do not need to parse before calling.

        Args:
            user_id: The user's UUID, either as uuid.UUID or a valid UUID string.

        Returns:
            The matching User or None if not found.
        """
        if isinstance(user_id, str):
            user_id = uuid.UUID(user_id)

        result = await self.session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_ids(self, user_ids: list[uuid.UUID]) -> list[User]:
        """Fetch multiple users by a list of UUID primary keys.

        Args:
            user_ids: List of UUIDs to look up. Duplicates are handled by the caller.

        Returns:
            List of matching User instances. Missing IDs produce no error — they are
            simply absent from the result.
        """
        if not user_ids:
            return []
        result = await self.session.execute(select(User).where(User.id.in_(user_ids)))
        return list(result.scalars().all())

    async def get_all_active(self) -> list[User]:
        """Fetch all active users ordered by username.

        Returns:
            List of active User instances sorted alphabetically by username.
        """
        result = await self.session.execute(
            select(User).where(User.is_active.is_(True)).order_by(User.username)
        )
        return list(result.scalars().all())

    async def create(
        self,
        email: str,
        username: str,
        password_hash: str,
        display_name: str | None = None,
    ) -> User:
        """Insert a new user record and return the persisted instance.

        Args:
            email: Unique email address (stored lowercase).
            username: Unique username.
            password_hash: bcrypt hash of the user's password.
            display_name: Optional human-readable name.

        Returns:
            The newly created User with all DB-generated fields populated.
        """
        user = User(
            email=email.lower(),
            username=username,
            password_hash=password_hash,
            display_name=display_name,
        )
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def update(self, user: User, **kwargs: object) -> User:
        """Update arbitrary fields on an existing user record.

        Args:
            user: The ORM User instance to update.
            **kwargs: Field names and their new values.

        Returns:
            The updated User with refreshed DB state.
        """
        for key, value in kwargs.items():
            setattr(user, key, value)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def update_mfa_fields(
        self,
        user_id: uuid.UUID,
        *,
        mfa_secret: str | None,
        mfa_enabled: bool,
    ) -> None:
        """Persist MFA secret (encrypted) and enabled flag for a user.

        Args:
            user_id: UUID of the user to update.
            mfa_secret: Fernet-encrypted Base32 secret, or None when disabling.
            mfa_enabled: Whether MFA is now active for this user.
        """
        user = await self.get_by_id(user_id)
        if user is None:
            return
        user.mfa_secret = mfa_secret
        user.mfa_enabled = mfa_enabled
