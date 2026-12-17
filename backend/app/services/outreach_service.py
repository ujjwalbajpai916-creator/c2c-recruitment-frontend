"""Outreach campaign service: AI email drafting, human approval gate, and safe sending."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from typing import Optional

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
from app.models.candidate import Candidate
from app.models.job_post import JobPost
from app.models.outreach import Outreach
from app.models.recruiter import Recruiter
from app.models.resume import Resume
from app.repositories.audit_repo import AuditRepository
from app.repositories.settings_repo import SettingsRepository
from app.resume.matcher import calculate_skill_match


class OutreachService:
    """Manage personalized email generation, approval, and compliant dispatch."""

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

    def generate_draft(
        self,
        candidate_id: int,
        recruiter_id: int,
        job_post_id: Optional[int] = None,
        resume_id: Optional[int] = None,
        ai_provider: Optional[str] = None,
        ai_model: Optional[str] = None,
        tone: str = "professional",
        actor: str = "system",
    ) -> Outreach:
        """Generate or regenerate a personalized outreach email draft (never sends automatically)."""
        candidate = self.db.query(Candidate).filter(Candidate.id == candidate_id).first()
        if not candidate:
            raise ValueError(f"Candidate {candidate_id} not found")
        recruiter = self.db.query(Recruiter).filter(Recruiter.id == recruiter_id).first()
        if not recruiter:
            raise ValueError(f"Recruiter {recruiter_id} not found")

        eligible, reason = check_recruiter_eligible_for_contact(recruiter)
        if not eligible:
            raise ValueError(f"Recruiter cannot be contacted: {reason}")

        existing = (
            self.db.query(Outreach)
            .filter(Outreach.candidate_id == candidate_id, Outreach.recruiter_id == recruiter_id)
            .first()
        )
        if existing and existing.sent_at is not None:
            raise ValueError(
                f"Duplicate outreach prevented: candidate {candidate.full_name} already sent outreach to {recruiter.recruiter_email}"
            )

        job_post = self.db.query(JobPost).filter(JobPost.id == job_post_id).first() if job_post_id else None
        resume = self.db.query(Resume).filter(Resume.id == resume_id).first() if resume_id else None

        job_role = job_post.job_role if job_post else candidate.target_role
        jd_text = job_post.job_description if job_post else ""
        matched_skills = candidate.technical_skills or []
        if job_post and job_post.extracted_keywords:
            _, matched_skills, _, _ = calculate_skill_match(
                candidate_skills=candidate.technical_skills or [],
                resume_text="",
                jd_keywords=job_post.extracted_keywords,
            )

        sender_name = self.repo.get("sender_name", self.settings.sender_name)
        system_prompt = (
            "You are a senior C2C recruitment outreach specialist. Write a concise, natural, honest recruiter email. "
            "Include: 1. Personalized subject (e.g. '<Role> – C2C Opportunity – <Candidate Name>'), "
            "2. Professional greeting, 3. Short intro, 4. Truthful relevant technical experience, "
            "5. Job-specific value proposition, 6. Reference to attached resume, 7. Professional closing with an opt-out note. "
            "NEVER fabricate candidate skills, clients, or years of experience. "
            "Return JSON with keys: subject, body_text."
        )
        user_prompt = json.dumps(
            {
                "recruiter": {
                    "name": recruiter.recruiter_name,
                    "company": recruiter.company,
                },
                "candidate": {
                    "name": candidate.full_name,
                    "total_experience": candidate.total_experience,
                    "target_role": candidate.target_role,
                    "verified_skills": candidate.technical_skills,
                    "matched_skills": matched_skills,
                    "work_authorization": candidate.work_authorization,
                    "availability": candidate.availability,
                    "location": candidate.location,
                },
                "job": {
                    "role": job_role,
                    "location": job_post.location if job_post else "",
                    "description_excerpt": jd_text[:2000],
                },
                "sender_name": sender_name,
                "tone": tone,
            },
            indent=2,
        )

        ai_resp = self.ai_service.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            operation="email_generate",
            preferred_provider=ai_provider,
            model_override=ai_model,
            context={
                "recruiter_name": recruiter.recruiter_name,
                "recruiter_company": recruiter.company,
                "candidate_name": candidate.full_name,
                "job_role": job_role,
                "target_role": candidate.target_role,
                "total_experience": candidate.total_experience,
                "candidate_skills": candidate.technical_skills,
                "matched_skills": matched_skills,
                "work_authorization": candidate.work_authorization,
                "availability": candidate.availability,
                "sender_name": sender_name,
            },
        )
        subject = str(ai_resp.parsed_json.get("subject") or f"{job_role} – C2C Opportunity – {candidate.full_name}")
        body_text = str(ai_resp.parsed_json.get("body_text") or "")

        if existing:
            existing.job_post_id = job_post_id or existing.job_post_id
            existing.resume_id = resume.id if resume else existing.resume_id
            existing.subject = subject
            existing.body_text = body_text
            existing.status = "Draft"
            existing.approval_status = "pending"
            existing.approved_by = None
            existing.approved_at = None
            outreach = existing
        else:
            outreach = Outreach(
                candidate_id=candidate.id,
                recruiter_id=recruiter.id,
                job_post_id=job_post_id,
                resume_id=resume.id if resume else None,
                subject=subject,
                body_text=body_text,
                status="Draft",
                approval_status="pending",
            )
            self.db.add(outreach)

        self.db.commit()
        self.db.refresh(outreach)
        self.audit.log(
            action="outreach_draft_generated",
            entity_type="outreach",
            entity_id=outreach.id,
            actor=actor,
            details={"candidate_id": candidate_id, "recruiter_id": recruiter_id},
        )
        return outreach

    def approve_outreach(self, outreach_id: int, approved: bool, actor: str = "system", reason: Optional[str] = None) -> Outreach:
        outreach = self.db.query(Outreach).filter(Outreach.id == outreach_id).first()
        if not outreach:
            raise ValueError(f"Outreach {outreach_id} not found")
        if approved:
            outreach.approval_status = "approved"
            outreach.status = "Approved"
            outreach.approved_by = actor
            outreach.approved_at = datetime.now(timezone.utc)
        else:
            outreach.approval_status = "rejected"
            outreach.status = "Rejected"
            outreach.failure_reason = reason
        self.db.commit()
        self.db.refresh(outreach)

        self.audit.log(
            action="outreach_approved" if approved else "outreach_rejected",
            entity_type="outreach",
            entity_id=outreach.id,
            actor=actor,
            details={"reason": reason},
        )
        return outreach

    def send_outreach(self, outreach_id: int, actor: str = "system") -> Outreach:
        """Send an explicitly approved outreach email with PDF resume attachment and safety checks."""
        outreach = self.db.query(Outreach).filter(Outreach.id == outreach_id).first()
        if not outreach:
            raise ValueError(f"Outreach {outreach_id} not found")

        if outreach.sent_at is not None and outreach.delivery_status == "sent":
            raise ValueError("Outreach has already been sent; duplicate send blocked")

        require_approval = self.repo.get_bool(
            "require_human_approval_before_send",
            self.settings.require_human_approval_before_send,
        )
        if require_approval and outreach.approval_status != "approved":
            raise PermissionError("Human approval is required before sending any outreach email")

        recruiter = outreach.recruiter
        eligible, reason = check_recruiter_eligible_for_contact(recruiter)
        if not eligible:
            outreach.status = "Opted Out"
            self.db.commit()
            raise ValueError(f"Contact blocked: {reason}")

        # Check attached customized resume approval if linked
        attachment_path: Optional[Path] = None
        if outreach.resume:
            if outreach.resume.version_type == "customized" and outreach.resume.approval_status != "approved":
                raise PermissionError("Customized resume must be approved before attaching to outreach")
            if outreach.resume.pdf_path and Path(outreach.resume.pdf_path).exists():
                attachment_path = Path(outreach.resume.pdf_path)
            elif outreach.resume.docx_path and Path(outreach.resume.docx_path).exists():
                attachment_path = Path(outreach.resume.docx_path)

        ok_rate, rate_reason = check_sending_rate_limits(self.db)
        if not ok_rate:
            raise ValueError(rate_reason)

        sender_email = self.repo.get("sender_email", self.settings.sender_email) or self.repo.get(
            "smtp_username", self.settings.smtp_username
        ) or "outreach@c2crecruit.local"
        sender_name = self.repo.get("sender_name", self.settings.sender_name)

        payload = EmailSendPayload(
            to_email=recruiter.recruiter_email,
            to_name=recruiter.recruiter_name,
            from_email=sender_email,
            from_name=sender_name,
            subject=outreach.subject,
            body_text=outreach.body_text,
            body_html=outreach.body_html,
            attachment_path=attachment_path,
        )

        transport = self._get_transport()
        try:
            result = transport.send(payload)
            now = datetime.now(timezone.utc)
            followup_days = self.repo.get_int("default_follow_up_days", self.settings.default_follow_up_days)
            outreach.message_id = result.message_id
            outreach.thread_id = result.thread_id
            outreach.sent_at = now
            outreach.delivery_status = "sent"
            outreach.status = "Sent"
            outreach.failure_reason = None
            outreach.next_follow_up_at = now + timedelta(days=followup_days)
            self.db.commit()
            self.db.refresh(outreach)

            self.audit.log(
                action="outreach_sent",
                entity_type="outreach",
                entity_id=outreach.id,
                actor=actor,
                details={
                    "to": recruiter.recruiter_email,
                    "message_id": result.message_id,
                    "transport": result.transport,
                },
            )
            return outreach
        except Exception as exc:
            outreach.status = "Failed"
            outreach.delivery_status = "failed"
            outreach.retry_count += 1
            outreach.failure_reason = str(exc)
            self.db.commit()
            self.db.refresh(outreach)

            self.audit.log(
                action="outreach_send_failed",
                entity_type="outreach",
                entity_id=outreach.id,
                actor=actor,
                details={"error": str(exc)},
            )
            raise
