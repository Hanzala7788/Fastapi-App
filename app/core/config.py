"""Application settings.

Official FastAPI pattern: a ``pydantic-settings`` ``BaseSettings`` subclass read from
the environment / ``.env`` file, exposed through an ``@lru_cache`` factory so the file is
parsed once and the object can be overridden in tests via dependency injection.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from typing import Any

from pydantic import AnyHttpUrl, Field, PostgresDsn, computed_field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    local = "local"
    staging = "staging"
    production = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Runtime ----------------------------------------------------------------
    ENVIRONMENT: Environment = Environment.local
    LOG_LEVEL: str = "INFO"
    LOG_JSON: bool = False

    # API --------------------------------------------------------------------
    PROJECT_NAME: str = "AI Suite API"
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[AnyHttpUrl] | list[str] = Field(default_factory=list)

    # Database ---------------------------------------------------------------
    DATABASE_URL: PostgresDsn | None = None
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "app_db"

    # Auth — tokens issued by this service ----------------------------------
    JWT_SECRET: str = "change-me"
    JWT_ALGORITHM: str = "HS256"
    JWT_ISSUER: str = "ai-suite"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Auth — external identity-service trust --------------------------------
    IDENTITY_JWT_SECRET: str | None = None
    IDENTITY_JWKS_URL: AnyHttpUrl | None = None
    IDENTITY_ISSUER: str = "identity-service"
    IDENTITY_AUDIENCE: str = "ai-suite"

    # Observability ----------------------------------------------------------
    SENTRY_DSN: str | None = None
    OTEL_EXPORTER_OTLP_ENDPOINT: str | None = None
    OTEL_SERVICE_NAME: str = "ai-suite"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _split_cors(cls, value: Any) -> Any:
        # Allow a comma-separated string in addition to a JSON list.
        if isinstance(value, str) and not value.startswith("["):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("DATABASE_URL", "IDENTITY_JWKS_URL", "SENTRY_DSN", mode="before")
    @classmethod
    def _empty_str_to_none(cls, value: Any) -> Any:
        # Optional fields are often present-but-blank in .env files.
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    @computed_field  # type: ignore[prop-decorator]
    @property
    def sqlalchemy_dsn(self) -> str:
        """Async SQLAlchemy DSN. Prefers DATABASE_URL, else composes from parts."""
        if self.DATABASE_URL is not None:
            return str(self.DATABASE_URL)
        dsn = PostgresDsn.build(
            scheme="postgresql+asyncpg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            path=self.POSTGRES_DB,
        )
        return str(dsn)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_production(self) -> bool:
        return Environment.production == self.ENVIRONMENT

    @property
    def external_auth_enabled(self) -> bool:
        return bool(self.IDENTITY_JWT_SECRET or self.IDENTITY_JWKS_URL)


@lru_cache
def get_settings() -> Settings:
    """Cached settings factory (parses .env once). Override in tests."""
    return Settings()
