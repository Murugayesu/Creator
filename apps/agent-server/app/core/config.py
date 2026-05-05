"""
Creator Agent Server — Core Configuration.

Centralized configuration using Pydantic Settings.
All values are loaded from environment variables with sensible defaults.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env from project root (3 levels up from this file)
_PROJECT_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    """Application-wide configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=str(_PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─── Application ──────────────────────────────────────────────
    app_name: str = "Creator Agent Server"
    app_version: str = "0.1.0"
    debug: bool = False
    environment: Literal["development", "staging", "production"] = "development"

    # ─── Server ───────────────────────────────────────────────────
    agent_server_host: str = "0.0.0.0"
    agent_server_port: int = 8000

    # ─── Database ─────────────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://creator:creator_secret@localhost:5432/creator"

    # ─── Redis ────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ─── LiteLLM ──────────────────────────────────────────────────
    litellm_base_url: str = "http://localhost:4000"
    litellm_master_key: str = "sk-creator-litellm-master"
    default_model: str = "default/general"
    default_code_model: str = "default/code"

    # ─── Ollama ───────────────────────────────────────────────────
    ollama_base_url: str = "http://localhost:11434"

    # ─── LLM API Keys (optional) ─────────────────────────────────
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    google_api_key: str = ""
    mistral_api_key: str = ""

    # ─── Telegram ─────────────────────────────────────────────────
    telegram_bot_token: str = ""

    # ─── Discord ──────────────────────────────────────────────────
    discord_bot_token: str = ""

    # ─── GitHub ───────────────────────────────────────────────────
    github_token: str = ""

    # ─── Deployment Providers ─────────────────────────────────────
    vercel_token: str = ""
    netlify_token: str = ""

    # ─── Langfuse ─────────────────────────────────────────────────
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3000"

    # ─── Celery ───────────────────────────────────────────────────
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    @property
    def available_cloud_providers(self) -> list[str]:
        """Return list of cloud providers that have API keys configured."""
        providers = []
        if self.anthropic_api_key:
            providers.append("anthropic")
        if self.openai_api_key:
            providers.append("openai")
        if self.google_api_key:
            providers.append("google")
        if self.mistral_api_key:
            providers.append("mistral")
        return providers


@lru_cache
def get_settings() -> Settings:
    """Get cached application settings singleton."""
    return Settings()
