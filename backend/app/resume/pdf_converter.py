"""Convert customized DOCX resume to PDF using docx2pdf on Windows with ReportLab fallback."""

import sys
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.resume.parser import _match_section
from app.utils.logger import get_logger

logger = get_logger(__name__)


def convert_docx_to_pdf(docx_path: Path, pdf_path: Path) -> Path:
    """Convert DOCX to PDF via docx2pdf when Word is available, else render cleanly via ReportLab."""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    if sys.platform == "win32":
        try:
            import pythoncom  # type: ignore
            from docx2pdf import convert  # type: ignore

            pythoncom.CoInitialize()
            try:
                convert(str(docx_path), str(pdf_path))
                if pdf_path.exists() and pdf_path.stat().st_size > 0:
                    return pdf_path
            finally:
                pythoncom.CoUninitialize()
        except Exception as exc:  # noqa: BLE001
            logger.info("docx2pdf unavailable or MS Word not installed (%s); using ReportLab PDF renderer.", exc)

    return _render_docx_via_reportlab(docx_path, pdf_path)


def _render_docx_via_reportlab(docx_path: Path, pdf_path: Path) -> Path:
    """Render DOCX paragraphs and tables into a clean professional PDF."""
    doc = Document(str(docx_path))
    pdf_doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=LETTER,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ResumeTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=16,
        textColor=HexColor("#0f172a"),
        spaceAfter=4,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        textColor=HexColor("#1e40af"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "ResumeBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=HexColor("#1e293b"),
        spaceAfter=3,
    )

    flowables = []
    first_non_empty = True
    for para in doc.paragraphs:
        txt = para.text.strip()
        if not txt:
            continue
        safe_txt = escape(txt)
        if first_non_empty:
            flowables.append(Paragraph(safe_txt, title_style))
            first_non_empty = False
        elif _match_section(txt) is not None or (txt.isupper() and len(txt) < 45):
            flowables.append(Paragraph(safe_txt, heading_style))
        else:
            flowables.append(Paragraph(safe_txt, body_style))

    for table in doc.tables:
        flowables.append(Spacer(1, 6))
        for row in table.rows:
            cells = [escape(c.text.strip()) for c in row.cells if c.text.strip()]
            if cells:
                flowables.append(Paragraph(" | ".join(dict.fromkeys(cells)), body_style))

    if not flowables:
        flowables.append(Paragraph("Resume Document", title_style))

    pdf_doc.build(flowables)
    return pdf_path
