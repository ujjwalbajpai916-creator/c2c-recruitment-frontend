"""Candidate management API routes."""

from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.candidate import Candidate
from app.models.job_post import JobPost
from app.models.resume import Resume
from app.repositories.audit_repo import AuditRepository
from app.schemas.candidate import CandidateCreate, CandidateResponse, CandidateUpdate
from app.schemas.common import MessageResponse
from app.schemas.job_post import JobPostResponse
from app.schemas.resume import ResumeResponse
from app.services.resume_service import ResumeCustomizationService
from app.utils.security import AuthContext, get_current_auth, require_roles
from app.utils.validators import validate_and_save_resume_upload

router = APIRouter(prefix="/api/candidates", tags=["Candidates"])


@router.get("", response_model=List[CandidateResponse])
def list_candidates(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    return db.query(Candidate).order_by(Candidate.created_at.desc()).all()


@router.post("", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
def create_candidate(
    payload: CandidateCreate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    existing = db.query(Candidate).filter(Candidate.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Candidate with this email already exists")

    candidate = Candidate(
        full_name=payload.full_name,
        email=payload.email.lower(),
        phone=payload.phone,
        location=payload.location,
        linkedin_profile=payload.linkedin_profile,
        total_experience=payload.total_experience,
        target_role=payload.target_role,
        technical_skills=payload.technical_skills,
        work_authorization=payload.work_authorization,
        relocation_preference=payload.relocation_preference,
        availability=payload.availability,
        summary_bio=payload.summary_bio,
    )
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    AuditRepository(db).log(action="candidate_created", entity_type="candidate", entity_id=candidate.id, actor=auth.email)
    return candidate


@router.get("/{candidate_id}", response_model=CandidateResponse)
def get_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")
    return candidate


@router.put("/{candidate_id}", response_model=CandidateResponse)
def update_candidate(
    candidate_id: int,
    payload: CandidateUpdate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")

    data = payload.model_dump(exclude_unset=True)
    if "email" in data and data["email"]:
        data["email"] = data["email"].lower()
    for key, val in data.items():
        setattr(candidate, key, val)

    db.commit()
    db.refresh(candidate)
    AuditRepository(db).log(action="candidate_updated", entity_type="candidate", entity_id=candidate.id, actor=auth.email)
    return candidate


@router.delete("/{candidate_id}", response_model=MessageResponse)
def delete_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")
    db.delete(candidate)
    db.commit()
    AuditRepository(db).log(action="candidate_deleted", entity_type="candidate", entity_id=candidate_id, actor=auth.email)
    return MessageResponse(message="Candidate deleted")


@router.post("/{candidate_id}/upload-resume", response_model=ResumeResponse)
async def upload_candidate_resume(
    candidate_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")

    settings = get_settings()
    dest_path, fmt = await validate_and_save_resume_upload(
        file=file,
        dest_dir=settings.resumes_dir,
        max_size_mb=settings.max_upload_size_mb,
    )
    service = ResumeCustomizationService(db)
    try:
        resume = service.ingest_original_resume(candidate, dest_path, fmt, actor=auth.email)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Failed to parse resume: {exc}") from exc
    return ResumeResponse.model_validate(resume)


@router.get("/{candidate_id}/resumes", response_model=List[ResumeResponse])
def list_candidate_resumes(
    candidate_id: int,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    resumes = (
        db.query(Resume)
        .filter(Resume.candidate_id == candidate_id)
        .order_by(Resume.created_at.desc())
        .all()
    )
    return resumes


@router.get("/{candidate_id}/jobs", response_model=List[JobPostResponse])
def list_candidate_jobs(
    candidate_id: int,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    jobs = (
        db.query(JobPost)
        .filter(JobPost.candidate_id == candidate_id)
        .order_by(JobPost.created_at.desc())
        .all()
    )
    return jobs
