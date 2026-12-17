"""Resume model storing original and AI-customized resume versions."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    candidate_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_post_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("job_posts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    version_type: Mapped[str] = mapped_column(String(30), nullable=False, default="original")  # original | customized
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="Original Resume")
    original_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parsed_sections: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    customized_data: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    matched_keywords: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    missing_keywords: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    match_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    docx_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    pdf_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    ai_provider: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    ai_model: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    approval_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="pending"
    )  # pending | approved | rejected
    approved_by: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    candidate = relationship("Candidate", back_populates="resumes")
    job_post = relationship("JobPost", back_populates="resumes")
