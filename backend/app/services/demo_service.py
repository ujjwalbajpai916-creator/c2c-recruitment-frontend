"""Optional demo data seeder and cleaner (all demo records are explicitly flagged is_demo=True)."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.email_reply import EmailReply
from app.models.follow_up import FollowUp
from app.models.job_post import JobPost
from app.models.outreach import Outreach
from app.models.recruiter import Recruiter
from app.models.resume import Resume
from app.repositories.audit_repo import AuditRepository


def seed_demo_dataset(db: Session, actor: str = "system") -> dict:
    """Populate clearly labelled demo candidates, recruiters, jobs, outreach, and replies."""
    existing_demo = db.query(Candidate).filter(Candidate.is_demo.is_(True)).count()
    if existing_demo > 0:
        return {"message": "Demo dataset is already loaded", "created": False}

    now = datetime.now(timezone.utc)

    c1 = Candidate(
        full_name="Aarav Mehta (DEMO)",
        email="aarav.mehta.demo@example.com",
        phone="+1-469-555-0142",
        location="Dallas, TX",
        linkedin_profile="https://linkedin.com/in/aarav-mehta-demo",
        total_experience=8.5,
        target_role="Java Developer",
        technical_skills=["Java", "Spring Boot", "Microservices", "Kafka", "PostgreSQL", "AWS", "Docker", "Kubernetes", "REST API"],
        work_authorization="H1B (C2C Ready)",
        relocation_preference="Open to Relocate / Remote",
        availability="Immediate",
        summary_bio="Senior Java Microservices Engineer with 8.5 years building distributed fintech and healthcare platforms on AWS.",
        is_demo=True,
    )
    c2 = Candidate(
        full_name="Elena Rostova (DEMO)",
        email="elena.rostova.demo@example.com",
        phone="+1-312-555-0188",
        location="Chicago, IL",
        linkedin_profile="https://linkedin.com/in/elena-rostova-demo",
        total_experience=7.0,
        target_role="Python Developer",
        technical_skills=["Python", "FastAPI", "Django", "PostgreSQL", "Redis", "Docker", "AWS", "Pytest", "React"],
        work_authorization="US Citizen",
        relocation_preference="Remote / Chicago",
        availability="2 Weeks",
        summary_bio="Senior Python & FastAPI Backend Engineer specializing in high-throughput APIs and data pipelines.",
        is_demo=True,
    )
    db.add_all([c1, c2])
    db.flush()

    r1 = Recruiter(
        recruiter_name="Sarah Jenkins",
        recruiter_email="sarah.jenkins.demo@apexstaffing.example.com",
        company="Apex Tech Staffing",
        location="Dallas, TX",
        source="authorized_partner_csv",
        consent_status="consented",
        is_demo=True,
    )
    r2 = Recruiter(
        recruiter_name="Marcus Vance",
        recruiter_email="marcus.vance.demo@horizonc2c.example.com",
        company="Horizon C2C Partners",
        location="Chicago, IL",
        source="manual",
        consent_status="consented",
        is_demo=True,
    )
    r3 = Recruiter(
        recruiter_name="Priya Nair",
        recruiter_email="priya.nair.demo@bayareatalent.example.com",
        company="Bay Area Talent Group",
        location="California",
        source="authorized_partner_csv",
        consent_status="consented",
        is_demo=True,
    )
    db.add_all([r1, r2, r3])
    db.flush()

    j1 = JobPost(
        recruiter_id=r1.id,
        candidate_id=c1.id,
        job_role="Senior Java Developer (C2C)",
        job_description="Looking for a Senior Java Developer (8+ years) with Spring Boot, Microservices, Kafka, PostgreSQL, AWS, and Docker for a 12-month C2C contract in Dallas, TX.",
        location="Dallas, TX",
        source="authorized_partner_csv",
        qualification_status="accepted",
        extracted_keywords=["Java", "Spring Boot", "Microservices", "Kafka", "PostgreSQL", "AWS", "Docker"],
        is_demo=True,
    )
    j2 = JobPost(
        recruiter_id=r2.id,
        candidate_id=c2.id,
        job_role="Python Backend Developer",
        job_description="12-month C2C contract in Chicago, IL for a Python Developer (6+ years) with FastAPI, PostgreSQL, Redis, AWS, and Pytest.",
        location="Chicago, IL",
        source="manual",
        qualification_status="accepted",
        extracted_keywords=["Python", "FastAPI", "PostgreSQL", "Redis", "AWS", "Pytest"],
        is_demo=True,
    )
    j3 = JobPost(
        recruiter_id=r3.id,
        candidate_id=c1.id,
        job_role="Full Stack Java / React Developer",
        job_description="C2C opportunity in California (Hybrid) for Java, Spring Boot, React, TypeScript, and Kubernetes.",
        location="California",
        source="authorized_partner_csv",
        qualification_status="qualified",
        extracted_keywords=["Java", "Spring Boot", "React", "TypeScript", "Kubernetes"],
        is_demo=True,
    )
    db.add_all([j1, j2, j3])
    db.flush()

    res1 = Resume(
        candidate_id=c1.id,
        job_post_id=j1.id,
        version_type="customized",
        title="Aarav Mehta (DEMO) - Senior Java Developer",
        original_text=c1.summary_bio,
        parsed_sections={"summary": c1.summary_bio, "skills": c1.technical_skills},
        customized_data={
            "rewritten_summary": "Senior Java Microservices Engineer (8.5+ yrs) specializing in Spring Boot, Kafka, PostgreSQL, and AWS cloud-native architectures.",
            "rewritten_skills": c1.technical_skills,
            "matched_keywords": ["Java", "Spring Boot", "Microservices", "Kafka", "PostgreSQL", "AWS", "Docker"],
            "missing_keywords": [],
            "recommendations": ["All core JD keywords verified in candidate profile."],
        },
        matched_keywords=["Java", "Spring Boot", "Microservices", "Kafka", "PostgreSQL", "AWS", "Docker"],
        missing_keywords=[],
        match_score=100.0,
        ai_provider="mock",
        ai_model="demo-seed",
        approval_status="approved",
        approved_by=actor,
        approved_at=now - timedelta(days=9),
    )
    db.add(res1)
    db.flush()

    o1 = Outreach(
        candidate_id=c1.id,
        recruiter_id=r1.id,
        job_post_id=j1.id,
        resume_id=res1.id,
        subject="Senior Java Developer – C2C Opportunity – Aarav Mehta (DEMO)",
        body_text="Hi Sarah,\n\nSharing Aarav Mehta's profile for your Senior Java Developer C2C role in Dallas, TX...",
        status="Replied",
        approval_status="approved",
        approved_by=actor,
        approved_at=now - timedelta(days=8),
        message_id="<demo-msg-1@c2crecruit.local>",
        thread_id="<demo-msg-1@c2crecruit.local>",
        sent_at=now - timedelta(days=8),
        delivery_status="sent",
        reply_detected_at=now - timedelta(days=6),
        is_demo=True,
    )
    o2 = Outreach(
        candidate_id=c2.id,
        recruiter_id=r2.id,
        job_post_id=j2.id,
        subject="Python Backend Developer – C2C Opportunity – Elena Rostova (DEMO)",
        body_text="Hi Marcus,\n\nSharing Elena Rostova's profile for your Python FastAPI C2C role in Chicago, IL...",
        status="Follow-up Due",
        approval_status="approved",
        approved_by=actor,
        approved_at=now - timedelta(days=8),
        message_id="<demo-msg-2@c2crecruit.local>",
        thread_id="<demo-msg-2@c2crecruit.local>",
        sent_at=now - timedelta(days=8),
        delivery_status="sent",
        next_follow_up_at=now - timedelta(days=1),
        is_demo=True,
    )
    db.add_all([o1, o2])
    db.flush()

    rep1 = EmailReply(
        outreach_id=o1.id,
        message_id="<demo-reply-1@apexstaffing.example.com>",
        in_reply_to="<demo-msg-1@c2crecruit.local>",
        references_header="<demo-msg-1@c2crecruit.local>",
        sender_email=r1.recruiter_email,
        subject="Re: Senior Java Developer – C2C Opportunity – Aarav Mehta (DEMO)",
        body_text="Thanks! Aarav's Spring Boot and Kafka background is a strong fit. Can he interview Thursday at 2 PM CST?",
        is_opt_out=False,
        received_at=now - timedelta(days=6),
    )
    fu1 = FollowUp(
        outreach_id=o2.id,
        sequence_number=1,
        scheduled_at=now,
        status="pending",
        subject="Re: Python Backend Developer – C2C Opportunity – Elena Rostova (DEMO)",
        body_text="Hi Marcus,\n\nFollowing up on Elena Rostova's profile for the Python Backend Developer C2C opportunity...",
        in_reply_to="<demo-msg-2@c2crecruit.local>",
        references_header="<demo-msg-2@c2crecruit.local>",
    )
    db.add_all([rep1, fu1])
    db.commit()

    AuditRepository(db).log(
        action="demo_data_seeded",
        entity_type="system",
        actor=actor,
        details={"candidates": 2, "recruiters": 3, "jobs": 3},
    )
    return {"message": "Clearly labelled demo dataset loaded", "created": True}


def clear_demo_dataset(db: Session, actor: str = "system") -> dict:
    """Remove all records flagged as is_demo=True."""
    deleted_outreach = db.query(Outreach).filter(Outreach.is_demo.is_(True)).delete(synchronize_session=False)
    deleted_jobs = db.query(JobPost).filter(JobPost.is_demo.is_(True)).delete(synchronize_session=False)
    deleted_recruiters = db.query(Recruiter).filter(Recruiter.is_demo.is_(True)).delete(synchronize_session=False)
    deleted_candidates = db.query(Candidate).filter(Candidate.is_demo.is_(True)).delete(synchronize_session=False)
    db.commit()
    AuditRepository(db).log(
        action="demo_data_cleared",
        entity_type="system",
        actor=actor,
        details={
            "candidates": deleted_candidates,
            "recruiters": deleted_recruiters,
            "jobs": deleted_jobs,
            "outreaches": deleted_outreach,
        },
    )
    return {"message": "Demo dataset cleared"}
