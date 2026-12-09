"""Application settings loaded from environment variables and `.env`."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = BACKEND_ROOT.parent / "data"

CommaList = Annotated[list[str], NoDecode]


class Settings(BaseSettings):
    """Runtime configuration for the Event Sync Service."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Event Sync Service"
    app_version: str = "1.0.0"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    app_reload: bool = False
    log_level: str = "info"

    api_prefix: str = "/api"
    cors_origins: CommaList = Field(default_factory=list)
    default_page_size: int = Field(default=10, ge=1)
    max_page_size: int = Field(default=100, ge=1)

    crm_data_path: Path = DATA_ROOT / "crm_events.json"
    calendar_data_path: Path = DATA_ROOT / "calendar_events.json"

    source_timezone: str = "America/New_York"
    internal_email_domain: str = "firma.com"
    crm_date_formats: CommaList = Field(
        default_factory=lambda: ["%Y-%m-%d", "%m-%d/%Y", "%m/%d/%Y",
                                 "%m-%d-%Y", "%d.%m.%Y"]
    )
    crm_time_formats: CommaList = Field(
        default_factory=lambda: ["%H:%M", "%H:%M:%S", "%I:%M %p"]
    )

    match_threshold: float = 0.55
    match_time_window_minutes: int = 180
    weight_time: float = 0.35
    weight_client: float = 0.30
    weight_title: float = 0.15
    weight_owner: float = 0.10
    weight_location: float = 0.10
    company_match_score: float = 0.6

    duplicate_window_minutes: int = 60
    time_conflict_tolerance_minutes: int = 15
    location_similarity_threshold: float = 0.5

    calendar_priority_fields: CommaList = Field(
        default_factory=lambda: ["start_time", "end_time", "location",
                                 "attendees"]
    )
    virtual_location_keywords: CommaList = Field(
        default_factory=lambda: ["zoom", "teams", "virtual", "meet.google",
                                 "webex", "http"]
    )
    placeholder_client_names: CommaList = Field(
        default_factory=lambda: ["multiple", "various", "tbd", "n/a"]
    )

    @field_validator(
        "cors_origins",
        "crm_date_formats",
        "crm_time_formats",
        "calendar_priority_fields",
        "virtual_location_keywords",
        "placeholder_client_names",
        mode="before",
    )
    @classmethod
    def _split_comma_list(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("crm_data_path", "calendar_data_path")
    @classmethod
    def _resolve_path(cls, value: Path) -> Path:
        path = Path(value)
        return path if path.is_absolute() else (BACKEND_ROOT / path).resolve()


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings instance."""
    return Settings()
