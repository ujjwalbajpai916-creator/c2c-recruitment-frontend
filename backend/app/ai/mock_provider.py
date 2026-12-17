"""Deterministic local fallback provider for testing and offline development."""

import json
from typing import Any, Dict, List, Optional

from app.ai.base import AIResponse, BaseAIProvider


class MockAIProvider(BaseAIProvider):
    """Generates truthful structured JSON solely from provided candidate/resume context."""

    provider_name = "mock"

    def __init__(self, api_key: str = "mock", model: str = "local-deterministic-v1", timeout_seconds: int = 5):
        super().__init__(api_key=api_key, model=model, timeout_seconds=timeout_seconds)

    @property
    def is_configured(self) -> bool:
        return True

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        operation: str = "generic",
        context: Optional[Dict[str, Any]] = None,
    ) -> AIResponse:
        ctx = context or {}
        if operation == "resume_customize":
            data = self._mock_resume_customize(ctx)
        elif operation == "email_generate":
            data = self._mock_email_generate(ctx)
        elif operation == "followup_generate":
            data = self._mock_followup_generate(ctx)
        elif operation == "jd_analyze":
            data = self._mock_jd_analyze(ctx)
        else:
            data = {"status": "ok", "message": "Mock AI response"}

        raw = json.dumps(data)
        return AIResponse(
            provider=self.provider_name,
            model=self.model,
            raw_text=raw,
            parsed_json=data,
            prompt_tokens=max(1, len(user_prompt) // 4),
            completion_tokens=max(1, len(raw) // 4),
            total_tokens=max(2, (len(user_prompt) + len(raw)) // 4),
            latency_ms=12,
        )

    def _mock_resume_customize(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        skills: List[str] = list(ctx.get("candidate_skills") or [])
        matched: List[str] = list(ctx.get("matched_keywords") or [])
        missing: List[str] = list(ctx.get("missing_keywords") or [])
        role = ctx.get("job_role") or ctx.get("target_role") or "Software Engineer"
        exp_years = ctx.get("total_experience", 0)
        sections = ctx.get("parsed_sections") or {}

        # Prioritize matched skills first while keeping only candidate's real skills
        matched_lower = {m.lower() for m in matched}
        ordered_skills = [s for s in skills if s.lower() in matched_lower] + [
            s for s in skills if s.lower() not in matched_lower
        ]

        orig_summary = sections.get("summary") or ctx.get("summary_bio") or ""
        top_skills_str = ", ".join(ordered_skills[:6]) if ordered_skills else "software engineering"
        if orig_summary:
            rewritten_summary = (
                f"{orig_summary.strip()} Focused on {role} engagements leveraging verified "
                f"experience in {top_skills_str}."
            )
        else:
            rewritten_summary = (
                f"{role} with {exp_years} years of experience delivering enterprise solutions "
                f"using {top_skills_str}."
            )

        raw_exp = sections.get("experience") or []
        rewritten_experience = []
        if isinstance(raw_exp, list):
            for item in raw_exp:
                if isinstance(item, dict):
                    rewritten_experience.append(item)
                else:
                    rewritten_experience.append({"description": str(item)})
        elif isinstance(raw_exp, str) and raw_exp.strip():
            rewritten_experience.append({"description": raw_exp.strip()})

        raw_projects = sections.get("projects") or []
        rewritten_projects = []
        if isinstance(raw_projects, list):
            for item in raw_projects:
                if isinstance(item, dict):
                    rewritten_projects.append(item)
                else:
                    rewritten_projects.append({"description": str(item)})
        elif isinstance(raw_projects, str) and raw_projects.strip():
            rewritten_projects.append({"description": raw_projects.strip()})

        recommendations = []
        if missing:
            recommendations.append(
                f"Review job keywords not present in candidate's profile ({', '.join(missing[:5])}); "
                "do not add unverified skills."
            )
        recommendations.append("Verify customized bullet alignment with candidate's original employment history.")

        return {
            "rewritten_summary": rewritten_summary,
            "rewritten_experience": rewritten_experience,
            "rewritten_projects": rewritten_projects,
            "rewritten_skills": ordered_skills,
            "matched_keywords": matched,
            "missing_keywords": missing,
            "recommendations": recommendations,
        }

    def _mock_email_generate(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        recruiter_name = ctx.get("recruiter_name") or "Hiring Team"
        company = ctx.get("recruiter_company") or "your organization"
        candidate_name = ctx.get("candidate_name") or "Candidate"
        job_role = ctx.get("job_role") or ctx.get("target_role") or "Contract Developer"
        exp = ctx.get("total_experience", 0)
        skills = ", ".join((ctx.get("matched_skills") or ctx.get("candidate_skills") or [])[:5])
        work_auth = ctx.get("work_authorization") or "Authorized to work in the US"
        availability = ctx.get("availability") or "Immediate"

        subject = f"{job_role} – C2C Opportunity – {candidate_name}"
        body_text = (
            f"Hi {recruiter_name},\n\n"
            f"I hope you are doing well. I am reaching out regarding the {job_role} C2C opportunity "
            f"with {company}.\n\n"
            f"I would like to share the profile of {candidate_name}, who brings {exp} years of hands-on "
            f"experience in {skills or job_role}. Availability: {availability} | Work Authorization: {work_auth}.\n\n"
            f"I have attached {candidate_name}'s tailored resume for your review. Please let me know if you "
            f"would like to schedule an introductory call or share additional requirement details.\n\n"
            f"Best regards,\n{ctx.get('sender_name') or 'Recruitment Operations'}\n"
            f"(Reply 'unsubscribe' or 'opt out' at any time to stop receiving outreach emails.)"
        )
        return {"subject": subject, "body_text": body_text}

    def _mock_followup_generate(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        recruiter_name = ctx.get("recruiter_name") or "Hiring Team"
        candidate_name = ctx.get("candidate_name") or "Candidate"
        job_role = ctx.get("job_role") or "Contract Opportunity"
        orig_subject = ctx.get("original_subject") or f"{job_role} – C2C Opportunity"
        seq = ctx.get("sequence_number", 1)

        subject = orig_subject if orig_subject.lower().startswith("re:") else f"Re: {orig_subject}"
        body_text = (
            f"Hi {recruiter_name},\n\n"
            f"Following up (#{seq}) on my previous note regarding the {job_role} C2C requirement "
            f"and {candidate_name}'s profile.\n\n"
            f"{candidate_name} remains available for immediate C2C interviews. Please let me know if the "
            f"position is still open or if you need any additional details.\n\n"
            f"Best regards,\n{ctx.get('sender_name') or 'Recruitment Operations'}"
        )
        return {"subject": subject, "body_text": body_text}

    def _mock_jd_analyze(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        keywords = ctx.get("extracted_keywords") or []
        return {
            "keywords": keywords,
            "summary": f"Role requires experience with {', '.join(keywords[:8])}" if keywords else "General C2C role",
        }
