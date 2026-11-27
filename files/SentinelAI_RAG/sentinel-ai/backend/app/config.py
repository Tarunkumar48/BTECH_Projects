from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    DATABASE_URL: str = "sentinel.db"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    APP_NAME: str = "SentinelAI"
    VERSION: str = "1.0.0"
    DEBUG: bool = True


settings = Settings()
