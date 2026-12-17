"""AI provider settings, application settings, and filter rules schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class AIProviderConfigUpdate(BaseModel):
    default_ai_provider: Optional[str] = None
    gemini_api_key: Optional[str] = None
    gemini_model: Optional[str] = None
    groq_api_key: Optional[str] = None
    groq_model: Optional[str] = None
    openrouter_api_key: Optional[str] = None
    openrouter_model: Optional[str] = None
    ai_timeout_seconds: Optional[int] = Field(default=None, ge=5, le=180)
    ai_max_retries: Optional[int] = Field(default=None, ge=0, le=5)
    enable_ai_fallback: Optional[bool] = None
    allow_mock_ai_when_unconfigured: Optional[bool] = None


class AIProviderConfigResponse(BaseModel):
    default_ai_provider: str
    gemini_model: str
    gemini_configured: bool
    gemini_key_masked: str
    groq_model: str
    groq_configured: bool
    groq_key_masked: str
    openrouter_model: str
    openrouter_configured: bool
    openrouter_key_masked: str
    ai_timeout_seconds: int
    ai_max_retries: int
    enable_ai_fallback: bool
    allow_mock_ai_when_unconfigured: bool


class AppSettingsUpdate(BaseModel):
    email_transport_mode: Optional[str] = None
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = Field(default=None, ge=1, le=65535)
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_use_tls: Optional[bool] = None
    imap_host: Optional[str] = None
    imap_port: Optional[int] = Field(default=None, ge=1, le=65535)
    imap_username: Optional[str] = None
    imap_password: Optional[str] = None
    imap_folder: Optional[str] = None
    gmail_credentials_file: Optional[str] = None
    gmail_token_file: Optional[str] = None
    require_human_approval_before_send: Optional[bool] = None
    daily_email_limit: Optional[int] = Field(default=None, ge=1, le=500)
    hourly_email_limit: Optional[int] = Field(default=None, ge=1, le=100)
    min_seconds_between_emails: Optional[int] = Field(default=None, ge=0, le=3600)
    default_follow_up_days: Optional[int] = Field(default=None, ge=1, le=90)
    max_follow_ups_per_outreach: Optional[int] = Field(default=None, ge=0, le=5)
    auto_respect_opt_out: Optional[bool] = None
    auth_enabled: Optional[bool] = None


class AppSettingsResponse(BaseModel):
    email_transport_mode: str
    sender_name: str
    sender_email: str
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password_masked: str
    smtp_use_tls: bool
    imap_host: str
    imap_port: int
    imap_username: str
    imap_password_masked: str
    imap_folder: str
    gmail_credentials_file: str
    gmail_token_file: str
    require_human_approval_before_send: bool
    daily_email_limit: int
    hourly_email_limit: int
    min_seconds_between_emails: int
    default_follow_up_days: int
    max_follow_ups_per_outreach: int
    auto_respect_opt_out: bool
    auth_enabled: bool


class FilterRuleCreate(BaseModel):
    rule_type: str = Field(pattern="^(target_role|target_location|exclusion_keyword)$")
    pattern: str = Field(min_length=1, max_length=200)
    is_active: bool = True
    description: str = ""


class FilterRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rule_type: str
    pattern: str
    is_active: bool
    description: str
    created_at: datetime


class AIUsageLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    provider: str
    model: str
    operation: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: int
    success: bool
    error_message: Optional[str]
    created_at: datetime


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor: str
    action: str
    entity_type: str
    entity_id: Optional[str]
    details: dict
    created_at: datetime
