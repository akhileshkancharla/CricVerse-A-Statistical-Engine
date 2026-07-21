from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/postgres"
    migration_database_url: str | None = None
    operator_token: str = "change-me"
    cors_origins: str = "http://localhost:5173"
    data_dir: Path = Path("data")
    api_prefix: str = "/api/v1"
    environment: str = "development"
    player_metadata_file: Path = Path("data/reference/sportsmonk-players.json")

    model_config = SettingsConfigDict(env_file=".env", env_prefix="CRICVERSE_", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def model_post_init(self, __context: object) -> None:
        if self.environment == "production" and self.operator_token in {"change-me", "replace-with-a-long-random-secret"}:
            raise ValueError("CRICVERSE_OPERATOR_TOKEN must be changed in production")

    @property
    def migration_url(self) -> str:
        return self.migration_database_url or self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
