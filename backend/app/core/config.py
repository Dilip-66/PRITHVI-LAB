
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def parse_cors_origins(value: str) -> list[str]:
    """Split a comma-separated origin list into browser-sendable origins.

    Browsers always send the Origin header without a trailing slash, so
    normalize stray whitespace, quotes and trailing slashes here instead of
    letting an exact-match CORS check silently reject every request.
    """

    origins: list[str] = []

    for raw in value.split(","):
        origin = raw.strip().strip("\"'").strip().rstrip("/")
        if origin:
            origins.append(origin)

    return origins


class Settings(BaseSettings):
    APP_NAME: str = "PRITHVI LAB API"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"

    API_V1_PREFIX: str = "/api/v1"

    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # Server-side PostgreSQL connection string.
    # Never expose this value to frontend code or logs.
    DATABASE_URL: str = Field(default="", repr=False)

    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = Field(default="", repr=False)
    JOIN_CODE_PEPPER: str = Field(default="", repr=False)

    # Development-only authentication bypass. Never honored when
    # ENVIRONMENT == "production". Leave empty to disable. When both are
    # set in a non-production environment, presenting DEV_AUTH_TOKEN as a
    # bearer token resolves DEV_AUTH_ACTOR_ID directly, allowing the full
    # feature to be exercised without a Supabase project.
    DEV_AUTH_TOKEN: str = Field(default="", repr=False)
    DEV_AUTH_ACTOR_ID: str = ""
    # Optional: a second, student-typed dev token for exercising the
    # account-based portal path without a mailbox. Non-production only.
    DEV_AUTH_STUDENT_TOKEN: str = Field(default="", repr=False)
    DEV_AUTH_STUDENT_ACTOR_ID: str = ""
    # Optional: a third, hub-operator dev token for exercising the
    # equipment hub workspace without a mailbox. Non-production only.
    DEV_AUTH_HUB_TOKEN: str = Field(default="", repr=False)
    DEV_AUTH_HUB_ACTOR_ID: str = ""

    # Comma-separated list of browser origins allowed to call the API.
    CORS_ORIGINS: str = (
        "http://localhost:3000,http://localhost:3111,"
        "http://127.0.0.1:3000,http://127.0.0.1:3111"
    )

    @property
    def cors_origins(self) -> list[str]:
        """Browser origins allowed to call the API, normalized."""

        return parse_cors_origins(self.CORS_ORIGINS)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
