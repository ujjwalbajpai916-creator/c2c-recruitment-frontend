"""Formatting-preserving DOCX resume generator."""

import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

from app.resume.parser import _match_section


def _replace_paragraph_preserving_style(paragraph, new_text: str) -> None:
    """Replace paragraph text while preserving the first run's font, size, color, and emphasis."""
    if not paragraph.runs:
        paragraph.text = new_text
        return
    first_run = paragraph.runs[0]
    first_run.text = new_text
    for extra_run in paragraph.runs[1:]:
        extra_run.text = ""


def _flatten_entries(entries: List[Any]) -> List[str]:
    lines: List[str] = []
    for item in entries:
        if isinstance(item, dict):
            title_parts = [item.get("title") or item.get("role") or "", item.get("company") or "", item.get("duration") or ""]
            header = " — ".join(p for p in title_parts if p)
            if header:
                lines.append(header)
            bullets = item.get("bullets") or item.get("highlights") or []
            if isinstance(bullets, list):
                for b in bullets:
                    lines.append(f"• {str(b).lstrip('•-* ')}")
            desc = item.get("description")
            if desc:
                lines.append(str(desc))
        else:
            lines.append(str(item))
    return lines


def generate_customized_docx(
    output_path: Path,
    candidate_info: Dict[str, Any],
    customized_data: Dict[str, Any],
    parsed_sections: Dict[str, Any],
    original_docx_path: Optional[Path] = None,
) -> Path:
    """Generate a customized DOCX, preserving original DOCX styling/tables/fonts when available."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if original_docx_path and original_docx_path.exists() and original_docx_path.suffix.lower() == ".docx":
        shutil.copy2(original_docx_path, output_path)
        doc = Document(str(output_path))
        _patch_existing_docx(doc, customized_data)
        doc.save(str(output_path))
        return output_path

    # Build a clean executive DOCX when original is PDF or profile-only
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.6)
        section.bottom_margin = Inches(0.6)
        section.left_margin = Inches(0.7)
        section.right_margin = Inches(0.7)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10.5)

    # Header
    name_p = doc.add_paragraph()
    name_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    name_p.paragraph_format.space_after = Pt(2)
    name_run = name_p.add_run(candidate_info.get("full_name", "Candidate"))
    name_run.bold = True
    name_run.font.size = Pt(18)
    name_run.font.color.rgb = RGBColor(15, 23, 42)

    contact_parts = [
        candidate_info.get("target_role", ""),
        candidate_info.get("location", ""),
        candidate_info.get("email", ""),
        candidate_info.get("phone", ""),
        candidate_info.get("work_authorization", ""),
    ]
    contact_p = doc.add_paragraph(" | ".join(p for p in contact_parts if p))
    contact_p.paragraph_format.space_after = Pt(8)
    for r in contact_p.runs:
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(71, 85, 105)

    def add_section_heading(title: str) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(title.upper())
        run.bold = True
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(30, 64, 175)

    # Summary
    summary = customized_data.get("rewritten_summary") or parsed_sections.get("summary") or ""
    if summary:
        add_section_heading("Professional Summary")
        p = doc.add_paragraph(summary)
        p.paragraph_format.space_after = Pt(4)

    # Skills
    skills = customized_data.get("rewritten_skills") or parsed_sections.get("skills") or []
    if skills:
        add_section_heading("Technical Skills")
        p = doc.add_paragraph(", ".join(str(s) for s in skills))
        p.paragraph_format.space_after = Pt(4)

    # Experience
    exp_lines = _flatten_entries(customized_data.get("rewritten_experience") or [])
    if not exp_lines:
        exp_lines = [str(x) for x in (parsed_sections.get("experience") or [])]
    if exp_lines:
        add_section_heading("Professional Experience")
        for line in exp_lines:
            p = doc.add_paragraph(line)
            p.paragraph_format.space_after = Pt(2)

    # Projects
    proj_lines = _flatten_entries(customized_data.get("rewritten_projects") or [])
    if not proj_lines:
        proj_lines = [str(x) for x in (parsed_sections.get("projects") or [])]
    if proj_lines:
        add_section_heading("Project Experience")
        for line in proj_lines:
            p = doc.add_paragraph(line)
            p.paragraph_format.space_after = Pt(2)

    # Education & Certifications
    education = parsed_sections.get("education") or []
    if education:
        add_section_heading("Education")
        for line in education:
            p = doc.add_paragraph(str(line))
            p.paragraph_format.space_after = Pt(2)

    certs = parsed_sections.get("certifications") or []
    if certs:
        add_section_heading("Certifications")
        for line in certs:
            p = doc.add_paragraph(str(line))
            p.paragraph_format.space_after = Pt(2)

    doc.save(str(output_path))
    return output_path


def _patch_existing_docx(doc: Document, customized_data: Dict[str, Any]) -> None:
    """Update Summary and Skills sections in-place inside an existing DOCX while preserving formatting."""
    section_indices: Dict[str, List[int]] = {}
    current_section: Optional[str] = None

    for idx, para in enumerate(doc.paragraphs):
        txt = para.text.strip()
        if not txt:
            continue
        matched = _match_section(txt)
        if matched:
            current_section = matched
            section_indices.setdefault(current_section, [])
            continue
        if current_section:
            section_indices.setdefault(current_section, []).append(idx)

    # Update Summary paragraphs in-place
    summary_text = customized_data.get("rewritten_summary", "").strip()
    if summary_text and section_indices.get("summary"):
        idxs = section_indices["summary"]
        _replace_paragraph_preserving_style(doc.paragraphs[idxs[0]], summary_text)
        for extra in idxs[1:]:
            _replace_paragraph_preserving_style(doc.paragraphs[extra], "")

    # Update Skills paragraphs or table cells in-place
    skills_list = customized_data.get("rewritten_skills") or []
    skills_text = ", ".join(str(s) for s in skills_list)
    if skills_text and section_indices.get("skills"):
        idxs = section_indices["skills"]
        _replace_paragraph_preserving_style(doc.paragraphs[idxs[0]], skills_text)
        for extra in idxs[1:]:
            _replace_paragraph_preserving_style(doc.paragraphs[extra], "")

    # Update experience bullets if matching count allows clean in-place preservation
    exp_lines = _flatten_entries(customized_data.get("rewritten_experience") or [])
    if exp_lines and section_indices.get("experience"):
        idxs = section_indices["experience"]
        for pos, p_idx in enumerate(idxs):
            if pos < len(exp_lines):
                _replace_paragraph_preserving_style(doc.paragraphs[p_idx], exp_lines[pos])
