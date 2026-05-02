import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.project_repo import ProjectRepository


async def generate_issue_key(
    session: AsyncSession,
    project_id: uuid.UUID,
    key_prefix: str,
) -> str:
    """Atomically increment issue_seq and return the new issue key.

    Uses UPDATE ... RETURNING to avoid race conditions under concurrency.
    Returns: e.g. "BE-42"
    """
    project_repo = ProjectRepository(session)
    new_seq = await project_repo.increment_issue_seq(project_id)
    return f"{key_prefix}-{new_seq}"
