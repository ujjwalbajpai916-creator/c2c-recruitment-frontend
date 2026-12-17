"""Compliant Playwright helper for authorized public job pages and local PDF/HTML previews."""

from pathlib import Path
from typing import Dict
from urllib.parse import urlparse


RESTRICTED_DOMAINS = {"linkedin.com", "www.linkedin.com"}


class ComplianceRestrictionError(Exception):
    """Raised when an automation target violates platform compliance rules."""


def validate_authorized_url(url: str) -> str:
    """Block automated scraping of restricted platforms like LinkedIn to stay compliant."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        raise ComplianceRestrictionError("Only HTTP/HTTPS URLs are supported")
    host = (parsed.hostname or "").lower()
    if any(host == d or host.endswith(f".{d}") for d in RESTRICTED_DOMAINS):
        raise ComplianceRestrictionError(
            "Automated scraping of LinkedIn is disabled by compliance policy. "
            "Please paste the job description manually or import via authorized CSV/API."
        )
    return url.strip()


def fetch_authorized_job_page_text(url: str, timeout_ms: int = 15000) -> Dict[str, str]:
    """Fetch visible text from an authorized public job posting URL using Playwright."""
    safe_url = validate_authorized_url(url)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.goto(safe_url, wait_until="domcontentloaded", timeout=timeout_ms)
            title = page.title() or ""
            text = page.inner_text("body") if page.locator("body").count() > 0 else ""
            # Never bypass CAPTCHA or login walls
            lower = text.lower()
            if "captcha" in lower or "verify you are human" in lower:
                raise ComplianceRestrictionError(
                    "Target page presented a CAPTCHA or bot verification gate; aborting per compliance policy."
                )
            return {"url": safe_url, "title": title.strip(), "text": text.strip()[:20000]}
        finally:
            browser.close()


def render_html_to_pdf_playwright(html_content: str, output_pdf: Path) -> Path:
    """Render an HTML report or preview cleanly to PDF via Playwright Chromium."""
    from playwright.sync_api import sync_playwright

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.set_content(html_content, wait_until="load")
            page.pdf(path=str(output_pdf), format="Letter", print_background=True)
            return output_pdf
        finally:
            browser.close()
