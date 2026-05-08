# Import all models here so every model is registered on Base.metadata
# before any SQLAlchemy session tries to resolve foreign key references.
from app.models.platform_role import PlatformRole  # noqa: F401
from app.models.refresh_token import RefreshToken  # noqa: F401
from app.models.user import User  # noqa: F401

__all__ = ["PlatformRole", "RefreshToken", "User"]
