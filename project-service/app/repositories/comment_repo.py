import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    DatabaseConnectionException,
    DatabaseException,
    DatabaseIntegrityException,
)
from app.models.comment import Comment


class CommentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        issue_id: uuid.UUID,
        author_id: uuid.UUID,
        content: str,
    ) -> Comment:
        try:
            comment = Comment(
                issue_id=issue_id,
                author_id=author_id,
                content=content,
            )
            self.session.add(comment)
            await self.session.flush()
            await self.session.refresh(comment)
            return comment
        except IntegrityError as e:
            await self.session.rollback()
            raise DatabaseIntegrityException(detail=str(e.orig)) from e
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def get_by_id(self, comment_id: uuid.UUID) -> Comment | None:
        try:
            result = await self.session.execute(
                select(Comment).where(
                    Comment.id == comment_id,
                    Comment.is_deleted.is_(False),
                )
            )
            return result.scalar_one_or_none()
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def get_by_issue(
        self,
        issue_id: uuid.UUID,
        *,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Comment], int]:
        """Return (comments, total_count) for an issue, oldest-first, paginated."""
        try:
            base_where = [
                Comment.issue_id == issue_id,
                Comment.is_deleted.is_(False),
            ]

            count_result = await self.session.execute(
                select(func.count()).select_from(Comment).where(*base_where)
            )
            total: int = count_result.scalar_one()

            rows_result = await self.session.execute(
                select(Comment)
                .where(*base_where)
                .order_by(Comment.created_at.asc())
                .limit(limit)
                .offset(offset)
            )
            comments = list(rows_result.scalars().all())
            return comments, total
        except OperationalError as e:
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            raise DatabaseException(detail=str(e)) from e

    async def update(self, comment: Comment, content: str) -> Comment:
        try:
            comment.content = content
            comment.updated_at = datetime.now(tz=UTC)
            await self.session.flush()
            await self.session.refresh(comment)
            return comment
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e

    async def soft_delete(self, comment: Comment) -> None:
        try:
            comment.is_deleted = True
            await self.session.flush()
        except OperationalError as e:
            await self.session.rollback()
            raise DatabaseConnectionException(detail=str(e.orig)) from e
        except SQLAlchemyError as e:
            await self.session.rollback()
            raise DatabaseException(detail=str(e)) from e
