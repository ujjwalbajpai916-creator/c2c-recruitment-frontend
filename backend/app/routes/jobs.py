"""Job opportunities CRUD, filtering, skill match, and compliant URL extraction routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.automation.playwright_helper import ComplianceRestrictionError, fetch_authorized_job_page_text
from app.database import get_db
from app.models.candidate import Candidate
from app.models.job_post import JobPost
from app.models.recruiter import Recruiter
from app.repositories.audit_repo import AuditRepository
from app.resume.matcher import calculate_skill_match, extract_jd_keywords
from app.schemas.common import MessageResponse
from app.schemas.job_post import JobPostCreate, JobPostResponse, JobPostUpdate
from app.services.lead_service import LeadDiscoveryService
from app.utils.security import AuthContext, get_current_auth, require_roles

router = APIRouter(prefix="/api/jobs", tags=["Job Opportunities"])


class ExtractUrlRequest(BaseModel):
    url: str


def _serialize_job(job: JobPost) -> JobPostResponse:
    match_score = None
    if job.candidate:
        score, _, _, _ = calculate_skill_match(
            candidate_skills=job.candidate.technical_skills or [],
            resume_text=job.candidate.summary_bio or "",
            jd_keywords=job.extracted_keywords or [],
            candidate_experience=job.candidate.total_experience,
        )
        match_score = score

    return JobPostResponse(
        id=job.id,
        recruiter_id=job.recruiter_id,
        candidate_id=job.candidate_id,
        job_role=job.job_role,
        job_description=job.job_description,
        location=job.location,
        job_post_url=job.job_post_url,
        source=job.source,
        qualification_status=job.qualification_status,
        exclusion_reasons=job.exclusion_reasons or [],
        extracted_keywords=job.extracted_keywords or [],
        is_demo=job.is_demo,
        created_at=job.created_at,
        updated_at=job.updated_at,
        recruiter_name=job.recruiter.recruiter_name if job.recruiter else None,
        recruiter_email=job.recruiter.recruiter_email if job.recruiter else None,
        recruiter_company=job.recruiter.company if job.recruiter else None,
        candidate_name=job.candidate.full_name if job.candidate else None,
        skill_match_score=match_score,
    )


@router.get("", response_model=List[JobPostResponse])
def list_jobs(
    qualification_status: Optional[str] = None,
    candidate_id: Optional[int] = None,
    role: Optional[str] = None,
    location: Optional[str] = None,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    query = db.query(JobPost)
    if qualification_status:
        query = query.filter(JobPost.qualification_status == qualification_status)
    if candidate_id:
        query = query.filter(JobPost.candidate_id == candidate_id)
    if role:
        query = query.filter(JobPost.job_role.ilike(f"%{role.strip()}%"))
    if location:
        query = query.filter(JobPost.location.ilike(f"%{location.strip()}%"))
    jobs = query.order_by(JobPost.created_at.desc()).all()
    return [_serialize_job(j) for j in jobs]


@router.post("", response_model=JobPostResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobPostCreate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    recruiter = db.query(Recruiter).filter(Recruiter.id == payload.recruiter_id).first()
    if not recruiter:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recruiter not found")
    if payload.candidate_id is not None:
        cand = db.query(Candidate).filter(Candidate.id == payload.candidate_id).first()
        if not cand:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")

    lead_svc = LeadDiscoveryService(db)
    qual_status, excl_reasons, _, _ = lead_svc.evaluate_job_qualification(
        job_role=payload.job_role,
        job_description=payload.job_description,
        location=payload.location,
    )
    jd_meta = extract_jd_keywords(payload.job_description, payload.job_role)

    job = JobPost(
        recruiter_id=payload.recruiter_id,
        candidate_id=payload.candidate_id,
        job_role=payload.job_role,
        job_description=payload.job_description,
        location=payload.location,
        job_post_url=payload.job_post_url,
        source=payload.source,
        qualification_status=qual_status,
        exclusion_reasons=excl_reasons,
        extracted_keywords=jd_meta["keywords"],
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    AuditRepository(db).log(action="job_created", entity_type="job_post", entity_id=job.id, actor=auth.email)
    return _serialize_job(job)


@router.put("/{job_id}", response_model=JobPostResponse)
def update_job(
    job_id: int,
    payload: JobPostUpdate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    job = db.query(JobPost).filter(JobPost.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job post not found")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(job, k, v)

    if "job_description" in data or "job_role" in data:
        jd_meta = extract_jd_keywords(job.job_description, job.job_role)
        job.extracted_keywords = jd_meta["keywords"]

    db.commit()
    db.refresh(job)
    AuditRepository(db).log(action="job_updated", entity_type="job_post", entity_id=job.id, actor=auth.email)
    return _serialize_job(job)


@router.post("/{job_id}/reevaluate", response_model=JobPostResponse)
def reevaluate_job(
    job_id: int,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    job = db.query(JobPost).filter(JobPost.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job post not found")
    qual_status, excl_reasons, _, _ = LeadDiscoveryService(db).evaluate_job_qualification(
        job_role=job.job_role,
        job_description=job.job_description,
        location=job.location,
    )
    job.qualification_status = qual_status
    job.exclusion_reasons = excl_reasons
    db.commit()
    db.refresh(job)
    return _serialize_job(job)


@router.post("/extract-url")
def extract_authorized_job_url(
    payload: ExtractUrlRequest,
    _auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    try:
        return fetch_authorized_job_page_text(payload.url)
    except ComplianceRestrictionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Failed to read URL: {exc}") from exc


@router.delete("/{job_id}", response_model=MessageResponse)
def delete_job(
    job_id: int,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    job = db.query(JobPost).filter(JobPost.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job post not found")
    db.delete(job)
    db.commit()
    AuditRepository(db).log(action="job_deleted", entity_type="job_post", entity_id=job_id, actor=auth.email)
    return MessageResponse(message="Job opportunity deleted")
