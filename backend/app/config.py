"""Application configuration via environment variables and secure defaults."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Centralized configuration loaded from environment and .env."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_name: str = "C2C Recruitment & Outreach Automation"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "dev-secret-key-change-in-production-32bytes"
    auth_enabled: bool = False
    admin_email: str = "admin@c2crecruit.local"
    admin_password: str = "ChangeMe123!"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'c2c_recruitment.db').as_posix()}"

    # Storage
    storage_dir: str = str(PROJECT_ROOT / "storage")

    # AI Providers
    default_ai_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    openrouter_api_key: str = ""
    openrouter_model: str = "google/gemini-2.5-flash"
    ai_timeout_seconds: int = 45
    ai_max_retries: int = 2
    enable_ai_fallback: bool = True
    allow_mock_ai_when_unconfigured: bool = True

    # Email / Gmail / SMTP / IMAP
    email_transport_mode: str = "smtp"  # gmail_oauth | smtp | mock
    sender_name: str = "Recruitment Operations"
    sender_email: str = ""
    gmail_credentials_file: str = ""
    gmail_token_file: str = ""
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    imap_host: str = "imap.gmail.com"
    imap_port: int = 993
    imap_username: str = ""
    imap_password: str = ""
    imap_folder: str = "INBOX"

    # Compliance & Sending Limits
    require_human_approval_before_send: bool = True
    daily_email_limit: int = Field(default=40, ge=1, le=500)
    hourly_email_limit: int = Field(default=10, ge=1, le=100)
    min_seconds_between_emails: int = Field(default=15, ge=0, le=3600)
    default_follow_up_days: int = Field(default=7, ge=1, le=90)
    max_follow_ups_per_outreach: int = Field(default=2, ge=0, le=5)
    auto_respect_opt_out: bool = True

    # Uploads
    max_upload_size_mb: int = Field(default=10, ge=1, le=50)

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def storage_path(self) -> Path:
        p = Path(self.storage_dir)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        return p

    @property
    def resumes_dir(self) -> Path:
        p = self.storage_path / "resumes"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def customized_resumes_dir(self) -> Path:
        p = self.storage_path / "customized_resumes"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def reports_dir(self) -> Path:
        p = self.storage_path / "reports"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def backups_dir(self) -> Path:
        p = self.storage_path / "backups"
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache()
def get_settings() -> Settings:
    return Settings()
