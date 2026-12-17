"""Tests for AI JSON parsing, truthful resume customization, DOCX/PDF generation, and approval."""

import io
from pathlib import Path

from docx import Document

from app.ai.base import AIProviderError, extract_json_object
from app.resume.validator import validate_customized_resume


def test_ai_json_response_parsing():
    raw = '```json\n{"rewritten_summary": "Experienced Java dev", "rewritten_skills": ["Java"]}\n```'
    parsed = extract_json_object(raw)
    assert parsed["rewritten_summary"] == "Experienced Java dev"

    try:
        extract_json_object("not valid json at all")
        assert False, "Expected AIProviderError"
    except AIProviderError:
        pass


def test_anti_fabrication_validator_strips_invented_skills():
    ai_out = {
        "rewritten_summary": "Java Developer",
        "rewritten_skills": ["Java", "Spring Boot", "Rust", "Blockchain"],
        "matched_keywords": ["Java"],
        "missing_keywords": ["Kubernetes"],
        "recommendations": [],
    }
    sanitized, warnings = validate_customized_resume(
        ai_output=ai_out,
        candidate_skills=["Java", "Spring Boot"],
        original_resume_text="Built microservices using Java and Spring Boot on AWS.",
    )
    assert "Java" in sanitized["rewritten_skills"]
    assert "Rust" not in sanitized["rewritten_skills"]
    assert "Blockchain" not in sanitized["rewritten_skills"]
    assert len(warnings) == 1


def test_resume_customization_docx_pdf_generation_and_approval(client):
    c_resp = client.post(
        "/api/candidates",
        json={
            "full_name": "Vikram Rao",
            "email": "vikram@example.com",
            "location": "Austin, TX",
            "total_experience": 9.0,
            "target_role": "Java Developer",
            "technical_skills": ["Java", "Spring Boot", "Kafka", "PostgreSQL", "AWS"],
            "summary_bio": "Java engineer with 9 years building Spring Boot and Kafka services.",
        },
    )
    cid = c_resp.json()["id"]

    # Upload original DOCX
    doc = Document()
    doc.add_paragraph("Vikram Rao")
    doc.add_paragraph("Professional Summary")
    doc.add_paragraph("Java engineer with 9 years building Spring Boot and Kafka services.")
    doc.add_paragraph("Technical Skills")
    doc.add_paragraph("Java, Spring Boot, Kafka, PostgreSQL, AWS")
    buf = io.BytesIO()
    doc.save(buf)
    client.post(
        f"/api/candidates/{cid}/upload-resume",
        files={"file": ("vikram.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )

    r_resp = client.post(
        "/api/recruiters",
        json={
            "recruiter_name": "Jane HR",
            "recruiter_email": "jane@recruit.com",
            "location": "Texas",
            "job_role": "Java Developer",
            "job_description": "Need 7+ years Java, Spring Boot, Kafka, PostgreSQL, AWS, and Docker in Texas.",
            "candidate_id": cid,
        },
    )
    assert r_resp.status_code == 201
    jobs = client.get(f"/api/candidates/{cid}/jobs").json()
    jid = jobs[0]["id"]

    cust_resp = client.post(
        "/api/resumes/customize",
        json={"candidate_id": cid, "job_post_id": jid, "ai_provider": "mock"},
    )
    assert cust_resp.status_code == 201
    res = cust_resp.json()
    rid = res["id"]
    assert res["approval_status"] == "pending"
    assert res["match_score"] > 0
    assert "Java" in res["matched_keywords"]
    assert "Docker" in res["missing_keywords"]
    assert Path(res["docx_path"]).exists()
    assert Path(res["pdf_path"]).exists()

    # Download DOCX and PDF endpoints
    assert client.get(f"/api/resumes/{rid}/download/docx").status_code == 200
    pdf_dl = client.get(f"/api/resumes/{rid}/download/pdf")
    assert pdf_dl.status_code == 200
    assert pdf_dl.content.startswith(b"%PDF")

    # Approve customized resume
    app_resp = client.post(f"/api/resumes/{rid}/approve", json={"approved": True})
    assert app_resp.status_code == 200
    assert app_resp.json()["approval_status"] == "approved"
