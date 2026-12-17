"""Job description keyword extraction and transparent skill-match scoring."""

import re
from typing import Dict, List, Tuple

KNOWN_TECH_KEYWORDS = [
    # Languages
    "Java", "Python", "JavaScript", "TypeScript", "Go", "Golang", "C#", "C++", "Scala", "SQL", "Ruby", "Kotlin",
    # Backend & Frameworks
    "Spring Boot", "Spring", "Hibernate", "FastAPI", "Django", "Flask", "Node.js", "Express", ".NET",
    "Microservices", "REST API", "GraphQL", "gRPC", "Kafka", "RabbitMQ", "Celery",
    # Frontend
    "React", "React.js", "Angular", "Vue", "Next.js", "Redux", "Tailwind CSS", "HTML5", "CSS3",
    # Data & AI
    "Pandas", "NumPy", "Scikit-learn", "TensorFlow", "PyTorch", "Spark", "PySpark", "Airflow", "Snowflake",
    "Databricks", "ETL", "Machine Learning", "NLP", "LLM", "RAG", "LangChain",
    # Databases
    "PostgreSQL", "MySQL", "Oracle", "MongoDB", "Redis", "Elasticsearch", "DynamoDB", "SQL Server",
    # Cloud & DevOps
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Jenkins", "GitHub Actions", "CI/CD", "Linux",
    # Testing & Tools
    "Pytest", "JUnit", "Mockito", "Selenium", "Playwright", "Git", "Maven", "Gradle", "Jira", "Agile", "Scrum",
]


def extract_jd_keywords(job_description: str, job_role: str = "") -> Dict[str, object]:
    """Extract technical keywords and experience requirements from a job description."""
    combined = f"{job_role}\n{job_description}".strip()
    lower = combined.lower()

    found: List[str] = []
    for kw in KNOWN_TECH_KEYWORDS:
        pattern = r"(?<![A-Za-z0-9])" + re.escape(kw.lower()) + r"(?![A-Za-z0-9])"
        if re.search(pattern, lower):
            found.append(kw)

    exp_matches = re.findall(r"(\d+)\s*\+?\s*(?:years?|yrs?)", lower)
    min_years = max((int(x) for x in exp_matches), default=0)

    return {
        "keywords": found,
        "min_years_experience": min_years,
    }


def calculate_skill_match(
    candidate_skills: List[str],
    resume_text: str,
    jd_keywords: List[str],
    candidate_experience: float = 0.0,
    min_years_required: int = 0,
) -> Tuple[float, List[str], List[str], Dict[str, object]]:
    """Compute a transparent, explainable skill match score (0-100)."""
    candidate_skills_lower = {s.strip().lower(): s.strip() for s in candidate_skills if s.strip()}
    resume_lower = (resume_text or "").lower()

    if not jd_keywords:
        score = 70.0 if candidate_skills_lower else 50.0
        return score, list(candidate_skills_lower.values()), [], {
            "formula": "No explicit technical keywords detected in JD; baseline profile alignment applied.",
            "keyword_ratio": 1.0,
            "experience_bonus": 0.0,
        }

    matched: List[str] = []
    missing: List[str] = []

    for kw in jd_keywords:
        kw_l = kw.lower()
        in_profile = any(kw_l == cs or kw_l in cs or cs in kw_l for cs in candidate_skills_lower)
        in_resume = bool(re.search(r"(?<![a-z0-9])" + re.escape(kw_l) + r"(?![a-z0-9])", resume_lower))
        if in_profile or in_resume:
            matched.append(kw)
        else:
            missing.append(kw)

    keyword_ratio = len(matched) / len(jd_keywords)
    keyword_score = keyword_ratio * 85.0

    if min_years_required <= 0:
        exp_score = 15.0
    elif candidate_experience >= min_years_required:
        exp_score = 15.0
    elif candidate_experience > 0:
        exp_score = round(15.0 * (candidate_experience / min_years_required), 2)
    else:
        exp_score = 0.0

    total = round(min(100.0, keyword_score + exp_score), 1)
    breakdown = {
        "formula": "85% Keyword Overlap + 15% Experience Requirement Alignment",
        "matched_count": len(matched),
        "total_jd_keywords": len(jd_keywords),
        "keyword_score": round(keyword_score, 1),
        "experience_score": round(exp_score, 1),
        "min_years_required": min_years_required,
        "candidate_experience": candidate_experience,
    }
    return total, matched, missing, breakdown
