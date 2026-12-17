"""Resume ingestion, AI customization, truthful validation, DOCX/PDF export, and approval."""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import uuid

from sqlalchemy.orm import Session

from app.ai.service import AIService
from app.config import get_settings
from app.models.candidate import Candidate
from app.models.job_post import JobPost
from app.models.resume import Resume
from app.repositories.audit_repo import AuditRepository
from app.resume.generator import generate_customized_docx
from app.resume.matcher import calculate_skill_match, extract_jd_keywords
from app.resume.parser import extract_resume_text, parse_resume_sections
from app.resume.pdf_converter import convert_docx_to_pdf
from app.resume.validator import validate_customized_resume


class ResumeCustomizationService:
    """Orchestrates end-to-end resume parsing, AI tailoring, validation, and PDF generation."""

    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        self.ai_service = AIService(db)
        self.audit = AuditRepository(db)

    def ingest_original_resume(self, candidate: Candidate, file_path: Path, fmt: str, actor: str = "system") -> Resume:
        """Extract text & sections from an uploaded DOCX/PDF resume and save original Resume record."""
        raw_text = extract_resume_text(file_path)
        parsed = parse_resume_sections(raw_text)

        candidate.original_resume_path = str(file_path)
        candidate.resume_format = fmt
        if not candidate.technical_skills and parsed.get("skills"):
            candidate.technical_skills = parsed["skills"][:30]
        if not candidate.summary_bio and parsed.get("summary"):
            candidate.summary_bio = parsed["summary"]

        resume = Resume(
            candidate_id=candidate.id,
            version_type="original",
            title=f"Original Resume ({file_path.name})",
            original_text=raw_text,
            parsed_sections=parsed,
            customized_data={},
            matched_keywords=[],
            missing_keywords=[],
            match_score=100.0,
            docx_path=str(file_path) if fmt == "docx" else None,
            pdf_path=str(file_path) if fmt == "pdf" else None,
            approval_status="approved",
            approved_by=actor,
            approved_at=datetime.now(timezone.utc),
        )
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)

        self.audit.log(
            action="resume_uploaded",
            entity_type="resume",
            entity_id=resume.id,
            actor=actor,
            details={"candidate_id": candidate.id, "format": fmt, "filename": file_path.name},
        )
        return resume

    def _get_candidate_base_resume(self, candidate: Candidate) -> Tuple[str, Dict[str, Any], Optional[Path]]:
        orig = (
            self.db.query(Resume)
            .filter(Resume.candidate_id == candidate.id, Resume.version_type == "original")
            .order_by(Resume.created_at.desc())
            .first()
        )
        if orig:
            orig_docx = Path(orig.docx_path) if orig.docx_path else None
            return orig.original_text or "", orig.parsed_sections or {}, orig_docx

        # Synthesize structured baseline from candidate profile if no file uploaded yet
        synthetic_text = (
            f"{candidate.full_name}\n"
            f"Target Role: {candidate.target_role}\n"
            f"Summary: {candidate.summary_bio or ''}\n"
            f"Skills: {', '.join(candidate.technical_skills or [])}\n"
            f"Experience: {candidate.total_experience} years\n"
        )
        parsed = {
            "header": f"{candidate.full_name} | {candidate.email} | {candidate.location or ''}",
            "summary": candidate.summary_bio
            or f"{candidate.target_role} with {candidate.total_experience} years of software engineering experience.",
            "skills": list(candidate.technical_skills or []),
            "experience": [],
            "projects": [],
            "education": [],
            "certifications": [],
        }
        return synthetic_text, parsed, None

    def customize_resume_for_job(
        self,
        candidate_id: int,
        job_post_id: int,
        ai_provider: Optional[str] = None,
        ai_model: Optional[str] = None,
        actor: str = "system",
    ) -> Tuple[Resume, List[str]]:
        """Run full 11-step AI resume customization pipeline with anti-fabrication validation."""
        candidate = self.db.query(Candidate).filter(Candidate.id == candidate_id).first()
        if not candidate:
            raise ValueError(f"Candidate {candidate_id} not found")
        job_post = self.db.query(JobPost).filter(JobPost.id == job_post_id).first()
        if not job_post:
            raise ValueError(f"Job post {job_post_id} not found")

        original_text, parsed_sections, orig_docx_path = self._get_candidate_base_resume(candidate)
        jd_info = extract_jd_keywords(job_post.job_description, job_post.job_role)
        jd_keywords: List[str] = jd_info["keywords"]  # type: ignore[assignment]
        min_years: int = jd_info["min_years_experience"]  # type: ignore[assignment]

        match_score, matched_kw, missing_kw, score_breakdown = calculate_skill_match(
            candidate_skills=candidate.technical_skills or [],
            resume_text=original_text,
            jd_keywords=jd_keywords,
            candidate_experience=candidate.total_experience,
            min_years_required=min_years,
        )

        system_prompt = (
            "You are an ethical, senior C2C technical resume editor. "
            "Your strict rule: NEVER fabricate, invent, or exaggerate any skill, technology, employer, job title, "
            "dates, project, degree, or certification not explicitly present in the candidate's profile or original resume. "
            "Only rephrase, highlight, and reorder truthful existing experience to align with the target job description. "
            "Respond strictly with valid JSON containing keys: "
            "rewritten_summary (string), rewritten_experience (list of objects or strings), "
            "rewritten_projects (list of objects or strings), rewritten_skills (list of strings), "
            "matched_keywords (list of strings), missing_keywords (list of strings), recommendations (list of strings)."
        )
        user_prompt = json.dumps(
            {
                "candidate_profile": {
                    "full_name": candidate.full_name,
                    "target_role": candidate.target_role,
                    "total_experience": candidate.total_experience,
                    "verified_skills": candidate.technical_skills,
                    "summary_bio": candidate.summary_bio,
                },
                "original_resume_sections": parsed_sections,
                "target_job": {
                    "job_role": job_post.job_role,
                    "location": job_post.location,
                    "job_description": job_post.job_description[:4000],
                    "extracted_keywords": jd_keywords,
                },
                "transparent_skill_match": {
                    "score": match_score,
                    "matched_keywords": matched_kw,
                    "missing_keywords": missing_kw,
                },
            },
            indent=2,
        )

        ai_resp = self.ai_service.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            operation="resume_customize",
            preferred_provider=ai_provider,
            model_override=ai_model,
            context={
                "candidate_skills": candidate.technical_skills,
                "matched_keywords": matched_kw,
                "missing_keywords": missing_kw,
                "job_role": job_post.job_role,
                "target_role": candidate.target_role,
                "total_experience": candidate.total_experience,
                "summary_bio": candidate.summary_bio,
                "parsed_sections": parsed_sections,
            },
        )

        sanitized_data, warnings = validate_customized_resume(
            ai_output=ai_resp.parsed_json,
            candidate_skills=candidate.technical_skills or [],
            original_resume_text=original_text,
            candidate_bio=candidate.summary_bio or "",
        )
        sanitized_data["score_breakdown"] = score_breakdown
        sanitized_data["validation_warnings"] = warnings

        slug = f"cand_{candidate.id}_job_{job_post.id}_{uuid.uuid4().hex[:8]}"
        docx_out = self.settings.customized_resumes_dir / f"{slug}.docx"
        pdf_out = self.settings.customized_resumes_dir / f"{slug}.pdf"

        generate_customized_docx(
            output_path=docx_out,
            candidate_info={
                "full_name": candidate.full_name,
                "target_role": job_post.job_role or candidate.target_role,
                "location": candidate.location or "",
                "email": candidate.email,
                "phone": candidate.phone or "",
                "work_authorization": candidate.work_authorization,
            },
            customized_data=sanitized_data,
            parsed_sections=parsed_sections,
            original_docx_path=orig_docx_path,
        )
        convert_docx_to_pdf(docx_out, pdf_out)

        resume = Resume(
            candidate_id=candidate.id,
            job_post_id=job_post.id,
            version_type="customized",
            title=f"{candidate.full_name} - {job_post.job_role}",
            original_text=original_text,
            parsed_sections=parsed_sections,
            customized_data=sanitized_data,
            matched_keywords=sanitized_data.get("matched_keywords") or matched_kw,
            missing_keywords=sanitized_data.get("missing_keywords") or missing_kw,
            match_score=match_score,
            docx_path=str(docx_out),
            pdf_path=str(pdf_out),
            ai_provider=ai_resp.provider,
            ai_model=ai_resp.model,
            approval_status="pending",
        )
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)

        self.audit.log(
            action="resume_customized",
            entity_type="resume",
            entity_id=resume.id,
            actor=actor,
            details={
                "candidate_id": candidate.id,
                "job_post_id": job_post.id,
                "match_score": match_score,
                "ai_provider": ai_resp.provider,
                "warnings": warnings,
            },
        )
        return resume, warnings

    def approve_resume(self, resume_id: int, approved: bool, actor: str = "system") -> Resume:
        """Human approval gate before a customized resume can be attached to outreach."""
        resume = self.db.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            raise ValueError(f"Resume {resume_id} not found")
        resume.approval_status = "approved" if approved else "rejected"
        resume.approved_by = actor
        resume.approved_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(resume)

        self.audit.log(
            action="resume_approved" if approved else "resume_rejected",
            entity_type="resume",
            entity_id=resume.id,
            actor=actor,
        )
        return resume
