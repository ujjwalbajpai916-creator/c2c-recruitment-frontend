"""Candidate request and response schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CandidateBase(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=50)
    location: Optional[str] = Field(default=None, max_length=150)
    linkedin_profile: Optional[str] = Field(default=None, max_length=300)
    total_experience: float = Field(default=0.0, ge=0.0, le=60.0)
    target_role: str = Field(min_length=2, max_length=150)
    technical_skills: List[str] = Field(default_factory=list)
    work_authorization: str = Field(default="USC / GC / H1B-C2C", max_length=100)
    relocation_preference: str = Field(default="Open to Relocate / Remote", max_length=100)
    availability: str = Field(default="Immediate", max_length=100)
    summary_bio: Optional[str] = None


class CandidateCreate(CandidateBase):
    pass


class CandidateUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=50)
    location: Optional[str] = Field(default=None, max_length=150)
    linkedin_profile: Optional[str] = Field(default=None, max_length=300)
    total_experience: Optional[float] = Field(default=None, ge=0.0, le=60.0)
    target_role: Optional[str] = Field(default=None, min_length=2, max_length=150)
    technical_skills: Optional[List[str]] = None
    work_authorization: Optional[str] = Field(default=None, max_length=100)
    relocation_preference: Optional[str] = Field(default=None, max_length=100)
    availability: Optional[str] = Field(default=None, max_length=100)
    summary_bio: Optional[str] = None


class CandidateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    phone: Optional[str]
    location: Optional[str]
    linkedin_profile: Optional[str]
    total_experience: float
    target_role: str
    technical_skills: List[str]
    work_authorization: str
    relocation_preference: str
    availability: str
    summary_bio: Optional[str]
    original_resume_path: Optional[str]
    resume_format: Optional[str]
    is_demo: bool
    created_at: datetime
    updated_at: datetime
