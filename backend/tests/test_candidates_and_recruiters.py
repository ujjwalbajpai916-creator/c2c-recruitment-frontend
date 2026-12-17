"""Tests for Candidate CRUD, Recruiter CRUD, CSV import review, duplicate detection, and job filtering."""

import io
from docx import Document


def _make_sample_docx_bytes() -> bytes:
    doc = Document()
    doc.add_paragraph("John Doe")
    doc.add_paragraph("Professional Summary")
    doc.add_paragraph("Senior Java Developer with 8 years of Spring Boot and AWS experience.")
    doc.add_paragraph("Technical Skills")
    doc.add_paragraph("Java, Spring Boot, Microservices, PostgreSQL, AWS, Docker")
    doc.add_paragraph("Work Experience")
    doc.add_paragraph("Senior Java Engineer at Acme Corp (2020 - Present): Built REST APIs.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_candidate_crud_and_resume_upload(client):
    create_resp = client.post(
        "/api/candidates",
        json={
            "full_name": "John Doe",
            "email": "john.doe@example.com",
            "phone": "+1-555-0100",
            "location": "Dallas, TX",
            "total_experience": 8.0,
            "target_role": "Java Developer",
            "technical_skills": ["Java", "Spring Boot", "PostgreSQL", "AWS"],
            "work_authorization": "US Citizen",
            "relocation_preference": "Remote",
            "availability": "Immediate",
        },
    )
    assert create_resp.status_code == 201
    cand = create_resp.json()
    cid = cand["id"]
    assert cand["full_name"] == "John Doe"

    # Duplicate candidate email check
    dup_resp = client.post(
        "/api/candidates",
        json={
            "full_name": "John Duplicate",
            "email": "john.doe@example.com",
            "target_role": "Java Developer",
        },
    )
    assert dup_resp.status_code == 409

    # Upload DOCX resume
    docx_bytes = _make_sample_docx_bytes()
    up_resp = client.post(
        f"/api/candidates/{cid}/upload-resume",
        files={"file": ("john_resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert up_resp.status_code == 200
    assert up_resp.json()["version_type"] == "original"
    assert "Java" in up_resp.json()["parsed_sections"]["skills"]

    # Update & Delete
    upd_resp = client.put(f"/api/candidates/{cid}", json={"availability": "1 Week"})
    assert upd_resp.status_code == 200
    assert upd_resp.json()["availability"] == "1 Week"

    del_resp = client.delete(f"/api/candidates/{cid}")
    assert del_resp.status_code == 200
    assert client.get(f"/api/candidates/{cid}").status_code == 404


def test_recruiter_crud_csv_import_duplicate_and_filtering(client):
    # Create candidate first
    c_resp = client.post(
        "/api/candidates",
        json={
            "full_name": "Priya Sharma",
            "email": "priya@example.com",
            "target_role": "Python Developer",
            "technical_skills": ["Python", "FastAPI", "PostgreSQL"],
        },
    )
    cid = c_resp.json()["id"]

    # Manual recruiter create
    r_resp = client.post(
        "/api/recruiters",
        json={
            "recruiter_name": "Alice Recruiter",
            "recruiter_email": "alice@staffing.com",
            "company": "Staffing Inc",
            "location": "Dallas, TX",
            "job_role": "Python Developer",
            "job_description": "Seeking Python Developer with FastAPI and PostgreSQL in Dallas, TX.",
            "candidate_id": cid,
        },
    )
    assert r_resp.status_code == 201
    rid = r_resp.json()["id"]

    # Duplicate manual recruiter blocked
    r_dup = client.post(
        "/api/recruiters",
        json={"recruiter_name": "Alice Dup", "recruiter_email": "ALICE@staffing.com"},
    )
    assert r_dup.status_code == 409

    # CSV preview with 1 qualified, 1 duplicate, 1 excluded hotlist, 1 invalid email
    csv_content = (
        "recruiter_name,recruiter_email,company,job_role,job_description,location\n"
        "Bob Lead,bob@techc2c.com,TechC2C,Java Developer,C2C Java Spring Boot role in Texas,Texas\n"
        "Alice Dup,alice@staffing.com,Staffing Inc,Python Developer,Duplicate email test,Dallas\n"
        "Spam Bench,bench@hotlist.com,BenchCo,Available Consultants,Hotlist bench marketing list,USA\n"
        "Bad Email,not-an-email,BadCo,React Developer,React C2C role,New York\n"
    ).encode("utf-8")

    prev_resp = client.post(
        "/api/recruiters/import/preview",
        files={"file": ("leads.csv", csv_content, "text/csv")},
    )
    assert prev_resp.status_code == 200
    preview = prev_resp.json()
    assert preview["total_rows"] == 4
    assert preview["duplicate_rows"] == 1
    assert preview["qualified_rows"] == 1
    assert preview["rows"][0]["qualification_status"] == "qualified"
    assert preview["rows"][1]["is_duplicate"] is True
    assert preview["rows"][2]["qualification_status"] == "excluded"
    assert preview["rows"][3]["email_valid"] is False

    # Commit accepted rows
    commit_resp = client.post(
        "/api/recruiters/import/commit",
        json={"candidate_id": cid, "rows": preview["rows"]},
    )
    assert commit_resp.status_code == 200
    committed = commit_resp.json()
    assert committed["imported_recruiters"] == 1
    assert committed["imported_jobs"] == 1

    # Verify update consent -> opted_out
    opt_resp = client.put(f"/api/recruiters/{rid}", json={"consent_status": "opted_out"})
    assert opt_resp.status_code == 200
    assert opt_resp.json()["consent_status"] == "opted_out"
