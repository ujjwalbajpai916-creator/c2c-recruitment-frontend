"""Outreach campaign model tracking candidate-to-recruiter emails."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Outreach(Base):
    __tablename__ = "outreaches"
    __table_args__ = (
        UniqueConstraint("candidate_id", "recruiter_id", name="uq_outreach_candidate_recruiter"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    candidate_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recruiter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("recruiters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_post_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("job_posts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    resume_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True, index=True
    )

    subject: Mapped[str] = mapped_column(String(300), nullable=False)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
    body_html: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Statuses: Draft, Pending, Approved, Rejected, Sent, Failed, Replied, Follow-up Due, Opted Out
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="Draft", index=True)
    approval_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="pending"
    )  # pending | approved | rejected
    approved_by: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    message_id: Mapped[Optional[str]] = mapped_column(String(300), nullable=True, unique=True, index=True)
    thread_id: Mapped[Optional[str]] = mapped_column(String(300), nullable=True, index=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    delivery_status: Mapped[str] = mapped_column(String(40), nullable=False, default="not_sent")
    failure_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    follow_up_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    next_follow_up_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    reply_detected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    candidate = relationship("Candidate", back_populates="outreaches")
    recruiter = relationship("Recruiter", back_populates="outreaches")
    job_post = relationship("JobPost", back_populates="outreaches")
    resume = relationship("Resume")
    follow_ups = relationship("FollowUp", back_populates="outreach", cascade="all, delete-orphan")
    replies = relationship("EmailReply", back_populates="outreach", cascade="all, delete-orphan")
