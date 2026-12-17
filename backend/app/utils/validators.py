"""Validation helpers for emails, uploaded files, and safe identifiers."""

import re
import uuid
from pathlib import Path

from email_validator import EmailNotValidError, validate_email
from fastapi import HTTPException, UploadFile, status

ALLOWED_RESUME_EXTENSIONS = {".pdf", ".docx"}
PDF_MAGIC = b"%PDF"
ZIP_MAGIC = b"PK\x03\x04"  # DOCX is a ZIP container


def normalize_and_validate_email(raw_email: str) -> str:
    """Validate and normalize an email address."""
    if not raw_email or not raw_email.strip():
        raise ValueError("Email address is required")
    try:
        info = validate_email(raw_email.strip(), check_deliverability=False)
        return info.normalized.lower()
    except EmailNotValidError as exc:
        raise ValueError(f"Invalid email address '{raw_email}': {exc}") from exc


def is_valid_email(raw_email: str) -> bool:
    """Return True if email syntax is valid."""
    try:
        normalize_and_validate_email(raw_email)
        return True
    except ValueError:
        return False


def sanitize_filename(filename: str) -> str:
    """Strip unsafe path characters from a filename."""
    base = Path(filename or "resume").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned or f"file_{uuid.uuid4().hex[:8]}"


async def validate_and_save_resume_upload(
    file: UploadFile,
    dest_dir: Path,
    max_size_mb: int = 10,
) -> tuple[Path, str]:
    """Validate uploaded PDF/DOCX file extension, magic bytes, and size, then save safely."""
    original_name = file.filename or ""
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_RESUME_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf and .docx resume files are allowed",
        )

    content = await file.read()
    max_bytes = max_size_mb * 1024 * 1024
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty",
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {max_size_mb} MB",
        )

    if ext == ".pdf" and not content.startswith(PDF_MAGIC):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file header",
        )
    if ext == ".docx" and not content.startswith(ZIP_MAGIC):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid DOCX file container",
        )

    dest_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex[:12]}_{sanitize_filename(original_name)}"
    dest_path = (dest_dir / safe_name).resolve()
    if dest_dir.resolve() not in dest_path.parents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid target file path",
        )

    dest_path.write_bytes(content)
    return dest_path, ext.lstrip(".")
