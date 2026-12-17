"""Job opportunity schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class JobPostCreate(BaseModel):
    recruiter_id: int
    candidate_id: Optional[int] = None
    job_role: str = Field(min_length=2, max_length=200)
    job_description: str = Field(min_length=10)
    location: Optional[str] = Field(default=None, max_length=150)
    job_post_url: Optional[str] = Field(default=None, max_length=500)
    source: str = Field(default="manual", max_length=100)


class JobPostUpdate(BaseModel):
    candidate_id: Optional[int] = None
    job_role: Optional[str] = Field(default=None, min_length=2, max_length=200)
    job_description: Optional[str] = Field(default=None, min_length=10)
    location: Optional[str] = Field(default=None, max_length=150)
    job_post_url: Optional[str] = Field(default=None, max_length=500)
    qualification_status: Optional[str] = None


class JobPostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    recruiter_id: int
    candidate_id: Optional[int]
    job_role: str
    job_description: str
    location: Optional[str]
    job_post_url: Optional[str]
    source: str
    qualification_status: str
    exclusion_reasons: List[str]
    extracted_keywords: List[str]
    is_demo: bool
    created_at: datetime
    updated_at: datetime
    recruiter_name: Optional[str] = None
    recruiter_email: Optional[str] = None
    recruiter_company: Optional[str] = None
    candidate_name: Optional[str] = None
    skill_match_score: Optional[float] = None
