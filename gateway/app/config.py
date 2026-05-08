"""Application settings loaded from environment variables via pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration for the API gateway.

    All values are resolved from the .env file at startup. Fields with no
    default are required — the service will refuse to start if they are absent.
    Never hardcode secrets — always use environment variables.
    """

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    SERVICE_NAME: str = "gateway"
    SERVICE_PORT: int = 8000

    # Upstream URLs — Docker service names in compose, localhost in tests
    AUTH_SERVICE_URL: str = "http://auth-service:8001"
    PROJECT_SERVICE_URL: str = "http://project-service:8002"

    # Redis — Gateway owns DB 0; reads auth blacklist from DB 1
    REDIS_URL: str = "redis://redis:6379/0"
    REDIS_BLACKLIST_URL: str = "redis://redis:6379/1"

    # RSA public key — PEM format, literal \n in .env
    JWT_PUBLIC_KEY: str = ""

    # Rate limiting — general
    RATE_LIMIT_MAX: int = 100
    RATE_LIMIT_WINDOW_SEC: int = 60
    # Rate limiting — auth endpoints (login/register brute-force protection)
    AUTH_RATE_LIMIT_MAX: int = 30

    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        """Split the comma-separated CORS_ORIGINS string into a list."""
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]


settings = Settings()
