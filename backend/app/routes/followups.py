"""Follow-up automation routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.follow_up import FollowUp
from app.schemas.followup import (
    FollowUpCreateRequest,
    FollowUpResponse,
    FollowUpUpdateRequest,
)
from app.schemas.outreach import OutreachResponse
from app.routes.outreach import _serialize_outreach
from app.services.followup_service import FollowUpService
from app.utils.security import AuthContext, get_current_auth, require_roles

router = APIRouter(prefix="/api/followups", tags=["Follow-ups"])


def _serialize_followup(fu: FollowUp) -> FollowUpResponse:
    out = fu.outreach
    return FollowUpResponse(
        id=fu.id,
        outreach_id=fu.outreach_id,
        sequence_number=fu.sequence_number,
        scheduled_at=fu.scheduled_at,
        status=fu.status,
        subject=fu.subject,
        body_text=fu.body_text,
        in_reply_to=fu.in_reply_to,
        references_header=fu.references_header,
        message_id=fu.message_id,
        approved_by=fu.approved_by,
        approved_at=fu.approved_at,
        sent_at=fu.sent_at,
        failure_reason=fu.failure_reason,
        created_at=fu.created_at,
        updated_at=fu.updated_at,
        candidate_name=out.candidate.full_name if out and out.candidate else None,
        recruiter_name=out.recruiter.recruiter_name if out and out.recruiter else None,
        recruiter_email=out.recruiter.recruiter_email if out and out.recruiter else None,
        job_role=out.job_post.job_role if out and out.job_post else None,
    )


@router.get("", response_model=List[FollowUpResponse])
def list_followups(
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    query = db.query(FollowUp)
    if status_filter:
        query = query.filter(FollowUp.status == status_filter)
    items = query.order_by(FollowUp.scheduled_at.asc()).all()
    return [_serialize_followup(f) for f in items]


@router.get("/eligible", response_model=List[OutreachResponse])
def list_eligible_outreaches(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    items = FollowUpService(db).list_eligible_outreaches()
    return [_serialize_outreach(o) for o in items]


@router.post("/generate", response_model=FollowUpResponse, status_code=status.HTTP_201_CREATED)
def generate_followup(
    payload: FollowUpCreateRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    try:
        fu = FollowUpService(db).create_followup_draft(
            outreach_id=payload.outreach_id,
            interval_days=payload.interval_days,
            ai_provider=payload.ai_provider,
            ai_model=payload.ai_model,
            actor=auth.email,
            force_schedule_now=True,
        )
        return _serialize_followup(fu)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.put("/{followup_id}", response_model=FollowUpResponse)
def update_followup(
    followup_id: int,
    payload: FollowUpUpdateRequest,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    fu = db.query(FollowUp).filter(FollowUp.id == followup_id).first()
    if not fu:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Follow-up not found")
    if fu.status == "sent":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot edit sent follow-up")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(fu, k, v)
    db.commit()
    db.refresh(fu)
    return _serialize_followup(fu)


@router.post("/{followup_id}/approve", response_model=FollowUpResponse)
def approve_followup(
    followup_id: int,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    try:
        fu = FollowUpService(db).approve_followup(followup_id, actor=auth.email)
        return _serialize_followup(fu)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{followup_id}/cancel", response_model=FollowUpResponse)
def cancel_followup(
    followup_id: int,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    try:
        fu = FollowUpService(db).cancel_followup(followup_id, actor=auth.email)
        return _serialize_followup(fu)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{followup_id}/send", response_model=FollowUpResponse)
def send_followup(
    followup_id: int,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    try:
        fu = FollowUpService(db).send_followup(followup_id, actor=auth.email)
        return _serialize_followup(fu)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
