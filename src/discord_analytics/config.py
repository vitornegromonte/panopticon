"""Configuration from environment variables and the .env file."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings. Names map to upper-case environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    discord_token: str = ""
    database_path: Path = Path("data/discord.sqlite3")
    rubric_path: Path = Path("rubric.json")
    static_dir: Path = Path("static")

    dashboard_host: str = "127.0.0.1"
    dashboard_port: int = 8000

    judge_base_url: str = "https://openrouter.ai/api/v1"
    judge_model: str = "openai/gpt-4o-mini"
    judge_api_key: str = ""
    judge_timeout: float = 180.0
    judge_max_tokens: int = 1500

    backfill_days: int = 90


def get_settings() -> Settings:
    """Read settings on each call. Tests can override dependencies instead."""
    return Settings()
