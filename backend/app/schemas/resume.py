"""Resume customization and comparison schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ResumeCustomizeRequest(BaseModel):
    candidate_id: int
    job_post_id: int
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None


class ResumeApprovalRequest(BaseModel):
    approved: bool
    notes: Optional[str] = None


class ResumeStructuredOutput(BaseModel):
    rewritten_summary: str
    rewritten_experience: List[Dict[str, Any]] = Field(default_factory=list)
    rewritten_projects: List[Dict[str, Any]] = Field(default_factory=list)
    rewritten_skills: List[str] = Field(default_factory=list)
    matched_keywords: List[str] = Field(default_factory=list)
    missing_keywords: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    job_post_id: Optional[int]
    version_type: str
    title: str
    original_text: Optional[str]
    parsed_sections: Dict[str, Any]
    customized_data: Dict[str, Any]
    matched_keywords: List[str]
    missing_keywords: List[str]
    match_score: float
    docx_path: Optional[str]
    pdf_path: Optional[str]
    ai_provider: Optional[str]
    ai_model: Optional[str]
    approval_status: str
    approved_by: Optional[str]
    approved_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    candidate_name: Optional[str] = None
    job_role: Optional[str] = None
    validation_warnings: List[str] = Field(default_factory=list)
