import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    DatabaseConnectionException,
    DatabaseException,
    DatabaseIntegrityException,
    InvalidTagException,
)
from app.models.issue import Tag


class TagRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_all_by_project(self, project_id: uuid.UUID) -> list[Tag]:
        """Return all tags belonging to a project, ordered alphabetically by name."""
        try:
            result = await self.session.execute(
                select(Tag)
                .where(Tag.project_id == project_id)
                .order_by(Tag.name),
            )
            return list(result.scalars().all())
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def get_by_name_and_project(
        self, name: str, project_id: uuid.UUID
    ) -> Tag | None:
        try:
            result = await self.session.execute(
                select(Tag).where(
                    Tag.name == name,
                    Tag.project_id == project_id,
                ),
            )
            return result.scalar_one_or_none()
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def _get_by_ids_in_project(
        self, tag_ids: list[uuid.UUID], project_id: uuid.UUID
    ) -> list[Tag]:
        try:
            result = await self.session.execute(
                select(Tag).where(
                    Tag.id.in_(tag_ids),
                    Tag.project_id == project_id,
                ),
            )
            return list(result.scalars().all())
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def create(
        self, name: str, color_hex: str, project_id: uuid.UUID
    ) -> Tag:
        try:
            tag = Tag(name=name, color_hex=color_hex, project_id=project_id)
            self.session.add(tag)
            await self.session.flush()
            await self.session.refresh(tag)
            return tag
        except IntegrityError as e:
            await self.session.rollback()
            raise DatabaseIntegrityException(detail=str(e.orig)) from e
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def resolve_tags(
        self,
        existing_tag_ids: list[uuid.UUID] | None,
        new_tags: list[dict] | None,
        project_id: uuid.UUID,
    ) -> list[uuid.UUID]:
        """Resolve existing tag IDs and new tag inputs into a deduplicated list of UUIDs.

        - Validates that all existing_tag_ids belong to the given project (raises 400 if any don't).
        - For each new tag: reuses the tag if a tag with that name already exists in the
          project (preventing duplicates), otherwise creates a new one.
        - The returned list is deduplicated and preserves insertion order.
        """
        # Use dict as an ordered set (Python 3.7+ insertion-ordered dicts).
        resolved: dict[uuid.UUID, None] = {}

        if existing_tag_ids:
            deduped_ids = list(dict.fromkeys(existing_tag_ids))
            validated = await self._get_by_ids_in_project(deduped_ids, project_id)
            if len(validated) != len(deduped_ids):
                found_ids = {t.id for t in validated}
                invalid = [str(i) for i in deduped_ids if i not in found_ids]
                raise InvalidTagException(
                    detail=f"invalid_tag_ids={','.join(invalid)}"
                )
            for tag in validated:
                resolved[tag.id] = None

        if new_tags:
            for new_tag in new_tags:
                name: str = new_tag["name"]
                color: str = new_tag["color"]
                existing = await self.get_by_name_and_project(name, project_id)
                if existing:
                    resolved[existing.id] = None
                else:
                    created = await self.create(name, color, project_id)
                    resolved[created.id] = None

        return list(resolved.keys())
