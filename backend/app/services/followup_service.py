"""Follow-up eligibility, contextual AI drafting, threading, and controlled dispatch."""

from datetime import datetime, timedelta, timezone
import json
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.ai.service import AIService
from app.config import get_settings
from app.email.safety import check_recruiter_eligible_for_contact, check_sending_rate_limits
from app.email.transport import (
    BaseEmailTransport,
    EmailSendPayload,
    GmailOAuthSender,
    MockEmailTransport,
    SMTPSender,
)
from app.models.follow_up import FollowUp
from app.models.outreach import Outreach
from app.repositories.audit_repo import AuditRepository
from app.repositories.settings_repo import SettingsRepository


class FollowUpService:
    """Manage threaded follow-ups with strict eligibility and approval controls."""

    def __init__(self, db: Session, transport_override: Optional[BaseEmailTransport] = None):
        self.db = db
        self.settings = get_settings()
        self.repo = SettingsRepository(db)
        self.ai_service = AIService(db)
        self.audit = AuditRepository(db)
        self.transport_override = transport_override

    def _get_transport(self) -> BaseEmailTransport:
        if self.transport_override is not None:
            return self.transport_override
        mode = self.repo.get("email_transport_mode", self.settings.email_transport_mode).lower()
        if mode == "gmail_oauth":
            return GmailOAuthSender(
                credentials_file=self.repo.get("gmail_credentials_file", self.settings.gmail_credentials_file),
                token_file=self.repo.get("gmail_token_file", self.settings.gmail_token_file),
            )
        if mode == "mock":
            return MockEmailTransport()
        return SMTPSender(
            host=self.repo.get("smtp_host", self.settings.smtp_host),
            port=self.repo.get_int("smtp_port", self.settings.smtp_port),
            username=self.repo.get("smtp_username", self.settings.smtp_username),
            password=self.repo.get("smtp_password", self.settings.smtp_password),
            use_tls=self.repo.get_bool("smtp_use_tls", self.settings.smtp_use_tls),
        )

    def check_eligibility(self, outreach: Outreach, ignore_timer: bool = False) -> Tuple[bool, str]:
        """Verify all follow-up eligibility criteria for an outreach thread."""
        if outreach.sent_at is None or outreach.delivery_status != "sent":
            return False, "Original outreach email has not been sent successfully"
        if outreach.reply_detected_at is not None or outreach.status == "Replied":
            return False, "Recruiter has already replied"
        eligible, reason = check_recruiter_eligible_for_contact(outreach.recruiter)
        if not eligible:
            return False, reason
        max_fu = self.repo.get_int("max_follow_ups_per_outreach", self.settings.max_follow_ups_per_outreach)
        if outreach.follow_up_count >= max_fu:
            return False, f"Maximum follow-up limit ({max_fu}) reached"

        active_pending = (
            self.db.query(FollowUp)
            .filter(FollowUp.outreach_id == outreach.id, FollowUp.status.in_(["pending", "approved"]))
            .first()
        )
        if active_pending:
            return False, "A pending or approved follow-up already exists for this outreach"

        if not ignore_timer and outreach.next_follow_up_at:
            now = datetime.now(timezone.utc)
            next_at = outreach.next_follow_up_at
            if next_at.tzinfo is None:
                next_at = next_at.replace(tzinfo=timezone.utc)
            if now < next_at:
                return False, f"Follow-up not yet due (scheduled for {next_at.date().isoformat()})"

        return True, ""

    def list_eligible_outreaches(self) -> List[Outreach]:
        """Find sent outreaches whose follow-up interval has elapsed and remain eligible."""
        candidates = (
            self.db.query(Outreach)
            .filter(
                Outreach.delivery_status == "sent",
                Outreach.reply_detected_at.is_(None),
                Outreach.status.in_(["Sent", "Follow-up Due"]),
            )
            .all()
        )
        eligible: List[Outreach] = []
        for o in candidates:
            ok, _ = self.check_eligibility(o, ignore_timer=False)
            if ok:
                if o.status == "Sent":
                    o.status = "Follow-up Due"
                eligible.append(o)
        self.db.commit()
        return eligible

    def create_followup_draft(
        self,
        outreach_id: int,
        interval_days: Optional[int] = None,
        ai_provider: Optional[str] = None,
        ai_model: Optional[str] = None,
        actor: str = "system",
        force_schedule_now: bool = True,
    ) -> FollowUp:
        """Generate a contextual threaded follow-up draft for an eligible outreach."""
        outreach = self.db.query(Outreach).filter(Outreach.id == outreach_id).first()
        if not outreach:
            raise ValueError(f"Outreach {outreach_id} not found")

        ok, reason = self.check_eligibility(outreach, ignore_timer=force_schedule_now)
        if not ok:
            raise ValueError(reason)

        seq = outreach.follow_up_count + 1
        days = interval_days or self.repo.get_int("default_follow_up_days", self.settings.default_follow_up_days)
        scheduled_at = (
            datetime.now(timezone.utc)
            if force_schedule_now
            else (outreach.sent_at or datetime.now(timezone.utc)) + timedelta(days=days)
        )

        sender_name = self.repo.get("sender_name", self.settings.sender_name)
        job_role = outreach.job_post.job_role if outreach.job_post else outreach.candidate.target_role
        system_prompt = (
            "Write a polite, concise C2C recruitment follow-up email staying strictly consistent with the original outreach. "
            "Keep it under 120 words. Return JSON with keys: subject, body_text."
        )
        user_prompt = json.dumps(
            {
                "recruiter_name": outreach.recruiter.recruiter_name,
                "candidate_name": outreach.candidate.full_name,
                "job_role": job_role,
                "original_subject": outreach.subject,
                "original_body_excerpt": outreach.body_text[:1000],
                "sequence_number": seq,
                "sender_name": sender_name,
            },
            indent=2,
        )

        ai_resp = self.ai_service.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            operation="followup_generate",
            preferred_provider=ai_provider,
            model_override=ai_model,
            context={
                "recruiter_name": outreach.recruiter.recruiter_name,
                "candidate_name": outreach.candidate.full_name,
                "job_role": job_role,
                "original_subject": outreach.subject,
                "sequence_number": seq,
                "sender_name": sender_name,
            },
        )
        default_subj = (
            outreach.subject if outreach.subject.lower().startswith("re:") else f"Re: {outreach.subject}"
        )
        subject = str(ai_resp.parsed_json.get("subject") or default_subj)
        body_text = str(ai_resp.parsed_json.get("body_text") or "")

        # Build RFC 5322 References chain
        prev_ids = [outreach.message_id] if outreach.message_id else []
        sent_fus = (
            self.db.query(FollowUp)
            .filter(FollowUp.outreach_id == outreach.id, FollowUp.message_id.isnot(None))
            .order_by(FollowUp.sequence_number.asc())
            .all()
        )
        for pfu in sent_fus:
            if pfu.message_id:
                prev_ids.append(pfu.message_id)
        in_reply_to = prev_ids[-1] if prev_ids else None
        references_header = " ".join(prev_ids) if prev_ids else None

        fu = FollowUp(
            outreach_id=outreach.id,
            sequence_number=seq,
            scheduled_at=scheduled_at,
            status="pending",
            subject=subject,
            body_text=body_text,
            in_reply_to=in_reply_to,
            references_header=references_header,
        )
        self.db.add(fu)
        self.db.commit()
        self.db.refresh(fu)

        self.audit.log(
            action="followup_created",
            entity_type="follow_up",
            entity_id=fu.id,
            actor=actor,
            details={"outreach_id": outreach.id, "sequence_number": seq},
        )
        return fu

    def approve_followup(self, followup_id: int, actor: str = "system") -> FollowUp:
        fu = self.db.query(FollowUp).filter(FollowUp.id == followup_id).first()
        if not fu:
            raise ValueError(f"FollowUp {followup_id} not found")
        if fu.status in {"sent", "cancelled"}:
            raise ValueError(f"Cannot approve follow-up in status '{fu.status}'")
        fu.status = "approved"
        fu.approved_by = actor
        fu.approved_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(fu)
        self.audit.log(action="followup_approved", entity_type="follow_up", entity_id=fu.id, actor=actor)
        return fu

    def cancel_followup(self, followup_id: int, actor: str = "system") -> FollowUp:
        fu = self.db.query(FollowUp).filter(FollowUp.id == followup_id).first()
        if not fu:
            raise ValueError(f"FollowUp {followup_id} not found")
        if fu.status == "sent":
            raise ValueError("Cannot cancel a follow-up that was already sent")
        fu.status = "cancelled"
        self.db.commit()
        self.db.refresh(fu)
        self.audit.log(action="followup_cancelled", entity_type="follow_up", entity_id=fu.id, actor=actor)
        return fu

    def send_followup(self, followup_id: int, actor: str = "system") -> FollowUp:
        fu = self.db.query(FollowUp).filter(FollowUp.id == followup_id).first()
        if not fu:
            raise ValueError(f"FollowUp {followup_id} not found")
        if fu.status == "sent":
            raise ValueError("Follow-up already sent")

        require_approval = self.repo.get_bool(
            "require_human_approval_before_send",
            self.settings.require_human_approval_before_send,
        )
        if require_approval and fu.status != "approved":
            raise PermissionError("Human approval is required before sending follow-up")

        outreach = fu.outreach
        if outreach.reply_detected_at is not None or outreach.status == "Replied":
            fu.status = "skipped"
            self.db.commit()
            raise ValueError("Recruiter already replied; follow-up skipped")

        eligible, reason = check_recruiter_eligible_for_contact(outreach.recruiter)
        if not eligible:
            fu.status = "cancelled"
            self.db.commit()
            raise ValueError(f"Recruiter opted out or suppressed: {reason}")

        max_fu = self.repo.get_int("max_follow_ups_per_outreach", self.settings.max_follow_ups_per_outreach)
        if outreach.follow_up_count >= max_fu:
            fu.status = "cancelled"
            self.db.commit()
            raise ValueError(f"Maximum follow-up limit ({max_fu}) reached")

        ok_rate, rate_reason = check_sending_rate_limits(self.db)
        if not ok_rate:
            raise ValueError(rate_reason)

        sender_email = self.repo.get("sender_email", self.settings.sender_email) or self.repo.get(
            "smtp_username", self.settings.smtp_username
        ) or "outreach@c2crecruit.local"
        sender_name = self.repo.get("sender_name", self.settings.sender_name)

        payload = EmailSendPayload(
            to_email=outreach.recruiter.recruiter_email,
            to_name=outreach.recruiter.recruiter_name,
            from_email=sender_email,
            from_name=sender_name,
            subject=fu.subject,
            body_text=fu.body_text,
            in_reply_to=fu.in_reply_to,
            references=fu.references_header,
        )

        transport = self._get_transport()
        try:
            result = transport.send(payload)
            now = datetime.now(timezone.utc)
            days = self.repo.get_int("default_follow_up_days", self.settings.default_follow_up_days)
            fu.message_id = result.message_id
            fu.status = "sent"
            fu.sent_at = now
            fu.failure_reason = None

            outreach.follow_up_count += 1
            outreach.status = "Sent"
            outreach.next_follow_up_at = now + timedelta(days=days)
            self.db.commit()
            self.db.refresh(fu)

            self.audit.log(
                action="followup_sent",
                entity_type="follow_up",
                entity_id=fu.id,
                actor=actor,
                details={"outreach_id": outreach.id, "message_id": result.message_id},
            )
            return fu
        except Exception as exc:
            fu.status = "failed"
            fu.failure_reason = str(exc)
            self.db.commit()
            self.db.refresh(fu)
            raise
