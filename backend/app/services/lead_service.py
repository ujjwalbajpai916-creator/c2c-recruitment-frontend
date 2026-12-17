"""Recruiter & job discovery service: configurable filtering, duplicate detection, and CSV review."""

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.integrations.authorized_sources import AuthorizedFeedConnector
from app.models.candidate import Candidate
from app.models.job_post import JobPost
from app.models.recruiter import Recruiter
from app.repositories.audit_repo import AuditRepository
from app.repositories.settings_repo import SettingsRepository
from app.resume.matcher import extract_jd_keywords
from app.schemas.recruiter import (
    LeadImportCommitResponse,
    LeadImportPreviewResponse,
    LeadPreviewRow,
)
from app.utils.validators import is_valid_email, normalize_and_validate_email


class LeadDiscoveryService:
    """Manage recruiter leads, configurable job filtering, and CSV import review."""

    def __init__(self, db: Session):
        self.db = db
        self.settings_repo = SettingsRepository(db)
        self.audit = AuditRepository(db)

    def evaluate_job_qualification(
        self,
        job_role: str,
        job_description: str,
        location: Optional[str] = None,
    ) -> Tuple[str, List[str], Optional[str], Optional[str]]:
        """Evaluate a job post against configurable role, location, and exclusion rules."""
        rules = self.settings_repo.get_grouped_active_rules()
        combined_text = f"{job_role}\n{job_description}".lower()
        location_text = (location or "").lower()
        exclusion_reasons: List[str] = []

        # 1. Exclusion keywords
        for kw in rules.get("exclusion_keyword", []):
            if kw.lower() in combined_text:
                exclusion_reasons.append(f"Matched exclusion keyword: '{kw}'")

        # 2. Target role filtering (if target_role rules are active)
        target_roles = rules.get("target_role", [])
        matched_role: Optional[str] = None
        if target_roles:
            for role in target_roles:
                role_l = role.lower()
                # Match full role phrase or primary token (e.g., "java", "python", "react")
                tokens = [t for t in role_l.replace("developer", "").strip().split() if len(t) >= 2]
                if role_l in combined_text or (tokens and all(t in combined_text for t in tokens)):
                    matched_role = role
                    break
            if not matched_role:
                exclusion_reasons.append("Role did not match configured target roles")

        # 3. Location filtering (if target_location rules are active)
        target_locations = rules.get("target_location", [])
        matched_location: Optional[str] = None
        if target_locations:
            loc_corpus = f"{location_text} {combined_text}"
            for loc in target_locations:
                if loc.lower() in loc_corpus:
                    matched_location = loc
                    break
            if not matched_location and location_text.strip():
                exclusion_reasons.append(f"Location '{location}' did not match configured target locations")

        status = "excluded" if exclusion_reasons else "qualified"
        return status, exclusion_reasons, matched_role, matched_location

    def preview_csv_leads(self, csv_bytes: bytes) -> LeadImportPreviewResponse:
        """Parse CSV leads and classify duplicates, invalid emails, and qualification status."""
        raw_rows = AuthorizedFeedConnector.parse_csv_bytes(csv_bytes)
        existing_emails = {
            r[0].lower() for r in self.db.query(Recruiter.recruiter_email).all()
        }
        seen_in_batch: set[str] = set()
        preview_rows: List[LeadPreviewRow] = []

        valid_count = 0
        dup_count = 0
        qualified_count = 0
        excluded_count = 0

        for idx, row in enumerate(raw_rows, start=1):
            rec_name = (
                row.get("recruiter_name")
                or row.get("name")
                or row.get("contact_name")
                or "Recruiter"
            ).strip()
            rec_email_raw = (
                row.get("recruiter_email")
                or row.get("email")
                or ""
            ).strip()
            company = (row.get("company") or row.get("organization") or "").strip() or None
            linkedin_url = (row.get("linkedin_url") or row.get("linkedin") or "").strip() or None
            job_role = (row.get("job_role") or row.get("role") or row.get("title") or "Contract Developer").strip()
            job_desc = (row.get("job_description") or row.get("description") or job_role).strip()
            location = (row.get("location") or "USA / Remote").strip() or None
            job_url = (row.get("job_post_url") or row.get("job_url") or row.get("url") or "").strip() or None
            source = (row.get("source") or "csv_import").strip()
            consent = (row.get("consent_status") or "consented").strip().lower()
            if consent not in {"consented", "unknown", "opted_out", "suppressed"}:
                consent = "consented"

            email_valid = is_valid_email(rec_email_raw)
            norm_email = normalize_and_validate_email(rec_email_raw) if email_valid else rec_email_raw.lower()
            is_dup = (norm_email in existing_emails) or (norm_email in seen_in_batch)
            if email_valid:
                seen_in_batch.add(norm_email)
                valid_count += 1
            if is_dup:
                dup_count += 1

            qual_status, excl_reasons, matched_role, matched_loc = self.evaluate_job_qualification(
                job_role=job_role,
                job_description=job_desc,
                location=location,
            )
            if not email_valid:
                qual_status = "excluded"
                excl_reasons.append("Invalid recruiter email format")
            if is_dup:
                excl_reasons.append("Duplicate recruiter email")

            if qual_status == "qualified" and not is_dup and email_valid:
                qualified_count += 1
                accept_default = True
            else:
                excluded_count += 1
                accept_default = False

            preview_rows.append(
                LeadPreviewRow(
                    row_index=idx,
                    recruiter_name=rec_name,
                    recruiter_email=norm_email,
                    company=company,
                    linkedin_url=linkedin_url,
                    job_role=job_role,
                    job_description=job_desc,
                    location=location,
                    job_post_url=job_url,
                    source=source,
                    consent_status=consent,
                    email_valid=email_valid,
                    is_duplicate=is_dup,
                    qualification_status=qual_status,
                    exclusion_reasons=excl_reasons,
                    matched_role=matched_role,
                    matched_location=matched_loc,
                    accept=accept_default,
                )
            )

        return LeadImportPreviewResponse(
            total_rows=len(preview_rows),
            valid_rows=valid_count,
            duplicate_rows=dup_count,
            qualified_rows=qualified_count,
            excluded_rows=excluded_count,
            rows=preview_rows,
        )

    def commit_reviewed_leads(
        self,
        rows: List[LeadPreviewRow],
        candidate_id: Optional[int] = None,
        actor: str = "system",
    ) -> LeadImportCommitResponse:
        """Persist user-accepted rows from the lead review screen."""
        if candidate_id is not None:
            cand = self.db.query(Candidate).filter(Candidate.id == candidate_id).first()
            if not cand:
                raise ValueError(f"Candidate {candidate_id} not found")

        imported_recruiters = 0
        imported_jobs = 0
        skipped_duplicates = 0
        skipped_invalid = 0

        for row in rows:
            if not row.accept:
                continue
            if not is_valid_email(row.recruiter_email):
                skipped_invalid += 1
                continue

            norm_email = normalize_and_validate_email(row.recruiter_email)
            recruiter = (
                self.db.query(Recruiter)
                .filter(Recruiter.recruiter_email == norm_email)
                .first()
            )
            if recruiter:
                skipped_duplicates += 1
            else:
                recruiter = Recruiter(
                    recruiter_name=row.recruiter_name,
                    recruiter_email=norm_email,
                    company=row.company,
                    linkedin_url=row.linkedin_url,
                    location=row.location,
                    source=row.source or "csv_import",
                    consent_status=row.consent_status or "consented",
                )
                self.db.add(recruiter)
                self.db.flush()
                imported_recruiters += 1

            jd_meta = extract_jd_keywords(row.job_description, row.job_role)
            qual_status = row.qualification_status if row.qualification_status in {"qualified", "excluded"} else "accepted"
            job = JobPost(
                recruiter_id=recruiter.id,
                candidate_id=candidate_id,
                job_role=row.job_role,
                job_description=row.job_description,
                location=row.location,
                job_post_url=row.job_post_url,
                source=row.source or "csv_import",
                qualification_status="accepted" if qual_status == "qualified" else qual_status,
                exclusion_reasons=row.exclusion_reasons,
                extracted_keywords=jd_meta["keywords"],
            )
            self.db.add(job)
            imported_jobs += 1

        self.db.commit()
        self.audit.log(
            action="csv_leads_imported",
            entity_type="recruiter",
            actor=actor,
            details={
                "imported_recruiters": imported_recruiters,
                "imported_jobs": imported_jobs,
                "skipped_duplicates": skipped_duplicates,
                "skipped_invalid": skipped_invalid,
            },
        )
        return LeadImportCommitResponse(
            imported_recruiters=imported_recruiters,
            imported_jobs=imported_jobs,
            skipped_duplicates=skipped_duplicates,
            skipped_invalid=skipped_invalid,
        )
