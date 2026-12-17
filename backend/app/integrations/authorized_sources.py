"""Authorized lead feed connectors and Gmail OAuth2 helper."""

import csv
import io
from pathlib import Path
from typing import Any, Dict, List

import httpx
import pandas as pd


class AuthorizedFeedConnector:
    """Import recruiter & job leads from authorized CSV files or official JSON APIs."""

    @staticmethod
    def parse_csv_bytes(content: bytes) -> List[Dict[str, Any]]:
        """Parse CSV bytes with pandas, handling flexible column header aliases."""
        text = content.decode("utf-8-sig", errors="replace")
        df = pd.read_csv(io.StringIO(text), dtype=str).fillna("")
        df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
        return df.to_dict(orient="records")

    @staticmethod
    def export_recruiters_csv(rows: List[Dict[str, Any]]) -> str:
        """Serialize recruiter/job rows into downloadable CSV text."""
        output = io.StringIO()
        fieldnames = [
            "id",
            "recruiter_name",
            "recruiter_email",
            "company",
            "linkedin_url",
            "location",
            "source",
            "consent_status",
            "created_at",
        ]
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in fieldnames})
        return output.getvalue()

    @staticmethod
    def fetch_authorized_json_feed(feed_url: str, api_key: str = "") -> List[Dict[str, Any]]:
        """Fetch leads from an authorized partner/ATS JSON API endpoint."""
        if not feed_url.startswith(("https://", "http://localhost", "http://127.0.0.1")):
            raise ValueError("Authorized feed URL must use HTTPS (or localhost for development)")
        headers = {"Accept": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        with httpx.Client(timeout=20) as client:
            resp = client.get(feed_url, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and isinstance(data.get("leads"), list):
            return data["leads"]
        raise ValueError("Unexpected JSON feed format; expected list or {'leads': [...]}")


def get_gmail_oauth_status(credentials_file: str, token_file: str) -> Dict[str, Any]:
    """Check whether Gmail OAuth client credentials and token files exist."""
    cred_exists = bool(credentials_file and Path(credentials_file).exists())
    tok_exists = bool(token_file and Path(token_file).exists())
    return {
        "credentials_configured": cred_exists,
        "token_present": tok_exists,
        "ready": cred_exists and tok_exists,
    }
