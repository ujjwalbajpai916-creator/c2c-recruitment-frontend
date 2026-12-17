"""Recruiter lead model with consent, opt-out, and duplicate prevention."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Recruiter(Base):
    __tablename__ = "recruiters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    recruiter_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    recruiter_email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    company: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, index=True)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(400), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, index=True)
    source: Mapped[str] = mapped_column(String(100), nullable=False, default="manual")
    consent_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="consented", index=True
    )  # consented | unknown | opted_out | suppressed
    opt_out_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    suppression_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    job_posts = relationship("JobPost", back_populates="recruiter", cascade="all, delete-orphan")
    outreaches = relationship("Outreach", back_populates="recruiter", cascade="all, delete-orphan")
