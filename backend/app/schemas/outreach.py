"""Outreach email generation, approval, and sending schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class OutreachGenerateRequest(BaseModel):
    candidate_id: int
    recruiter_id: int
    job_post_id: Optional[int] = None
    resume_id: Optional[int] = None
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None
    tone: str = Field(default="professional", max_length=40)


class OutreachUpdateRequest(BaseModel):
    subject: Optional[str] = Field(default=None, min_length=3, max_length=300)
    body_text: Optional[str] = Field(default=None, min_length=10)
    resume_id: Optional[int] = None


class OutreachApprovalRequest(BaseModel):
    approved: bool
    reason: Optional[str] = None


class OutreachResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    recruiter_id: int
    job_post_id: Optional[int]
    resume_id: Optional[int]
    subject: str
    body_text: str
    body_html: Optional[str]
    status: str
    approval_status: str
    approved_by: Optional[str]
    approved_at: Optional[datetime]
    message_id: Optional[str]
    thread_id: Optional[str]
    sent_at: Optional[datetime]
    delivery_status: str
    failure_reason: Optional[str]
    retry_count: int
    follow_up_count: int
    next_follow_up_at: Optional[datetime]
    reply_detected_at: Optional[datetime]
    is_demo: bool
    created_at: datetime
    updated_at: datetime
    candidate_name: Optional[str] = None
    recruiter_name: Optional[str] = None
    recruiter_email: Optional[str] = None
    recruiter_company: Optional[str] = None
    job_role: Optional[str] = None
    resume_approval_status: Optional[str] = None
