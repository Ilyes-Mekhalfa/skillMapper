"""Typed application settings loaded from environment variables and the local dotenv file."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Application configuration; credentials are excluded from representations."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        env_ignore_empty=True,
        extra="ignore",
        hide_input_in_errors=True,
    )

    def __init__(self, **values: Any) -> None:
        """Avoid loading local credentials when an isolated test environment is active."""
        environment = values.get("APP_ENV", values.get("app_env", os.getenv("APP_ENV", "")))
        if str(environment).lower() == "test":
            values.setdefault("_env_file", None)
        super().__init__(**values)

    APP_ENV: Literal["development", "test", "production"] = "development"
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173"]
    )
    DATABASE_URL: str = Field(repr=False)
    DATABASE_URL_DIRECT: str | None = Field(default=None, repr=False)
    REDIS_URL: str = Field(default="redis://localhost:6379/0", repr=False)
    JWT_SECRET_KEY: SecretStr = Field(repr=False)
    JWT_ALGORITHM: Literal["HS256"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, gt=0)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, gt=0)
    REFRESH_COOKIE_NAME: str = "refresh_token"
    COOKIE_SECURE: bool = True
    COOKIE_DOMAIN: str | None = None
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_FAIL_OPEN: bool = True
    RATE_LIMIT_KEY_PREFIX: str = "skillmapper:rl"
    TRUSTED_PROXY_COUNT: int = Field(default=0, ge=0)
    RL_LOGIN_IP_PER_MINUTE: int = Field(default=5, gt=0)
    RL_LOGIN_EMAIL_PER_HOUR: int = Field(default=10, gt=0)
    RL_REFRESH_IP_PER_MINUTE: int = Field(default=30, gt=0)
    RL_LOGOUT_IP_PER_MINUTE: int = Field(default=30, gt=0)
    RL_ANALYSES_PER_MINUTE: int = Field(default=3, gt=0)
    RL_ANALYSES_PER_DAY: int = Field(default=20, gt=0)
    RL_USER_DEFAULT_PER_MINUTE: int = Field(default=60, gt=0)
    UPLOAD_DIR: str = "./storage/uploads"
    REPORT_DIR: str = "./storage/reports"
    MAX_UPLOAD_MB: int = 10
    MAX_PDF_PAGES: int = Field(default=30, gt=0)
    ANALYSIS_TIMEOUT_SECONDS: int = Field(default=300, gt=0)
    QUEUED_STALE_SECONDS: int = Field(default=120, gt=0)
    WATCHDOG_INTERVAL_SECONDS: int = Field(default=60, gt=0)
    USE_LEMMATIZATION: bool = False
    LOG_LEVEL: str = "INFO"
    DOCS_ENABLED: bool = True
    SCRAPING_TOS_CONFIRMED_SOURCES: Annotated[list[str], NoDecode] = Field(default_factory=list)
    SCRAPER_CONTACT: str = "not-configured"
    SCRAPER_DELAY_MIN_S: float = Field(default=2.0, ge=0)
    SCRAPER_DELAY_MAX_S: float = Field(default=5.0, ge=0)

    @field_validator("SCRAPING_TOS_CONFIRMED_SOURCES", mode="before")
    @classmethod
    def parse_confirmed_sources(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            return [item.strip().lower() for item in value.split(",") if item.strip()]
        if isinstance(value, list):
            return [str(item).strip().lower() for item in value if str(item).strip()]
        return []

    @model_validator(mode="after")
    def validate_scraper_delay(self) -> "Settings":
        if self.SCRAPER_DELAY_MAX_S < self.SCRAPER_DELAY_MIN_S:
            raise ValueError(
                "SCRAPER_DELAY_MAX_S must be greater than or equal " "to SCRAPER_DELAY_MIN_S."
            )
        return self

    @model_validator(mode="before")
    @classmethod
    def set_docs_default(cls, values: Any) -> Any:
        """Disable documentation by default in production."""
        if not isinstance(values, dict):
            return values
        environment = values.get("APP_ENV", values.get("app_env", "development"))
        docs_enabled = values.get("DOCS_ENABLED", values.get("docs_enabled"))
        if docs_enabled is None:
            values["DOCS_ENABLED"] = str(environment).lower() != "production"
        return values

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        """Accept comma-separated origins or an already-parsed list."""
        if isinstance(value, str):
            origins = [origin.strip() for origin in value.split(",") if origin.strip()]
        elif isinstance(value, list) and all(isinstance(origin, str) for origin in value):
            origins = [origin.strip() for origin in value if origin.strip()]
        else:
            raise ValueError("CORS_ORIGINS must be a comma-separated string or list of origins.")
        if "*" in origins:
            raise ValueError("CORS_ORIGINS must not contain a wildcard origin.")
        return origins

    @field_validator("DATABASE_URL", "DATABASE_URL_DIRECT", mode="before")
    @classmethod
    def normalize_postgresql_url(cls, value: Any) -> Any:
        """Adapt standard PostgreSQL URLs to the installed psycopg v3 driver."""
        if isinstance(value, str) and value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @field_validator("DATABASE_URL", "DATABASE_URL_DIRECT")
    @classmethod
    def validate_database_url(cls, value: str | None) -> str | None:
        """Require the synchronous psycopg v3 PostgreSQL URL scheme."""
        if value is not None and not value.startswith("postgresql+psycopg://"):
            raise ValueError("Database URLs must start with postgresql+psycopg://.")
        return value

    @model_validator(mode="after")
    def validate_jwt_secret(self) -> "Settings":
        """Require a sufficiently long signing key outside tests."""
        if self.APP_ENV != "test" and len(self.JWT_SECRET_KEY.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET_KEY must contain at least 32 characters.")
        if self.APP_ENV == "production" and not self.RATE_LIMIT_ENABLED:
            raise ValueError("RATE_LIMIT_ENABLED must be true in production.")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide validated settings instance."""
    return Settings()
