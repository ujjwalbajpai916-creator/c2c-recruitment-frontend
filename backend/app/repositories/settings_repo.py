"""Repository for application settings, encrypted API secrets, and filter rules."""

from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.app_setting import AppSetting, FilterRule
from app.utils.crypto import decrypt_secret, encrypt_secret

DEFAULT_FILTER_RULES = [
    # Target Roles
    ("target_role", "Java Developer", "Core Java / Spring Boot C2C role"),
    ("target_role", "Python Developer", "Python / FastAPI / Django C2C role"),
    ("target_role", "Backend Developer", "Backend engineering C2C role"),
    ("target_role", "Full Stack Developer", "Full Stack C2C role"),
    ("target_role", "Data Scientist", "Data Science / ML C2C role"),
    ("target_role", "React Developer", "Frontend React C2C role"),
    # Target Locations
    ("target_location", "USA", "United States nationwide / remote"),
    ("target_location", "Remote", "Remote USA"),
    ("target_location", "Texas", "Texas"),
    ("target_location", "California", "California"),
    ("target_location", "New York", "New York"),
    ("target_location", "Dallas", "Dallas, TX"),
    ("target_location", "Chicago", "Chicago, IL"),
    # Exclusion Keywords
    ("exclusion_keyword", "Hotlist", "Bench sales hotlist broadcast"),
    ("exclusion_keyword", "Bench Marketing", "Bench marketing solicitation"),
    ("exclusion_keyword", "Available Consultants", "Consultant bench list"),
    ("exclusion_keyword", "W2 Only", "Excludes C2C"),
    ("exclusion_keyword", "No C2C", "Explicitly excludes C2C"),
    ("exclusion_keyword", "Full-time only", "Full-time W2 permanent role only"),
]


class SettingsRepository:
    """Manage AppSetting key-value pairs and FilterRule rows."""

    def __init__(self, db: Session):
        self.db = db

    def get(self, key: str, default: str = "") -> str:
        row = self.db.query(AppSetting).filter(AppSetting.key == key).first()
        if not row:
            return default
        if row.is_secret:
            return decrypt_secret(row.value)
        return row.value

    def get_bool(self, key: str, default: bool = False) -> bool:
        val = self.get(key, "")
        if val == "":
            return default
        return val.strip().lower() in {"1", "true", "yes", "on"}

    def get_int(self, key: str, default: int = 0) -> int:
        val = self.get(key, "")
        if val == "":
            return default
        try:
            return int(val)
        except ValueError:
            return default

    def set(self, key: str, value: str, is_secret: bool = False) -> AppSetting:
        stored = encrypt_secret(value) if (is_secret and value) else value
        row = self.db.query(AppSetting).filter(AppSetting.key == key).first()
        if row:
            row.value = stored
            row.is_secret = is_secret
        else:
            row = AppSetting(key=key, value=stored, is_secret=is_secret)
            self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def list_filter_rules(self, rule_type: Optional[str] = None, active_only: bool = False) -> List[FilterRule]:
        query = self.db.query(FilterRule)
        if rule_type:
            query = query.filter(FilterRule.rule_type == rule_type)
        if active_only:
            query = query.filter(FilterRule.is_active.is_(True))
        return query.order_by(FilterRule.rule_type, FilterRule.id).all()

    def ensure_default_filter_rules(self) -> None:
        if self.db.query(FilterRule).count() > 0:
            return
        for rule_type, pattern, description in DEFAULT_FILTER_RULES:
            self.db.add(
                FilterRule(
                    rule_type=rule_type,
                    pattern=pattern,
                    description=description,
                    is_active=True,
                )
            )
        self.db.commit()

    def get_grouped_active_rules(self) -> Dict[str, List[str]]:
        self.ensure_default_filter_rules()
        rules = self.list_filter_rules(active_only=True)
        grouped: Dict[str, List[str]] = {
            "target_role": [],
            "target_location": [],
            "exclusion_keyword": [],
        }
        for r in rules:
            grouped.setdefault(r.rule_type, []).append(r.pattern)
        return grouped
