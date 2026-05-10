"""Application configuration and logging setup."""
from __future__ import annotations

import logging
import os
import sys

from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


def setup_logging() -> logging.Logger:
    """Configure application-wide console logging."""
    log_format = "%(asctime)s | %(levelname)-8s | %(name)-28s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        datefmt=date_format,
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    for logger_name in (
        "httpx",
        "httpcore",
        "openai",
        "urllib3",
        "selenium",
        "WDM",
    ):
        logging.getLogger(logger_name).setLevel(logging.WARNING)

    return logging.getLogger("competitor_monitor")


logger = setup_logging()


def _parse_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables."""

    proxy_api_key: str = os.getenv("PROXY_API_KEY", "")
    proxy_api_base_url: str = os.getenv(
        "PROXY_API_BASE_URL",
        "https://api.proxyapi.ru/openai/v1",
    )
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_vision_model: str = os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini")
    openai_timeout: float = float(os.getenv("OPENAI_TIMEOUT", "60"))
    openai_max_retries: int = int(os.getenv("OPENAI_MAX_RETRIES", "1"))

    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))

    history_file: str = os.getenv("HISTORY_FILE", "history.json")
    max_history_items: int = int(os.getenv("MAX_HISTORY_ITEMS", "10"))

    parser_timeout: int = int(os.getenv("PARSER_TIMEOUT", "20"))
    parser_user_agent: str = os.getenv(
        "PARSER_USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    )
    competitor_urls: list[str] = _parse_csv(
        os.getenv(
            "COMPETITOR_URLS",
            "https://www.behance.net,https://dribbble.com,https://www.awwwards.com",
        )
    )

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
