"""Candidate profile model."""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Candidate(Base):
    __tablename__ = "candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    linkedin_profile: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    total_experience: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    target_role: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    technical_skills: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    work_authorization: Mapped[str] = mapped_column(String(100), nullable=False, default="USC / GC / H1B-C2C")
    relocation_preference: Mapped[str] = mapped_column(String(100), nullable=False, default="Open to Relocate / Remote")
    availability: Mapped[str] = mapped_column(String(100), nullable=False, default="Immediate")
    summary_bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    original_resume_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    resume_format: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    resumes = relationship("Resume", back_populates="candidate", cascade="all, delete-orphan")
    job_posts = relationship("JobPost", back_populates="candidate")
    outreaches = relationship("Outreach", back_populates="candidate", cascade="all, delete-orphan")
