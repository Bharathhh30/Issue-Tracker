"""Application settings loaded from environment variables via pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration for auth-service.

    All values are resolved from the .env file at startup. Fields with no
    default are required — the service will refuse to start if they are absent.
    Never hardcode secrets — always use environment variables.
    """

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/auth_db"
    REDIS_URL: str = "redis://localhost:6379/1"
    # RSA PEM strings — empty string default allows the service to start
    # without a .env for testing. validate_rsa_keys() in the lifespan handler
    # will reject empty/invalid values before the first request is served.
    JWT_PRIVATE_KEY: str = ""
    JWT_PUBLIC_KEY: str = ""
    ACCESS_TOKEN_EXPIRE_SECONDS: int = 900
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    PASSWORD_RESET_TOKEN_EXPIRE_SECONDS: int = 900
    SERVICE_NAME: str = "auth-service"
    SERVICE_PORT: int = 8001
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    # Fernet key for encrypting mfa_secret at rest — generate with: Fernet.generate_key().decode()
    MFA_ENCRYPTION_KEY: str = ""

    # Email delivery — EMAIL_PROVIDER=smtp sends via STARTTLS SMTP
    # Set EMAIL_PROVIDER=none to disable sending (logs reset URL to stdout instead)
    EMAIL_PROVIDER: str = "smtp"  # "smtp" | "none"
    EMAIL_FROM: str = "noreply@example.com"
    FRONTEND_URL: str = "http://localhost:5173"
    SMTP_HOST: str = "smtp.example.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASS: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        """Split the comma-separated CORS_ORIGINS string into a list."""
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]


settings = Settings()
