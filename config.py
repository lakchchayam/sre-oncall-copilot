"""Application configuration."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_provider: Literal["openai", "anthropic", "mock"] = "mock"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-5-haiku-latest"

    auto_remediate_threshold: float = 0.85

    datadog_api_key: str = ""
    datadog_app_key: str = ""
    datadog_site: str = "datadoghq.com"
    prometheus_url: str = "http://localhost:9090"
    pagerduty_api_key: str = ""

    api_host: str = "0.0.0.0"
    api_port: int = 8080

    data_dir: str = "data"


@lru_cache
def get_settings() -> Settings:
    return Settings()
