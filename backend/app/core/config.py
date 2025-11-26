"""Application configuration and settings"""
from functools import lru_cache
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Application
    app_name: str = "HedgeFlow Agent"
    app_version: str = "1.0.0"
    debug: bool = False
    environment: Literal["development", "staging", "production"] = "development"

    # API
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Database
    database_url: str = "sqlite+aiosqlite:///./hedgeflow.db"
    database_echo: bool = False

    # Redis Cache
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl: int = 300  # 5 minutes

    # External APIs
    coingecko_api_url: str = "https://api.coingecko.com/api/v3"
    defillama_api_url: str = "https://api.llama.fi"

    # Hedging Parameters
    default_hedge_phases: int = 4
    default_phase_allocation: float = 0.25
    min_delta_threshold: float = 0.05
    max_delta_threshold: float = 0.20

    # Monte Carlo
    default_sim_runs: int = 1000
    max_sim_runs: int = 5000

    # Security
    secret_key: str = "hedgeflow-dev-secret-key-change-in-production"
    access_token_expire_minutes: int = 60 * 24  # 24 hours

    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # seconds


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()
