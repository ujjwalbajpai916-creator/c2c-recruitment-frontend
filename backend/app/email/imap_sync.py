"""IMAP reply detection and outreach thread matching service."""

from dataclasses import dataclass
from datetime import datetime, timezone
from email import message_from_bytes
from email.header import decode_header
from email.utils import parseaddr, parsedate_to_datetime
import imaplib
from typing import List, Optional

from sqlalchemy.orm import Session

from app.config import get_settings
from app.email.safety import detect_opt_out_intent
from app.models.email_reply import EmailReply
from app.models.follow_up import FollowUp
from app.models.outreach import Outreach
from app.models.recruiter import Recruiter
from app.repositories.audit_repo import AuditRepository
from app.repositories.settings_repo import SettingsRepository
from app.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class IncomingEmailRecord:
    message_id: str
    in_reply_to: Optional[str]
    references: Optional[str]
    sender_email: str
    subject: str
    body_text: str
    received_at: datetime


def _decode_mime_header(raw_val: str | None) -> str:
    if not raw_val:
        return ""
    decoded_parts = []
    for part, encoding in decode_header(raw_val):
        if isinstance(part, bytes):
            decoded_parts.append(part.decode(encoding or "utf-8", errors="replace"))
        else:
            decoded_parts.append(str(part))
    return "".join(decoded_parts).strip()


def _extract_body_text(msg) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition") or "")
            if ctype == "text/plain" and "attachment" not in disp:
                payload = part.get_payload(decode=True) or b""
                charset = part.get_content_charset() or "utf-8"
                return payload.decode(charset, errors="replace").strip()
        return ""
    payload = msg.get_payload(decode=True) or b""
    charset = msg.get_content_charset() or "utf-8"
    return payload.decode(charset, errors="replace").strip()


class IMAPReplySync:
    """Connect securely to Gmail/IMAP, match replies to Outreach threads, and update statuses."""

    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        self.repo = SettingsRepository(db)
        self.audit = AuditRepository(db)

    def fetch_recent_imap_messages(self, limit: int = 50) -> List[IncomingEmailRecord]:
        host = self.repo.get("imap_host", self.settings.imap_host)
        port = self.repo.get_int("imap_port", self.settings.imap_port)
        username = self.repo.get("imap_username", self.settings.imap_username)
        password = self.repo.get("imap_password", self.settings.imap_password)
        folder = self.repo.get("imap_folder", self.settings.imap_folder) or "INBOX"

        if not username or not password:
            raise ValueError("IMAP username and password are not configured")

        records: List[IncomingEmailRecord] = []
        with imaplib.IMAP4_SSL(host, port) as client:
            client.login(username, password)
            client.select(folder)
            status_code, data = client.search(None, "ALL")
            if status_code != "OK" or not data or not data[0]:
                return []
            msg_ids = data[0].split()[-limit:]
            for mid in reversed(msg_ids):
                res, msg_data = client.fetch(mid, "(RFC822)")
                if res != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                    continue
                raw_bytes = msg_data[0][1]
                msg = message_from_bytes(raw_bytes)
                message_id = (msg.get("Message-ID") or "").strip()
                if not message_id:
                    continue
                _, sender_addr = parseaddr(msg.get("From") or "")
                date_raw = msg.get("Date")
                try:
                    received_at = parsedate_to_datetime(date_raw) if date_raw else datetime.now(timezone.utc)
                    if received_at.tzinfo is None:
                        received_at = received_at.replace(tzinfo=timezone.utc)
                except Exception:
                    received_at = datetime.now(timezone.utc)

                records.append(
                    IncomingEmailRecord(
                        message_id=message_id,
                        in_reply_to=(msg.get("In-Reply-To") or "").strip() or None,
                        references=(msg.get("References") or "").strip() or None,
                        sender_email=sender_addr.lower(),
                        subject=_decode_mime_header(msg.get("Subject")),
                        body_text=_extract_body_text(msg),
                        received_at=received_at,
                    )
                )
        return records

    def _match_outreach(self, incoming: IncomingEmailRecord) -> Optional[Outreach]:
        """Match incoming message by In-Reply-To, References, or sender email."""
        candidate_ids = []
        if incoming.in_reply_to:
            candidate_ids.append(incoming.in_reply_to.strip())
        if incoming.references:
            candidate_ids.extend(ref.strip() for ref in incoming.references.split() if ref.strip())

        for ref_id in candidate_ids:
            outreach = self.db.query(Outreach).filter(Outreach.message_id == ref_id).first()
            if outreach:
                return outreach
            followup = self.db.query(FollowUp).filter(FollowUp.message_id == ref_id).first()
            if followup:
                return followup.outreach

        # Fallback: match by recruiter email on a sent outreach
        if incoming.sender_email:
            recruiter = (
                self.db.query(Recruiter)
                .filter(Recruiter.recruiter_email == incoming.sender_email.lower())
                .first()
            )
            if recruiter:
                outreach = (
                    self.db.query(Outreach)
                    .filter(
                        Outreach.recruiter_id == recruiter.id,
                        Outreach.sent_at.isnot(None),
                    )
                    .order_by(Outreach.sent_at.desc())
                    .first()
                )
                if outreach:
                    return outreach
        return None

    def process_incoming_records(self, records: List[IncomingEmailRecord], actor: str = "imap_sync") -> dict:
        """Process incoming messages, persist unique EmailReply rows, and update Outreach/Recruiter."""
        matched = 0
        opt_outs = 0
        skipped_dups = 0

        auto_respect_opt_out = self.repo.get_bool(
            "auto_respect_opt_out", self.settings.auto_respect_opt_out
        )

        for rec in records:
            existing = self.db.query(EmailReply).filter(EmailReply.message_id == rec.message_id).first()
            if existing:
                skipped_dups += 1
                continue

            outreach = self._match_outreach(rec)
            if not outreach:
                continue

            is_opt_out = detect_opt_out_intent(f"{rec.subject}\n{rec.body_text}")
            reply = EmailReply(
                outreach_id=outreach.id,
                message_id=rec.message_id,
                in_reply_to=rec.in_reply_to,
                references_header=rec.references,
                sender_email=rec.sender_email,
                subject=rec.subject or "(No Subject)",
                body_text=rec.body_text,
                is_opt_out=is_opt_out,
                received_at=rec.received_at,
            )
            self.db.add(reply)

            outreach.reply_detected_at = rec.received_at
            if is_opt_out and auto_respect_opt_out:
                outreach.status = "Opted Out"
                recruiter = outreach.recruiter
                recruiter.consent_status = "opted_out"
                recruiter.opt_out_at = rec.received_at
                recruiter.suppression_reason = "Recruiter requested opt-out in email reply"
                opt_outs += 1
            else:
                outreach.status = "Replied"

            # Cancel pending follow-ups once a reply or opt-out arrives
            pending_fus = (
                self.db.query(FollowUp)
                .filter(FollowUp.outreach_id == outreach.id, FollowUp.status.in_(["pending", "approved"]))
                .all()
            )
            for fu in pending_fus:
                fu.status = "cancelled"

            self.db.commit()
            matched += 1
            self.audit.log(
                action="reply_detected",
                entity_type="outreach",
                entity_id=outreach.id,
                actor=actor,
                details={"reply_id": reply.id, "is_opt_out": is_opt_out, "sender": rec.sender_email},
            )

        return {
            "checked_messages": len(records),
            "matched_replies": matched,
            "opt_outs_detected": opt_outs,
            "skipped_duplicates": skipped_dups,
        }
