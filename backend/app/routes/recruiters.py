"""Recruiter lead management, CSV import review, export, and consent routes."""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.integrations.authorized_sources import AuthorizedFeedConnector
from app.models.job_post import JobPost
from app.models.recruiter import Recruiter
from app.repositories.audit_repo import AuditRepository
from app.resume.matcher import extract_jd_keywords
from app.schemas.common import MessageResponse
from app.schemas.recruiter import (
    LeadImportCommitRequest,
    LeadImportCommitResponse,
    LeadImportPreviewResponse,
    RecruiterCreate,
    RecruiterResponse,
    RecruiterUpdate,
)
from app.services.lead_service import LeadDiscoveryService
from app.utils.security import AuthContext, get_current_auth, require_roles
from app.utils.validators import normalize_and_validate_email

router = APIRouter(prefix="/api/recruiters", tags=["Recruiters"])


class FeedImportRequest(BaseModel):
    feed_url: str
    api_key: str = ""


@router.get("", response_model=List[RecruiterResponse])
def list_recruiters(
    consent_status: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    query = db.query(Recruiter)
    if consent_status:
        query = query.filter(Recruiter.consent_status == consent_status)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            (Recruiter.recruiter_name.ilike(like))
            | (Recruiter.recruiter_email.ilike(like))
            | (Recruiter.company.ilike(like))
        )
    return query.order_by(Recruiter.created_at.desc()).all()


@router.post("", response_model=RecruiterResponse, status_code=status.HTTP_201_CREATED)
def create_recruiter(
    payload: RecruiterCreate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    norm_email = normalize_and_validate_email(payload.recruiter_email)
    existing = db.query(Recruiter).filter(Recruiter.recruiter_email == norm_email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Recruiter with this email already exists")

    recruiter = Recruiter(
        recruiter_name=payload.recruiter_name,
        recruiter_email=norm_email,
        company=payload.company,
        linkedin_url=payload.linkedin_url,
        location=payload.location,
        source=payload.source,
        consent_status=payload.consent_status,
    )
    db.add(recruiter)
    db.flush()

    if payload.job_role and payload.job_description:
        lead_svc = LeadDiscoveryService(db)
        qual_status, excl_reasons, _, _ = lead_svc.evaluate_job_qualification(
            job_role=payload.job_role,
            job_description=payload.job_description,
            location=payload.location,
        )
        jd_meta = extract_jd_keywords(payload.job_description, payload.job_role)
        db.add(
            JobPost(
                recruiter_id=recruiter.id,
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
        )

    db.commit()
    db.refresh(recruiter)
    AuditRepository(db).log(action="recruiter_created", entity_type="recruiter", entity_id=recruiter.id, actor=auth.email)
    return recruiter


@router.put("/{recruiter_id}", response_model=RecruiterResponse)
def update_recruiter(
    recruiter_id: int,
    payload: RecruiterUpdate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    recruiter = db.query(Recruiter).filter(Recruiter.id == recruiter_id).first()
    if not recruiter:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recruiter not found")

    data = payload.model_dump(exclude_unset=True)
    if "recruiter_email" in data and data["recruiter_email"]:
        data["recruiter_email"] = normalize_and_validate_email(data["recruiter_email"])
    if data.get("consent_status") in {"opted_out", "suppressed"} and not recruiter.opt_out_at:
        recruiter.opt_out_at = datetime.now(timezone.utc)
    for k, v in data.items():
        setattr(recruiter, k, v)

    db.commit()
    db.refresh(recruiter)
    AuditRepository(db).log(action="recruiter_updated", entity_type="recruiter", entity_id=recruiter.id, actor=auth.email)
    return recruiter


@router.delete("/{recruiter_id}", response_model=MessageResponse)
def delete_recruiter(
    recruiter_id: int,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    recruiter = db.query(Recruiter).filter(Recruiter.id == recruiter_id).first()
    if not recruiter:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recruiter not found")
    db.delete(recruiter)
    db.commit()
    AuditRepository(db).log(action="recruiter_deleted", entity_type="recruiter", entity_id=recruiter_id, actor=auth.email)
    return MessageResponse(message="Recruiter deleted")


@router.post("/import/preview", response_model=LeadImportPreviewResponse)
async def preview_csv_import(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CSV file is empty")
    try:
        return LeadDiscoveryService(db).preview_csv_leads(content)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"CSV parse failed: {exc}") from exc


@router.post("/import/commit", response_model=LeadImportCommitResponse)
def commit_csv_import(
    payload: LeadImportCommitRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    try:
        return LeadDiscoveryService(db).commit_reviewed_leads(
            rows=payload.rows,
            candidate_id=payload.candidate_id,
            actor=auth.email,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/import/authorized-feed")
def preview_authorized_feed(
    payload: FeedImportRequest,
    _auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    try:
        rows = AuthorizedFeedConnector.fetch_authorized_json_feed(payload.feed_url, payload.api_key)
        return {"count": len(rows), "leads": rows}
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/export/csv")
def export_recruiters_csv(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    recruiters = db.query(Recruiter).order_by(Recruiter.created_at.desc()).all()
    rows = [
        {
            "id": r.id,
            "recruiter_name": r.recruiter_name,
            "recruiter_email": r.recruiter_email,
            "company": r.company or "",
            "linkedin_url": r.linkedin_url or "",
            "location": r.location or "",
            "source": r.source,
            "consent_status": r.consent_status,
            "created_at": r.created_at.isoformat(),
        }
        for r in recruiters
    ]
    csv_text = AuthorizedFeedConnector.export_recruiters_csv(rows)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=recruiters_export.csv"},
    )
