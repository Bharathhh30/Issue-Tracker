class ProjectServiceBaseException(Exception):
    """Root exception for every error raised within the Project Service.

    Args:
        message (str): Human-readable description of what went wrong.
        detail (str | None): Optional extra context (e.g. field name, ID).
    """

    status_code: int = 500

    def __init__(
        self, message: str = "An unexpected error occurred.", detail: str | None = None
    ) -> None:
        self.message = message
        self.detail = detail
        super().__init__(message)

    def __str__(self) -> str:  # noqa: D105
        if self.detail:
            return f"{self.message} (detail: {self.detail})"
        return self.message


# ─────────────────────────────────────────────────────────────────────────────
# Database / infrastructure exceptions
# ─────────────────────────────────────────────────────────────────────────────


class DatabaseException(ProjectServiceBaseException):
    """Raised when an unexpected database error occurs."""

    status_code = 500

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(message="A database error occurred.", detail=detail)


class DatabaseConnectionException(ProjectServiceBaseException):
    """Raised when the database is unreachable or a connection cannot be established."""

    status_code = 503

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(message="Database connection failed.", detail=detail)


class DatabaseIntegrityException(ProjectServiceBaseException):
    """Raised when a database constraint is violated (unique, FK, check)."""

    status_code = 409

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(
            message="Database integrity constraint violated.", detail=detail
        )


# ─────────────────────────────────────────────────────────────────────────────
# Project exceptions
# ─────────────────────────────────────────────────────────────────────────────


class ProjectNotFoundException(ProjectServiceBaseException):
    """Raised when a requested project cannot be found or caller is not a member.

    Args:
        project_id (str | None): UUID of the missing project.
    """

    status_code = 404

    def __init__(self, project_id: str | None = None) -> None:
        detail = f"project_id={project_id}" if project_id else None
        super().__init__(message="Project not found.", detail=detail)


class DuplicateKeyPrefixException(ProjectServiceBaseException):
    """Raised when a project is created with a key_prefix that already exists.

    Args:
        key_prefix (str | None): The conflicting key prefix.
    """

    status_code = 409

    def __init__(self, key_prefix: str | None = None) -> None:
        detail = f"key_prefix={key_prefix}" if key_prefix else None
        super().__init__(message="Key prefix is already in use.", detail=detail)


class ProjectAlreadyDeletedException(ProjectServiceBaseException):
    """Raised when trying to delete a project that is already soft-deleted.

    Args:
        project_id (str | None): UUID of the deleted project.
    """

    status_code = 409

    def __init__(self, project_id: str | None = None) -> None:
        detail = f"project_id={project_id}" if project_id else None
        super().__init__(message="Project is already deleted.", detail=detail)


# ─────────────────────────────────────────────────────────────────────────────
# Member / Role exceptions
# ─────────────────────────────────────────────────────────────────────────────


class NotProjectManagerException(ProjectServiceBaseException):
    """Raised when an action requires PROJECT_MANAGER role but caller doesn't have it."""

    status_code = 403

    def __init__(self) -> None:
        super().__init__(message="Only project managers can perform this action.")


class MemberAlreadyExistsException(ProjectServiceBaseException):
    """Raised when adding a user who is already a member of the project.

    Args:
        user_id (str | None): UUID of the duplicate user.
    """

    status_code = 409

    def __init__(self, user_id: str | None = None) -> None:
        detail = f"user_id={user_id}" if user_id else None
        super().__init__(
            message="User is already a member of this project.", detail=detail
        )


class RoleNotFoundException(ProjectServiceBaseException):
    """Raised when the specified role does not exist for the given project.

    Args:
        role_id (str | None): The role ID that was not found.
    """

    status_code = 400

    def __init__(self, role_id: str | None = None) -> None:
        detail = f"role_id={role_id}" if role_id else None
        super().__init__(
            message="Role does not exist for this project. Create the role first.",
            detail=detail,
        )


class ProjectRoleNotSeededException(ProjectServiceBaseException):
    """Raised when the seeded PROJECT_MANAGER role is missing from the database."""

    status_code = 500

    def __init__(self) -> None:
        super().__init__(message="PROJECT_MANAGER role not found. Run migrations.")


class MemberNotFoundException(ProjectServiceBaseException):
    """Raised when a target user is not a member of the given project.

    Args:
        user_id (str | None): UUID of the user that was not found.
    """

    status_code = 404

    def __init__(self, user_id: str | None = None) -> None:
        detail = f"user_id={user_id}" if user_id else None
        super().__init__(message="Member not found in this project.", detail=detail)


class CannotModifySelfException(ProjectServiceBaseException):
    """Raised when a PROJECT_MANAGER tries to update or remove their own membership."""

    status_code = 400

    def __init__(self) -> None:
        super().__init__(message="You cannot modify your own project membership.")


# ─────────────────────────────────────────────────────────────────────────────
# Issue exceptions
# ─────────────────────────────────────────────────────────────────────────────


class IssueNotFoundException(ProjectServiceBaseException):
    """Raised when an issue cannot be found by its UUID.

    Args:
        issue_id (str | None): UUID of the missing issue.
    """

    status_code = 404

    def __init__(self, issue_id: str | None = None) -> None:
        detail = f"issue_id={issue_id}" if issue_id else None
        super().__init__(message="Issue not found.", detail=detail)


class InvalidStatusCodeException(ProjectServiceBaseException):
    """Raised when the provided status_code does not exist in issue_statuses.

    Args:
        status_code (str | None): The invalid status code.
    """

    status_code = 400

    def __init__(self, status_code: str | None = None) -> None:
        detail = f"status_code={status_code}" if status_code else None
        super().__init__(
            message="Invalid status code. Check issue_statuses for valid values.",
            detail=detail,
        )


class InvalidPriorityCodeException(ProjectServiceBaseException):
    """Raised when the provided priority_code does not exist in issue_priorities.

    Args:
        priority_code (str | None): The invalid priority code.
    """

    status_code = 400

    def __init__(self, priority_code: str | None = None) -> None:
        detail = f"priority_code={priority_code}" if priority_code else None
        super().__init__(
            message="Invalid priority code. Check issue_priorities for valid values.",
            detail=detail,
        )


class InsufficientPermissionException(ProjectServiceBaseException):
    """Raised when a user lacks the required permission for an action.

    Args:
        action (str | None): Description of the denied action.
    """

    status_code = 403

    def __init__(self, action: str | None = None) -> None:
        detail = f"action={action}" if action else None
        super().__init__(
            message="You do not have permission to perform this action.",
            detail=detail,
        )


class InvalidTagException(ProjectServiceBaseException):
    """Raised when one or more tag IDs are invalid or do not belong to the project.

    Args:
        detail (str | None): Optional context (e.g. the invalid IDs).
    """

    status_code = 400

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(
            message="One or more tag IDs are invalid or do not belong to this project.",
            detail=detail,
        )


# ─────────────────────────────────────────────────────────────────────────────
# Comment exceptions
# ─────────────────────────────────────────────────────────────────────────────


class CommentNotFoundException(ProjectServiceBaseException):
    """Raised when a comment cannot be found by its UUID.

    Args:
        comment_id (str | None): UUID of the missing comment.
    """

    status_code = 404

    def __init__(self, comment_id: str | None = None) -> None:
        detail = f"comment_id={comment_id}" if comment_id else None
        super().__init__(message="Comment not found.", detail=detail)


class CannotEditCommentException(ProjectServiceBaseException):
    """Raised when a user tries to edit a comment they did not author."""

    status_code = 403

    def __init__(self) -> None:
        super().__init__(message="Only the comment author can edit this comment.")
