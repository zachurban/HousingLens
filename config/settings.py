from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # App
    app_name: str = "HousingLens"
    app_version: str = "0.1.0"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://housinglens:housinglens@localhost:5432/housinglens"
    database_url_sync: str = "postgresql://housinglens:housinglens@localhost:5432/housinglens"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # API Keys
    housinglens_api_key: str = "change-me-in-production"
    housingmind_webhook_secret: str = "change-me-in-production"

    # External APIs
    housingmind_api_url: str = "https://api.housingmind.org"
    housing_policy_monitor_api_url: str = "https://api.housing-policy-monitor.org"
    federal_register_api_url: str = "https://www.federalregister.gov/api/v1"

    # Privacy
    pii_redaction_enabled: bool = True

    # Logging
    log_level: str = "INFO"

    # Data Retention
    data_retention_days: int = 730

    # Friction scoring defaults
    friction_timeframe_months: int = 6
    consultant_hourly_rate: float = 250.0

    # Trend detection thresholds
    trend_std_deviation_threshold: float = 2.0
    trend_meeting_mention_threshold: int = 10
    trend_lookback_weeks: int = 8

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
