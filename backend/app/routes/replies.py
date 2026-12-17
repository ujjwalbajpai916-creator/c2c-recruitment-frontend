"""IMAP reply synchronization and reply inbox routes."""

from datetime import datetime, timezone
from typing import List
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.email.imap_sync import IMAPReplySync, IncomingEmailRecord
from app.models.email_reply import EmailReply
from app.models.outreach import Outreach
from app.schemas.reply import EmailReplyResponse, ReplySyncResult, SimulatedReplyRequest
from app.utils.security import AuthContext, get_current_auth, require_roles

router = APIRouter(prefix="/api/replies", tags=["Replies"])


def _serialize_reply(r: EmailReply) -> EmailReplyResponse:
    out = r.outreach
    return EmailReplyResponse(
        id=r.id,
        outreach_id=r.outreach_id,
        message_id=r.message_id,
        in_reply_to=r.in_reply_to,
        references_header=r.references_header,
        sender_email=r.sender_email,
        subject=r.subject,
        body_text=r.body_text,
        is_opt_out=r.is_opt_out,
        is_read=r.is_read,
        received_at=r.received_at,
        created_at=r.created_at,
        candidate_name=out.candidate.full_name if out and out.candidate else None,
        recruiter_name=out.recruiter.recruiter_name if out and out.recruiter else None,
        job_role=out.job_post.job_role if out and out.job_post else None,
    )


@router.get("", response_model=List[EmailReplyResponse])
def list_replies(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    replies = db.query(EmailReply).order_by(EmailReply.received_at.desc()).all()
    return [_serialize_reply(r) for r in replies]


@router.post("/{reply_id}/mark-read", response_model=EmailReplyResponse)
def mark_reply_read(
    reply_id: int,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    reply = db.query(EmailReply).filter(EmailReply.id == reply_id).first()
    if not reply:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reply not found")
    reply.is_read = True
    db.commit()
    db.refresh(reply)
    return _serialize_reply(reply)


@router.post("/sync", response_model=ReplySyncResult)
def sync_imap_replies(
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    sync = IMAPReplySync(db)
    try:
        records = sync.fetch_recent_imap_messages(limit=50)
        summary = sync.process_incoming_records(records, actor=auth.email)
        return ReplySyncResult(**summary, mode="imap", errors=[])
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"IMAP sync failed: {exc}") from exc


@router.post("/simulate-inbound", response_model=ReplySyncResult)
def simulate_inbound_reply(
    payload: SimulatedReplyRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin", "operator")),
):
    """Ingest a test inbound reply for verifying threading and opt-out handling without live IMAP."""
    outreach = db.query(Outreach).filter(Outreach.id == payload.outreach_id).first()
    if not outreach:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outreach not found")

    record = IncomingEmailRecord(
        message_id=f"<sim-{uuid.uuid4().hex}@reply.local>",
        in_reply_to=outreach.message_id,
        references=outreach.message_id,
        sender_email=(payload.sender_email or outreach.recruiter.recruiter_email).lower(),
        subject=payload.subject or f"Re: {outreach.subject}",
        body_text=payload.body_text,
        received_at=datetime.now(timezone.utc),
    )
    summary = IMAPReplySync(db).process_incoming_records([record], actor=auth.email)
    return ReplySyncResult(**summary, mode="simulated", errors=[])
