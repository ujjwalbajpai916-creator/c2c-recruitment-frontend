"""Extract text and structured sections from DOCX and PDF resumes."""

import re
from pathlib import Path
from typing import Any, Dict, List

from docx import Document
from pypdf import PdfReader

SECTION_HEADINGS = {
    "summary": [
        "professional summary",
        "summary",
        "profile",
        "career summary",
        "executive summary",
        "objective",
        "about me",
    ],
    "skills": [
        "technical skills",
        "skills",
        "core competencies",
        "technologies",
        "tech stack",
        "skills & tools",
    ],
    "experience": [
        "work experience",
        "professional experience",
        "experience",
        "employment history",
        "career history",
    ],
    "projects": [
        "project experience",
        "projects",
        "key projects",
        "selected projects",
    ],
    "education": [
        "education",
        "academic background",
        "qualifications",
    ],
    "certifications": [
        "certifications",
        "licenses & certifications",
        "certificates",
        "credentials",
    ],
}


def _match_section(line: str) -> str | None:
    normalized = re.sub(r"[:\-–—|_]+$", "", line.strip()).strip().lower()
    if not normalized or len(normalized) > 60:
        return None
    for key, variants in SECTION_HEADINGS.items():
        if normalized in variants:
            return key
    return None


def extract_text_from_docx(path: Path) -> str:
    """Extract readable text from paragraphs and tables in a DOCX file."""
    doc = Document(str(path))
    lines: List[str] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            lines.append(text)
    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                lines.append(" | ".join(dict.fromkeys(row_cells)))
    return "\n".join(lines)


def extract_text_from_pdf(path: Path) -> str:
    """Extract text page by page from a PDF file."""
    reader = PdfReader(str(path))
    pages = []
    for page in reader.pages:
        txt = page.extract_text() or ""
        if txt.strip():
            pages.append(txt.strip())
    return "\n".join(pages)


def extract_resume_text(path: Path) -> str:
    """Extract raw text from either DOCX or PDF resume."""
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return extract_text_from_docx(path)
    if suffix == ".pdf":
        return extract_text_from_pdf(path)
    raise ValueError(f"Unsupported resume format: {suffix}")


def parse_resume_sections(raw_text: str) -> Dict[str, Any]:
    """Identify standard resume sections from extracted text."""
    sections: Dict[str, List[str]] = {
        "header": [],
        "summary": [],
        "skills": [],
        "experience": [],
        "projects": [],
        "education": [],
        "certifications": [],
    }
    current = "header"
    for line in raw_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        matched = _match_section(stripped)
        if matched:
            current = matched
            continue
        sections[current].append(stripped)

    skills_list: List[str] = []
    for sline in sections["skills"]:
        parts = [p.strip(" •-*|\t") for p in re.split(r"[,;|/•]", sline)]
        skills_list.extend([p for p in parts if p and len(p) <= 50])

    return {
        "header": "\n".join(sections["header"]),
        "summary": "\n".join(sections["summary"]),
        "skills": list(dict.fromkeys(skills_list)) if skills_list else sections["skills"],
        "skills_raw": "\n".join(sections["skills"]),
        "experience": sections["experience"],
        "projects": sections["projects"],
        "education": sections["education"],
        "certifications": sections["certifications"],
    }
