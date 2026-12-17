"""AI Resume customization, preview, download (DOCX/PDF), and human approval routes."""

from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.resume import Resume
from app.schemas.resume import (
    ResumeApprovalRequest,
    ResumeCustomizeRequest,
    ResumeResponse,
)
from app.services.resume_service import ResumeCustomizationService
from app.utils.security import AuthContext, get_current_auth, require_roles

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])


def _serialize_resume(r: Resume) -> ResumeResponse:
    warnings = (r.customized_data or {}).get("validation_warnings") or []
    return ResumeResponse(
        id=r.id,
        candidate_id=r.candidate_id,
        job_post_id=r.job_post_id,
        version_type=r.version_type,
        title=r.title,
        original_text=r.original_text,
        parsed_sections=r.parsed_sections or {},
        customized_data=r.customized_data or {},
        matched_keywords=r.matched_keywords or [],
        missing_keywords=r.missing_keywords or [],
        match_score=r.match_score,
        docx_path=r.docx_path,
        pdf_path=r.pdf_path,
        ai_provider=r.ai_provider,
        ai_model=r.ai_model,
        approval_status=r.approval_status,
        approved_by=r.approved_by,
        approved_at=r.approved_at,
        created_at=r.created_at,
        updated_at=r.updated_at,
        candidate_name=r.candidate.full_name if r.candidate else None,
        job_role=r.job_post.job_role if r.job_post else None,
        validation_warnings=warnings,
    )


@router.get("", response_model=List[ResumeResponse])
def list_resumes(
    candidate_id: Optional[int] = None,
    version_type: Optional[str] = None,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    query = db.query(Resume)
    if candidate_id:
        query = query.filter(Resume.candidate_id == candidate_id)
    if version_type:
        query = query.filter(Resume.version_type == version_type)
    resumes = query.order_by(Resume.created_at.desc()).all()
    return [_serialize_resume(r) for r in resumes]


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(
    resume_id: int,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    return _serialize_resume(resume)


@router.post("/customize", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
def customize_resume(
    payload: ResumeCustomizeRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    service = ResumeCustomizationService(db)
    try:
        resume, _ = service.customize_resume_for_job(
            candidate_id=payload.candidate_id,
            job_post_id=payload.job_post_id,
            ai_provider=payload.ai_provider,
            ai_model=payload.ai_model,
            actor=auth.email,
        )
        return _serialize_resume(resume)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.post("/{resume_id}/approve", response_model=ResumeResponse)
def approve_resume(
    resume_id: int,
    payload: ResumeApprovalRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    try:
        resume = ResumeCustomizationService(db).approve_resume(
            resume_id=resume_id,
            approved=payload.approved,
            actor=auth.email,
        )
        return _serialize_resume(resume)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/{resume_id}/download/docx")
def download_resume_docx(
    resume_id: int,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume or not resume.docx_path or not Path(resume.docx_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DOCX resume file not found")
    path = Path(resume.docx_path)
    return FileResponse(
        path=str(path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=path.name,
    )


@router.get("/{resume_id}/download/pdf")
def download_resume_pdf(
    resume_id: int,
    inline: bool = False,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume or not resume.pdf_path or not Path(resume.pdf_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF resume file not found")
    path = Path(resume.pdf_path)
    disposition = "inline" if inline else "attachment"
    return FileResponse(
        path=str(path),
        media_type="application/pdf",
        headers={"Content-Disposition": f'{disposition}; filename="{path.name}"'},
    )
