"""Validate AI-customized resume data against original candidate profile to prevent fabrication."""

from typing import Any, Dict, List, Tuple


def validate_customized_resume(
    ai_output: Dict[str, Any],
    candidate_skills: List[str],
    original_resume_text: str,
    candidate_bio: str = "",
) -> Tuple[Dict[str, Any], List[str]]:
    """Ensure no unverified skills or fabricated claims slip into customized resume output."""
    warnings: List[str] = []
    source_corpus = f"{' '.join(candidate_skills)}\n{original_resume_text}\n{candidate_bio}".lower()
    verified_skills_lower = {s.strip().lower() for s in candidate_skills if s.strip()}

    raw_skills = ai_output.get("rewritten_skills") or []
    filtered_skills: List[str] = []
    removed_skills: List[str] = []

    for skill in raw_skills:
        s_str = str(skill).strip()
        if not s_str:
            continue
        s_low = s_str.lower()
        if s_low in verified_skills_lower or s_low in source_corpus:
            if s_str not in filtered_skills:
                filtered_skills.append(s_str)
        else:
            removed_skills.append(s_str)

    if removed_skills:
        warnings.append(
            f"Removed unverified skills not found in candidate profile or original resume: {', '.join(removed_skills)}"
        )

    # Ensure all original candidate skills remain represented if AI dropped everything
    if not filtered_skills:
        filtered_skills = list(candidate_skills)

    # Filter matched_keywords so only genuinely verified ones stay in matched
    raw_matched = ai_output.get("matched_keywords") or []
    verified_matched = [
        str(k).strip()
        for k in raw_matched
        if str(k).strip().lower() in source_corpus or str(k).strip().lower() in verified_skills_lower
    ]

    sanitized = {
        "rewritten_summary": str(ai_output.get("rewritten_summary") or "").strip(),
        "rewritten_experience": ai_output.get("rewritten_experience") or [],
        "rewritten_projects": ai_output.get("rewritten_projects") or [],
        "rewritten_skills": filtered_skills,
        "matched_keywords": verified_matched,
        "missing_keywords": [str(k).strip() for k in (ai_output.get("missing_keywords") or []) if str(k).strip()],
        "recommendations": [str(r).strip() for r in (ai_output.get("recommendations") or []) if str(r).strip()],
    }
    return sanitized, warnings
