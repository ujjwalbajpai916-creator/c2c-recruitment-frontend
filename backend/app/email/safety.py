"""Sending safety checks: consent, suppression, opt-out detection, and rate limiting."""

from datetime import datetime, timedelta, timezone
import re
from typing import Tuple

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.follow_up import FollowUp
from app.models.outreach import Outreach
from app.models.recruiter import Recruiter
from app.repositories.settings_repo import SettingsRepository

OPT_OUT_PATTERNS = [
    r"\bunsubscribe\b",
    r"\bopt[\s-]?out\b",
    r"\bremove\s+me\b",
    r"\bstop\s+(?:emailing|contacting|sending)\b",
    r"\bdo\s+not\s+contact\b",
    r"\btake\s+me\s+off\b",
    r"\bnot\s+interested.*remove\b",
]


def detect_opt_out_intent(text: str) -> bool:
    """Detect whether a recruiter reply contains an opt-out or unsubscribe request."""
    lower = (text or "").lower()
    return any(re.search(pat, lower) for pat in OPT_OUT_PATTERNS)


def check_recruiter_eligible_for_contact(recruiter: Recruiter) -> Tuple[bool, str]:
    """Ensure recruiter has not opted out or been suppressed."""
    if recruiter.consent_status in {"opted_out", "suppressed"}:
        reason = recruiter.suppression_reason or f"Recruiter status is '{recruiter.consent_status}'"
        return False, reason
    return True, ""


def check_sending_rate_limits(db: Session) -> Tuple[bool, str]:
    """Enforce daily, hourly, and minimum interval sending limits."""
    settings = get_settings()
    repo = SettingsRepository(db)
    daily_limit = repo.get_int("daily_email_limit", settings.daily_email_limit)
    hourly_limit = repo.get_int("hourly_email_limit", settings.hourly_email_limit)
    min_gap_sec = repo.get_int("min_seconds_between_emails", settings.min_seconds_between_emails)

    now = datetime.now(timezone.utc)
    day_ago = now - timedelta(days=1)
    hour_ago = now - timedelta(hours=1)

    sent_outreach_day = (
        db.query(Outreach)
        .filter(Outreach.sent_at.isnot(None), Outreach.sent_at >= day_ago)
        .count()
    )
    sent_followup_day = (
        db.query(FollowUp)
        .filter(FollowUp.sent_at.isnot(None), FollowUp.sent_at >= day_ago)
        .count()
    )
    if (sent_outreach_day + sent_followup_day) >= daily_limit:
        return False, f"Daily sending limit reached ({daily_limit} emails/24h)"

    sent_outreach_hr = (
        db.query(Outreach)
        .filter(Outreach.sent_at.isnot(None), Outreach.sent_at >= hour_ago)
        .count()
    )
    sent_followup_hr = (
        db.query(FollowUp)
        .filter(FollowUp.sent_at.isnot(None), FollowUp.sent_at >= hour_ago)
        .count()
    )
    if (sent_outreach_hr + sent_followup_hr) >= hourly_limit:
        return False, f"Hourly sending limit reached ({hourly_limit} emails/hour)"

    if min_gap_sec > 0:
        latest_outreach = (
            db.query(Outreach.sent_at)
            .filter(Outreach.sent_at.isnot(None))
            .order_by(Outreach.sent_at.desc())
            .first()
        )
        latest_followup = (
            db.query(FollowUp.sent_at)
            .filter(FollowUp.sent_at.isnot(None))
            .order_by(FollowUp.sent_at.desc())
            .first()
        )
        candidates = []
        if latest_outreach and latest_outreach[0]:
            candidates.append(latest_outreach[0])
        if latest_followup and latest_followup[0]:
            candidates.append(latest_followup[0])
        if candidates:
            last_sent = max(candidates)
            if last_sent.tzinfo is None:
                last_sent = last_sent.replace(tzinfo=timezone.utc)
            elapsed = (now - last_sent).total_seconds()
            if elapsed < min_gap_sec:
                wait_s = int(min_gap_sec - elapsed) + 1
                return False, f"Rate limit cooldown active; please wait {wait_s}s before next send"

    return True, ""
