from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bot_token: str
    admin_chat_id: int = 0
    admin_username: str = "Kseniya_ztr"
    database_url: str = "sqlite+aiosqlite:///./data/bot.db"
    storage_dir: Path = Path("./data/files")
    before_after_dir: Path = Path("./data/before_after")
    timezone: str = "Europe/Moscow"
    work_start_hour: int = Field(default=10, ge=0, le=23)
    work_end_hour: int = Field(default=21, ge=1, le=24)
    response_hours: int = Field(default=2, ge=1, le=24)
    retention_days: int = Field(default=30, ge=1, le=365)
    enable_before_after: bool = False
    privacy_url: str | None = None
    webhook_url: str | None = None
    webhook_secret: str | None = None
    cron_secret: str | None = None

    @field_validator("admin_username")
    @classmethod
    def clean_admin_username(cls, value: str) -> str:
        return value.strip().lstrip("@")

    @field_validator("privacy_url", "webhook_url", "webhook_secret", "cron_secret", mode="before")
    @classmethod
    def empty_string_to_none(cls, value: str | None) -> str | None:
        return value or None

    @field_validator("webhook_url")
    @classmethod
    def remove_trailing_slash(cls, value: str | None) -> str | None:
        return value.rstrip("/") if value else value


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
