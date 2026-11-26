"""
Configuration management for CinePilot AI Backend.
Supports loading from environment variables with sensible defaults.
"""

from typing import List, Optional
import os


class Settings:
    """Application settings and configuration."""

    # Project Info
    PROJECT_NAME: str = "CinePilot AI"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"

    # Server
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "true").lower() in ("true", "1", "yes")

    # CORS
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "*"
    ]

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite+aiosqlite:///./cinepilot.db"
    )

    # AI / LLM Configuration
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY", "")
    DEFAULT_LLM_MODEL: str = os.getenv("DEFAULT_LLM_MODEL", "gemini-1.5-pro")
    FALLBACK_LLM_MODEL: str = os.getenv("FALLBACK_LLM_MODEL", "gemini-1.5-flash")
    USE_SYNTHETIC_LLM_FALLBACK: bool = os.getenv("USE_SYNTHETIC_LLM_FALLBACK", "true").lower() in ("true", "1")

    # Providers
    DEFAULT_CITY: str = os.getenv("DEFAULT_CITY", "Bangalore")
    BOOKMYSHOW_ENABLED: bool = os.getenv("BOOKMYSHOW_ENABLED", "true").lower() in ("true", "1")
    DISTRICT_ENABLED: bool = os.getenv("DISTRICT_ENABLED", "true").lower() in ("true", "1")
    SIMULATOR_ENABLED: bool = os.getenv("SIMULATOR_ENABLED", "true").lower() in ("true", "1")

    # Safety & Limits
    DEFAULT_SEAT_LOCK_MINUTES: int = int(os.getenv("SEAT_LOCK_MINUTES", "10"))
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    WATCHER_POLL_INTERVAL_SECONDS: int = int(os.getenv("WATCHER_POLL_INTERVAL_SECONDS", "30"))


settings = Settings()
