from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Customer Pipeline Service"
    log_level: str = "INFO"
    database_url: str = "postgresql://postgres:password@localhost:5432/customer_db"
    mock_server_url: str = "http://mock-server:5000"
    source_page_size: int = Field(default=100, ge=1)
    request_timeout_seconds: int = Field(default=15, ge=1)
    db_wait_max_retries: int = Field(default=20, ge=1)
    db_wait_delay_seconds: int = Field(default=2, ge=1)

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
