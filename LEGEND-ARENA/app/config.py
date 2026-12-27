from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    BOT_TOKEN: str = "DEV_BOT_TOKEN"
    WEBAPP_URL: str = "https://localhost:8000"
    DATABASE_URL: str = "sqlite+aiosqlite:///./legend_arena.db"
    ALLOW_DEV_AUTH: bool = False
    INIT_DATA_MAX_AGE_SECONDS: int = 86400
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
