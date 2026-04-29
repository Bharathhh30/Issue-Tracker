from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    DATABASE_URL: str
    REDIS_URL: str = "redis://localhost:6379/2"
    AUTH_SERVICE_URL: str = "http://auth-service:8001"
    JWT_PUBLIC_KEY: str
    JWT_ALGORITHM: str = "RS256"
    PROJECT_SERVICE_PORT: int = 8002


@lru_cache
def get_settings() -> Settings:
    return Settings()
