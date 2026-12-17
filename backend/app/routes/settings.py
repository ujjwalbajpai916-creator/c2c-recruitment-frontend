"""AI Settings, Application Settings, Filter Rules, Backups, Audit Logs, and Demo Seeder routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.service import AIService
from app.config import get_settings
from app.database import get_db
from app.integrations.authorized_sources import get_gmail_oauth_status
from app.models.ai_usage_log import AIUsageLog
from app.models.app_setting import FilterRule
from app.models.audit_log import AuditLog
from app.repositories.audit_repo import AuditRepository
from app.repositories.settings_repo import SettingsRepository
from app.schemas.common import MessageResponse
from app.schemas.settings import (
    AIProviderConfigResponse,
    AIProviderConfigUpdate,
    AIUsageLogResponse,
    AppSettingsResponse,
    AppSettingsUpdate,
    AuditLogResponse,
    FilterRuleCreate,
    FilterRuleResponse,
)
from app.services.backup_service import create_database_backup
from app.services.demo_service import clear_demo_dataset, seed_demo_dataset
from app.utils.crypto import mask_secret
from app.utils.security import AuthContext, get_current_auth, require_roles

router = APIRouter(prefix="/api/settings", tags=["Settings"])


class AITestRequest(BaseModel):
    provider: str
    model: Optional[str] = None


@router.get("/ai", response_model=AIProviderConfigResponse)
def get_ai_config(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    s = get_settings()
    repo = SettingsRepository(db)
    gem_key = repo.get("gemini_api_key", s.gemini_api_key)
    groq_key = repo.get("groq_api_key", s.groq_api_key)
    or_key = repo.get("openrouter_api_key", s.openrouter_api_key)

    return AIProviderConfigResponse(
        default_ai_provider=repo.get("default_ai_provider", s.default_ai_provider),
        gemini_model=repo.get("gemini_model", s.gemini_model),
        gemini_configured=bool(gem_key),
        gemini_key_masked=mask_secret(gem_key),
        groq_model=repo.get("groq_model", s.groq_model),
        groq_configured=bool(groq_key),
        groq_key_masked=mask_secret(groq_key),
        openrouter_model=repo.get("openrouter_model", s.openrouter_model),
        openrouter_configured=bool(or_key),
        openrouter_key_masked=mask_secret(or_key),
        ai_timeout_seconds=repo.get_int("ai_timeout_seconds", s.ai_timeout_seconds),
        ai_max_retries=repo.get_int("ai_max_retries", s.ai_max_retries),
        enable_ai_fallback=repo.get_bool("enable_ai_fallback", s.enable_ai_fallback),
        allow_mock_ai_when_unconfigured=repo.get_bool(
            "allow_mock_ai_when_unconfigured", s.allow_mock_ai_when_unconfigured
        ),
    )


@router.put("/ai", response_model=AIProviderConfigResponse)
def update_ai_config(
    payload: AIProviderConfigUpdate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin")),
):
    repo = SettingsRepository(db)
    data = payload.model_dump(exclude_unset=True)
    secret_keys = {"gemini_api_key", "groq_api_key", "openrouter_api_key"}

    for key, val in data.items():
        if key in secret_keys:
            # Skip updating if blank masked placeholder
            if val is not None and "..." not in str(val):
                repo.set(key, str(val).strip(), is_secret=True)
        elif isinstance(val, bool):
            repo.set(key, "true" if val else "false", is_secret=False)
        elif val is not None:
            repo.set(key, str(val), is_secret=False)

    AuditRepository(db).log(action="ai_config_updated", entity_type="settings", actor=auth.email)
    return get_ai_config(db=db, _auth=auth)


@router.post("/ai/test")
def test_ai_provider(
    payload: AITestRequest,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    try:
        resp = AIService(db).test_provider(payload.provider, model_override=payload.model)
        return {
            "success": True,
            "provider": resp.provider,
            "model": resp.model,
            "latency_ms": resp.latency_ms,
            "response": resp.parsed_json,
        }
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/ai/usage", response_model=List[AIUsageLogResponse])
def list_ai_usage_logs(
    limit: int = 50,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    return db.query(AIUsageLog).order_by(AIUsageLog.created_at.desc()).limit(limit).all()


@router.get("/app", response_model=AppSettingsResponse)
def get_app_settings(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    s = get_settings()
    repo = SettingsRepository(db)
    smtp_pwd = repo.get("smtp_password", s.smtp_password)
    imap_pwd = repo.get("imap_password", s.imap_password)
    return AppSettingsResponse(
        email_transport_mode=repo.get("email_transport_mode", s.email_transport_mode),
        sender_name=repo.get("sender_name", s.sender_name),
        sender_email=repo.get("sender_email", s.sender_email),
        smtp_host=repo.get("smtp_host", s.smtp_host),
        smtp_port=repo.get_int("smtp_port", s.smtp_port),
        smtp_username=repo.get("smtp_username", s.smtp_username),
        smtp_password_masked=mask_secret(smtp_pwd),
        smtp_use_tls=repo.get_bool("smtp_use_tls", s.smtp_use_tls),
        imap_host=repo.get("imap_host", s.imap_host),
        imap_port=repo.get_int("imap_port", s.imap_port),
        imap_username=repo.get("imap_username", s.imap_username),
        imap_password_masked=mask_secret(imap_pwd),
        imap_folder=repo.get("imap_folder", s.imap_folder),
        gmail_credentials_file=repo.get("gmail_credentials_file", s.gmail_credentials_file),
        gmail_token_file=repo.get("gmail_token_file", s.gmail_token_file),
        require_human_approval_before_send=repo.get_bool(
            "require_human_approval_before_send", s.require_human_approval_before_send
        ),
        daily_email_limit=repo.get_int("daily_email_limit", s.daily_email_limit),
        hourly_email_limit=repo.get_int("hourly_email_limit", s.hourly_email_limit),
        min_seconds_between_emails=repo.get_int("min_seconds_between_emails", s.min_seconds_between_emails),
        default_follow_up_days=repo.get_int("default_follow_up_days", s.default_follow_up_days),
        max_follow_ups_per_outreach=repo.get_int("max_follow_ups_per_outreach", s.max_follow_ups_per_outreach),
        auto_respect_opt_out=repo.get_bool("auto_respect_opt_out", s.auto_respect_opt_out),
        auth_enabled=repo.get_bool("auth_enabled", s.auth_enabled),
    )


@router.put("/app", response_model=AppSettingsResponse)
def update_app_settings(
    payload: AppSettingsUpdate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin")),
):
    repo = SettingsRepository(db)
    data = payload.model_dump(exclude_unset=True)
    secret_keys = {"smtp_password", "imap_password"}

    for key, val in data.items():
        if key in secret_keys:
            if val is not None and "..." not in str(val):
                repo.set(key, str(val), is_secret=True)
        elif isinstance(val, bool):
            repo.set(key, "true" if val else "false", is_secret=False)
        elif val is not None:
            repo.set(key, str(val), is_secret=False)

    AuditRepository(db).log(action="app_settings_updated", entity_type="settings", actor=auth.email)
    return get_app_settings(db=db, _auth=auth)


@router.get("/gmail-oauth-status")
def gmail_oauth_status(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    s = get_settings()
    repo = SettingsRepository(db)
    return get_gmail_oauth_status(
        credentials_file=repo.get("gmail_credentials_file", s.gmail_credentials_file),
        token_file=repo.get("gmail_token_file", s.gmail_token_file),
    )


@router.get("/filter-rules", response_model=List[FilterRuleResponse])
def list_filter_rules(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    repo = SettingsRepository(db)
    repo.ensure_default_filter_rules()
    return repo.list_filter_rules()


@router.post("/filter-rules", response_model=FilterRuleResponse, status_code=status.HTTP_201_CREATED)
def create_filter_rule(
    payload: FilterRuleCreate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    rule = FilterRule(
        rule_type=payload.rule_type,
        pattern=payload.pattern.strip(),
        is_active=payload.is_active,
        description=payload.description.strip(),
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    AuditRepository(db).log(action="filter_rule_created", entity_type="filter_rule", entity_id=rule.id, actor=auth.email)
    return rule


@router.patch("/filter-rules/{rule_id}/toggle", response_model=FilterRuleResponse)
def toggle_filter_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    rule = db.query(FilterRule).filter(FilterRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Filter rule not found")
    rule.is_active = not rule.is_active
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/filter-rules/{rule_id}", response_model=MessageResponse)
def delete_filter_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    rule = db.query(FilterRule).filter(FilterRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Filter rule not found")
    db.delete(rule)
    db.commit()
    return MessageResponse(message="Filter rule deleted")


@router.post("/backup")
def trigger_backup(
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin")),
):
    try:
        path = create_database_backup()
        AuditRepository(db).log(action="database_backup", entity_type="system", actor=auth.email, details={"path": str(path)})
        return {"message": "Database backup created", "file": path.name}
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/audit-logs", response_model=List[AuditLogResponse])
def list_audit_logs(
    limit: int = 100,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()


@router.post("/demo/seed")
def seed_demo(
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    return seed_demo_dataset(db, actor=auth.email)


@router.delete("/demo/clear")
def clear_demo(
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    return clear_demo_dataset(db, actor=auth.email)
