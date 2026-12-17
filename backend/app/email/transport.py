"""Email transport implementations: Gmail OAuth 2.0, SMTP, and Mock transport for testing."""

from abc import ABC, abstractmethod
import base64
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path
import smtplib
from typing import List, Optional

from app.utils.logger import get_logger

logger = get_logger(__name__)


class EmailTransportError(Exception):
    """Raised when an email fails to send."""


@dataclass
class EmailSendPayload:
    to_email: str
    to_name: str
    from_email: str
    from_name: str
    subject: str
    body_text: str
    body_html: Optional[str] = None
    attachment_path: Optional[Path] = None
    in_reply_to: Optional[str] = None
    references: Optional[str] = None
    custom_message_id: Optional[str] = None


@dataclass
class EmailSendResult:
    message_id: str
    thread_id: Optional[str] = None
    transport: str = "smtp"


def build_mime_message(payload: EmailSendPayload) -> tuple[EmailMessage, str]:
    """Construct a standards-compliant RFC 5322 EmailMessage with threading and PDF attachment."""
    msg = EmailMessage()
    domain = payload.from_email.split("@")[-1] if "@" in payload.from_email else "c2crecruit.local"
    message_id = payload.custom_message_id or make_msgid(domain=domain)

    msg["Message-ID"] = message_id
    msg["From"] = formataddr((payload.from_name, payload.from_email))
    msg["To"] = formataddr((payload.to_name, payload.to_email))
    msg["Subject"] = payload.subject

    if payload.in_reply_to:
        msg["In-Reply-To"] = payload.in_reply_to
    if payload.references:
        msg["References"] = payload.references

    msg.set_content(payload.body_text)
    if payload.body_html:
        msg.add_alternative(payload.body_html, subtype="html")

    if payload.attachment_path and payload.attachment_path.exists():
        data = payload.attachment_path.read_bytes()
        suffix = payload.attachment_path.suffix.lower()
        subtype = "pdf" if suffix == ".pdf" else "octet-stream"
        maintype = "application"
        msg.add_attachment(
            data,
            maintype=maintype,
            subtype=subtype,
            filename=payload.attachment_path.name,
        )

    return msg, message_id


class BaseEmailTransport(ABC):
    @abstractmethod
    def send(self, payload: EmailSendPayload) -> EmailSendResult:
        """Send email and return message/thread identifiers."""


class SMTPSender(BaseEmailTransport):
    """Send email via SMTP (supports Gmail App Passwords & standard SMTP relays)."""

    def __init__(self, host: str, port: int, username: str, password: str, use_tls: bool = True):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.use_tls = use_tls

    def send(self, payload: EmailSendPayload) -> EmailSendResult:
        if not self.username or not self.password:
            raise EmailTransportError("SMTP username and password must be configured before sending")
        msg, message_id = build_mime_message(payload)
        try:
            with smtplib.SMTP(self.host, self.port, timeout=30) as server:
                if self.use_tls:
                    server.starttls()
                server.login(self.username, self.password)
                server.send_message(msg)
            return EmailSendResult(message_id=message_id, thread_id=message_id, transport="smtp")
        except Exception as exc:
            raise EmailTransportError(f"SMTP send failed: {exc}") from exc


class GmailOAuthSender(BaseEmailTransport):
    """Send email via official Gmail API with OAuth 2.0 credentials."""

    SCOPES = [
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/gmail.readonly",
    ]

    def __init__(self, credentials_file: str, token_file: str):
        self.credentials_file = credentials_file
        self.token_file = token_file

    def send(self, payload: EmailSendPayload) -> EmailSendResult:
        if not self.token_file or not Path(self.token_file).exists():
            raise EmailTransportError(
                "Gmail OAuth token file not found. Complete OAuth authorization or switch to SMTP mode."
            )
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build

            creds = Credentials.from_authorized_user_file(self.token_file, self.SCOPES)
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
                Path(self.token_file).write_text(creds.to_json(), encoding="utf-8")

            service = build("gmail", "v1", credentials=creds, cache_discovery=False)
            msg, message_id = build_mime_message(payload)
            raw_bytes = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
            body = {"raw": raw_bytes}
            sent = service.users().messages().send(userId="me", body=body).execute()
            return EmailSendResult(
                message_id=message_id,
                thread_id=sent.get("threadId") or message_id,
                transport="gmail_oauth",
            )
        except Exception as exc:
            raise EmailTransportError(f"Gmail OAuth send failed: {exc}") from exc


class MockEmailTransport(BaseEmailTransport):
    """In-memory mock transport for automated tests and safe sandbox testing."""

    sent_messages: List[EmailSendPayload] = []

    def send(self, payload: EmailSendPayload) -> EmailSendResult:
        _, message_id = build_mime_message(payload)
        self.sent_messages.append(payload)
        logger.info("MockEmailTransport dispatched to=%s subject=%s", payload.to_email, payload.subject)
        return EmailSendResult(message_id=message_id, thread_id=message_id, transport="mock")
