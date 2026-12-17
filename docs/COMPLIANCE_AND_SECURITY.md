# Compliance & Security Controls

1. **Authorized Lead Sources Only**
   - Supports manual entry, reviewed CSV import/export, and authorized HTTPS JSON feeds.
   - Automated scraping of LinkedIn or CAPTCHA-gated sites is explicitly blocked in `app/automation/playwright_helper.py`.
2. **Human-in-the-Loop Approval**
   - Customized resumes require explicit human approval (`approval_status='approved'`) before attachment.
   - Outreach emails and follow-ups cannot be dispatched unless explicitly approved (`REQUIRE_HUMAN_APPROVAL_BEFORE_SEND=true`).
3. **Truthfulness & Anti-Fabrication**
   - `app/resume/validator.py` strips any skills or claims not grounded in the candidate's verified profile or original resume and records validation warnings.
4. **Consent, Suppression & Opt-Out**
   - Recruiters marked `opted_out` or `suppressed` are blocked from outreach and follow-ups.
   - Inbound replies containing opt-out phrases (`unsubscribe`, `opt out`, `remove me`, etc.) automatically suppress the recruiter and cancel pending follow-ups.
5. **Rate Limiting & Duplicate Prevention**
   - Unique database constraint on `(candidate_id, recruiter_id)` prevents duplicate outreach.
   - Configurable daily limit, hourly limit, and minimum seconds between dispatches.
6. **Secret Protection**
   - API keys and SMTP/IMAP passwords stored via the UI are encrypted with Fernet derived from `SECRET_KEY` and masked in API responses.
   - `.gitignore` excludes `.env`, OAuth tokens, databases, and `storage/` personal files.
