"""JobPost model representing discovered C2C job opportunities."""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class JobPost(Base):
    __tablename__ = "job_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    recruiter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("recruiters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    candidate_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("candidates.id", ondelete="SET NULL"), nullable=True, index=True
    )
    job_role: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    job_description: Mapped[str] = mapped_column(Text, nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, index=True)
    job_post_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source: Mapped[str] = mapped_column(String(100), nullable=False, default="manual")
    qualification_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="pending", index=True
    )  # pending | qualified | excluded | accepted | rejected
    exclusion_reasons: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    extracted_keywords: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    recruiter = relationship("Recruiter", back_populates="job_posts")
    candidate = relationship("Candidate", back_populates="job_posts")
    resumes = relationship("Resume", back_populates="job_post")
    outreaches = relationship("Outreach", back_populates="job_post")
