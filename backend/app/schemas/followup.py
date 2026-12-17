"""Follow-up automation schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class FollowUpCreateRequest(BaseModel):
    outreach_id: int
    interval_days: Optional[int] = Field(default=None, ge=1, le=90)
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None


class FollowUpUpdateRequest(BaseModel):
    subject: Optional[str] = Field(default=None, min_length=3, max_length=300)
    body_text: Optional[str] = Field(default=None, min_length=10)
    scheduled_at: Optional[datetime] = None


class FollowUpResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    outreach_id: int
    sequence_number: int
    scheduled_at: datetime
    status: str
    subject: str
    body_text: str
    in_reply_to: Optional[str]
    references_header: Optional[str]
    message_id: Optional[str]
    approved_by: Optional[str]
    approved_at: Optional[datetime]
    sent_at: Optional[datetime]
    failure_reason: Optional[str]
    created_at: datetime
    updated_at: datetime
    candidate_name: Optional[str] = None
    recruiter_name: Optional[str] = None
    recruiter_email: Optional[str] = None
    job_role: Optional[str] = None
