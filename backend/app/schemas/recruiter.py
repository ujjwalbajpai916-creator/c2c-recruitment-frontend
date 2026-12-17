"""Recruiter and CSV import review schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RecruiterBase(BaseModel):
    recruiter_name: str = Field(min_length=1, max_length=150)
    recruiter_email: EmailStr
    company: Optional[str] = Field(default=None, max_length=200)
    linkedin_url: Optional[str] = Field(default=None, max_length=400)
    location: Optional[str] = Field(default=None, max_length=150)
    source: str = Field(default="manual", max_length=100)
    consent_status: str = Field(default="consented", max_length=40)


class RecruiterCreate(RecruiterBase):
    job_role: Optional[str] = Field(default=None, max_length=200)
    job_description: Optional[str] = None
    job_post_url: Optional[str] = Field(default=None, max_length=500)
    candidate_id: Optional[int] = None


class RecruiterUpdate(BaseModel):
    recruiter_name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    recruiter_email: Optional[EmailStr] = None
    company: Optional[str] = Field(default=None, max_length=200)
    linkedin_url: Optional[str] = Field(default=None, max_length=400)
    location: Optional[str] = Field(default=None, max_length=150)
    source: Optional[str] = Field(default=None, max_length=100)
    consent_status: Optional[str] = Field(default=None, max_length=40)
    suppression_reason: Optional[str] = None


class RecruiterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    recruiter_name: str
    recruiter_email: str
    company: Optional[str]
    linkedin_url: Optional[str]
    location: Optional[str]
    source: str
    consent_status: str
    opt_out_at: Optional[datetime]
    suppression_reason: Optional[str]
    is_demo: bool
    created_at: datetime
    updated_at: datetime


class LeadPreviewRow(BaseModel):
    row_index: int
    recruiter_name: str
    recruiter_email: str
    company: Optional[str] = None
    linkedin_url: Optional[str] = None
    job_role: str
    job_description: str
    location: Optional[str] = None
    job_post_url: Optional[str] = None
    source: str = "csv_import"
    consent_status: str = "consented"
    email_valid: bool
    is_duplicate: bool
    qualification_status: str
    exclusion_reasons: List[str] = Field(default_factory=list)
    matched_role: Optional[str] = None
    matched_location: Optional[str] = None
    accept: bool = True


class LeadImportPreviewResponse(BaseModel):
    total_rows: int
    valid_rows: int
    duplicate_rows: int
    qualified_rows: int
    excluded_rows: int
    rows: List[LeadPreviewRow]


class LeadImportCommitRequest(BaseModel):
    candidate_id: Optional[int] = None
    rows: List[LeadPreviewRow]


class LeadImportCommitResponse(BaseModel):
    imported_recruiters: int
    imported_jobs: int
    skipped_duplicates: int
    skipped_invalid: int
