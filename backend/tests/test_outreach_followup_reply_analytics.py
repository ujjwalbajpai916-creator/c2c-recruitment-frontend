"""Tests for email draft generation, approval gating, follow-up eligibility, reply sync, and analytics."""

from datetime import datetime, timedelta, timezone

from app.email.transport import MockEmailTransport
from app.models.outreach import Outreach
from app.services.followup_service import FollowUpService


def _setup_pipeline(client):
    c_resp = client.post(
        "/api/candidates",
        json={
            "full_name": "Neha Patel",
            "email": "neha@example.com",
            "location": "New York, NY",
            "total_experience": 6.5,
            "target_role": "Full Stack Developer",
            "technical_skills": ["React", "TypeScript", "Python", "FastAPI", "PostgreSQL"],
        },
    )
    cid = c_resp.json()["id"]

    r_resp = client.post(
        "/api/recruiters",
        json={
            "recruiter_name": "Sam Hiring",
            "recruiter_email": "sam@nycstaff.com",
            "company": "NYC Staff",
            "location": "New York",
            "job_role": "Full Stack Developer",
            "job_description": "C2C Full Stack Developer with React, Python, FastAPI in New York.",
            "candidate_id": cid,
        },
    )
    rid = r_resp.json()["id"]
    jid = client.get(f"/api/candidates/{cid}/jobs").json()[0]["id"]
    return cid, rid, jid


def test_email_draft_approval_sending_followup_reply_and_analytics(client, db_session):
    cid, rid, jid = _setup_pipeline(client)

    # 1. Generate draft
    draft_resp = client.post(
        "/api/outreach/generate",
        json={"candidate_id": cid, "recruiter_id": rid, "job_post_id": jid, "ai_provider": "mock"},
    )
    assert draft_resp.status_code == 201
    oid = draft_resp.json()["id"]
    assert draft_resp.json()["approval_status"] == "pending"

    # 2. Sending BEFORE approval must fail with 403
    unapproved_send = client.post(f"/api/outreach/{oid}/send")
    assert unapproved_send.status_code == 403

    # 3. Approve outreach
    app_resp = client.post(f"/api/outreach/{oid}/approve", json={"approved": True})
    assert app_resp.status_code == 200
    assert app_resp.json()["approval_status"] == "approved"

    # 4. Send approved outreach (uses MockEmailTransport from conftest)
    send_resp = client.post(f"/api/outreach/{oid}/send")
    assert send_resp.status_code == 200
    sent = send_resp.json()
    assert sent["status"] == "Sent"
    assert sent["message_id"] is not None
    assert len(MockEmailTransport.sent_messages) == 1

    # 5. Duplicate send blocked
    dup_send = client.post(f"/api/outreach/{oid}/send")
    assert dup_send.status_code == 400

    # 6. Follow-up eligibility: initially not due because next_follow_up_at is +7 days
    out_obj = db_session.query(Outreach).filter(Outreach.id == oid).first()
    fu_service = FollowUpService(db_session)
    ok_now, _ = fu_service.check_eligibility(out_obj, ignore_timer=False)
    assert ok_now is False

    # Move next_follow_up_at to past and verify eligibility
    out_obj.next_follow_up_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.commit()
    eligible = client.get("/api/followups/eligible").json()
    assert len(eligible) == 1

    # Generate, approve, and send threaded follow-up
    fu_gen = client.post("/api/followups/generate", json={"outreach_id": oid, "ai_provider": "mock"})
    assert fu_gen.status_code == 201
    fid = fu_gen.json()["id"]
    assert fu_gen.json()["in_reply_to"] == sent["message_id"]

    assert client.post(f"/api/followups/{fid}/send").status_code == 403  # requires approval
    assert client.post(f"/api/followups/{fid}/approve").status_code == 200
    fu_sent = client.post(f"/api/followups/{fid}/send")
    assert fu_sent.status_code == 200
    assert fu_sent.json()["status"] == "sent"

    # 7. Simulate inbound reply & check analytics Reply Rate = (1 / 1) * 100 = 100%
    rep_resp = client.post(
        "/api/replies/simulate-inbound",
        json={"outreach_id": oid, "body_text": "Yes, please send Neha's rate and interview slots."},
    )
    assert rep_resp.status_code == 200
    assert rep_resp.json()["matched_replies"] == 1
    assert rep_resp.json()["opt_outs_detected"] == 0

    # After reply, follow-up eligibility must be False
    db_session.refresh(out_obj)
    ok_after_reply, _ = fu_service.check_eligibility(out_obj, ignore_timer=True)
    assert ok_after_reply is False

    # 8. Analytics verification
    analytics = client.get("/api/analytics/overview").json()
    assert analytics["kpis"]["total_candidates"] == 1
    assert analytics["kpis"]["emails_sent"] == 1
    assert analytics["kpis"]["replies_received"] == 1
    assert analytics["kpis"]["reply_rate"] == 100.0

    # CSV and HTML reports
    assert client.get("/api/analytics/report/csv").status_code == 200
    assert "Reply Rate (%)" in client.get("/api/analytics/report/csv").text
    assert client.get("/api/analytics/report/html").status_code == 200


def test_opt_out_reply_updates_recruiter_consent(client):
    cid, rid, jid = _setup_pipeline(client)
    oid = client.post(
        "/api/outreach/generate",
        json={"candidate_id": cid, "recruiter_id": rid, "job_post_id": jid, "ai_provider": "mock"},
    ).json()["id"]
    client.post(f"/api/outreach/{oid}/approve", json={"approved": True})
    client.post(f"/api/outreach/{oid}/send")

    rep = client.post(
        "/api/replies/simulate-inbound",
        json={"outreach_id": oid, "body_text": "Please unsubscribe and remove me from your list."},
    )
    assert rep.status_code == 200
    assert rep.json()["opt_outs_detected"] == 1

    recs = client.get("/api/recruiters").json()
    assert recs[0]["consent_status"] == "opted_out"
