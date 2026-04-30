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
    """Raised when the specified role_code does not exist for the given project.

    Args:
        role_code (str | None): The role code that was not found.
    """

    status_code = 400

    def __init__(self, role_code: str | None = None) -> None:
        detail = f"role_code={role_code}" if role_code else None
        super().__init__(
            message="Role does not exist for this project. Create the role first.",
            detail=detail,
        )


class ProjectRoleNotSeededException(ProjectServiceBaseException):
    """Raised when the seeded PROJECT_MANAGER role is missing from the database."""

    status_code = 500

    def __init__(self) -> None:
        super().__init__(message="PROJECT_MANAGER role not found. Run migrations.")
