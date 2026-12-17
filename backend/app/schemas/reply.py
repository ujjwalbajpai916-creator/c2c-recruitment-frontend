"""Email reply inbox and IMAP synchronization schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class EmailReplyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    outreach_id: int
    message_id: str
    in_reply_to: Optional[str]
    references_header: Optional[str]
    sender_email: str
    subject: str
    body_text: str
    is_opt_out: bool
    is_read: bool
    received_at: datetime
    created_at: datetime
    candidate_name: Optional[str] = None
    recruiter_name: Optional[str] = None
    job_role: Optional[str] = None


class ReplySyncResult(BaseModel):
    checked_messages: int
    matched_replies: int
    opt_outs_detected: int
    skipped_duplicates: int
    mode: str
    errors: list[str] = []


class SimulatedReplyRequest(BaseModel):
    outreach_id: int
    sender_email: Optional[str] = None
    subject: Optional[str] = None
    body_text: str
