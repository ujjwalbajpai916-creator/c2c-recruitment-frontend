"""Outreach email drafting, editing, approval, and sending routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.outreach import Outreach
from app.repositories.audit_repo import AuditRepository
from app.schemas.common import MessageResponse
from app.schemas.outreach import (
    OutreachApprovalRequest,
    OutreachGenerateRequest,
    OutreachResponse,
    OutreachUpdateRequest,
)
from app.services.outreach_service import OutreachService
from app.utils.security import AuthContext, get_current_auth, require_roles

router = APIRouter(prefix="/api/outreach", tags=["Email Campaigns"])


def _serialize_outreach(o: Outreach) -> OutreachResponse:
    return OutreachResponse(
        id=o.id,
        candidate_id=o.candidate_id,
        recruiter_id=o.recruiter_id,
        job_post_id=o.job_post_id,
        resume_id=o.resume_id,
        subject=o.subject,
        body_text=o.body_text,
        body_html=o.body_html,
        status=o.status,
        approval_status=o.approval_status,
        approved_by=o.approved_by,
        approved_at=o.approved_at,
        message_id=o.message_id,
        thread_id=o.thread_id,
        sent_at=o.sent_at,
        delivery_status=o.delivery_status,
        failure_reason=o.failure_reason,
        retry_count=o.retry_count,
        follow_up_count=o.follow_up_count,
        next_follow_up_at=o.next_follow_up_at,
        reply_detected_at=o.reply_detected_at,
        is_demo=o.is_demo,
        created_at=o.created_at,
        updated_at=o.updated_at,
        candidate_name=o.candidate.full_name if o.candidate else None,
        recruiter_name=o.recruiter.recruiter_name if o.recruiter else None,
        recruiter_email=o.recruiter.recruiter_email if o.recruiter else None,
        recruiter_company=o.recruiter.company if o.recruiter else None,
        job_role=o.job_post.job_role if o.job_post else None,
        resume_approval_status=o.resume.approval_status if o.resume else None,
    )


@router.get("", response_model=List[OutreachResponse])
def list_outreaches(
    status_filter: Optional[str] = None,
    candidate_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    query = db.query(Outreach)
    if status_filter:
        query = query.filter(Outreach.status == status_filter)
    if candidate_id:
        query = query.filter(Outreach.candidate_id == candidate_id)
    items = query.order_by(Outreach.created_at.desc()).all()
    return [_serialize_outreach(o) for o in items]


@router.post("/generate", response_model=OutreachResponse, status_code=status.HTTP_201_CREATED)
def generate_outreach_draft(
    payload: OutreachGenerateRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    service = OutreachService(db)
    try:
        outreach = service.generate_draft(
            candidate_id=payload.candidate_id,
            recruiter_id=payload.recruiter_id,
            job_post_id=payload.job_post_id,
            resume_id=payload.resume_id,
            ai_provider=payload.ai_provider,
            ai_model=payload.ai_model,
            tone=payload.tone,
            actor=auth.email,
        )
        return _serialize_outreach(outreach)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.put("/{outreach_id}", response_model=OutreachResponse)
def update_outreach_draft(
    outreach_id: int,
    payload: OutreachUpdateRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    outreach = db.query(Outreach).filter(Outreach.id == outreach_id).first()
    if not outreach:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outreach record not found")
    if outreach.sent_at is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot edit an already sent email")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(outreach, k, v)
    # Editing requires re-approval for compliance
    outreach.approval_status = "pending"
    outreach.status = "Draft"
    outreach.approved_by = None
    outreach.approved_at = None
    db.commit()
    db.refresh(outreach)
    AuditRepository(db).log(action="outreach_edited", entity_type="outreach", entity_id=outreach.id, actor=auth.email)
    return _serialize_outreach(outreach)


@router.post("/{outreach_id}/approve", response_model=OutreachResponse)
def approve_outreach(
    outreach_id: int,
    payload: OutreachApprovalRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    try:
        outreach = OutreachService(db).approve_outreach(
            outreach_id=outreach_id,
            approved=payload.approved,
            actor=auth.email,
            reason=payload.reason,
        )
        return _serialize_outreach(outreach)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/{outreach_id}/send", response_model=OutreachResponse)
def send_outreach(
    outreach_id: int,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    service = OutreachService(db)
    try:
        outreach = service.send_outreach(outreach_id=outreach_id, actor=auth.email)
        return _serialize_outreach(outreach)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.delete("/{outreach_id}", response_model=MessageResponse)
def delete_outreach(
    outreach_id: int,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    outreach = db.query(Outreach).filter(Outreach.id == outreach_id).first()
    if not outreach:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outreach record not found")
    db.delete(outreach)
    db.commit()
    AuditRepository(db).log(action="outreach_deleted", entity_type="outreach", entity_id=outreach_id, actor=auth.email)
    return MessageResponse(message="Outreach record deleted")
