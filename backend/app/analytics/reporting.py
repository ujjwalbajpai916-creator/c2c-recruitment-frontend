"""Recruitment analytics service and downloadable CSV / HTML report generator."""

from collections import defaultdict
import csv
from datetime import datetime, timezone
from html import escape
import io
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.email_reply import EmailReply
from app.models.follow_up import FollowUp
from app.models.job_post import JobPost
from app.models.outreach import Outreach
from app.models.recruiter import Recruiter
from app.schemas.analytics import (
    ActivityPoint,
    AnalyticsOverview,
    CandidatePerformance,
    DashboardKPIs,
    RolePerformance,
)


def compute_reply_rate(replies_received: int, emails_sent: int) -> float:
    """Reply Rate = (Replies Received / Successfully Sent Emails) * 100."""
    if emails_sent <= 0:
        return 0.0
    return round((replies_received / emails_sent) * 100.0, 2)


class AnalyticsService:
    """Computes real database metrics, charts, and exportable reports."""

    def __init__(self, db: Session):
        self.db = db

    def get_overview(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        candidate_id: Optional[int] = None,
    ) -> AnalyticsOverview:
        cand_query = self.db.query(Candidate)
        if candidate_id:
            cand_query = cand_query.filter(Candidate.id == candidate_id)
        candidates = cand_query.all()

        recruiters = self.db.query(Recruiter).all()

        job_query = self.db.query(JobPost)
        if candidate_id:
            job_query = job_query.filter(JobPost.candidate_id == candidate_id)
        if start_date:
            job_query = job_query.filter(JobPost.created_at >= start_date)
        if end_date:
            job_query = job_query.filter(JobPost.created_at <= end_date)
        jobs = job_query.all()

        outreach_query = self.db.query(Outreach)
        if candidate_id:
            outreach_query = outreach_query.filter(Outreach.candidate_id == candidate_id)
        if start_date:
            outreach_query = outreach_query.filter(Outreach.created_at >= start_date)
        if end_date:
            outreach_query = outreach_query.filter(Outreach.created_at <= end_date)
        outreaches = outreach_query.all()

        outreach_ids = {o.id for o in outreaches}
        reply_query = self.db.query(EmailReply)
        if candidate_id:
            reply_query = reply_query.filter(EmailReply.outreach_id.in_(outreach_ids)) if outreach_ids else reply_query.filter(False)
        if start_date:
            reply_query = reply_query.filter(EmailReply.received_at >= start_date)
        if end_date:
            reply_query = reply_query.filter(EmailReply.received_at <= end_date)
        replies = reply_query.all()

        fu_query = self.db.query(FollowUp).filter(FollowUp.status.in_(["pending", "approved"]))
        if candidate_id:
            fu_query = fu_query.filter(FollowUp.outreach_id.in_(outreach_ids)) if outreach_ids else fu_query.filter(False)
        pending_follow_ups = fu_query.count()

        sent_outreaches = [o for o in outreaches if o.sent_at is not None and o.delivery_status == "sent"]
        failed_outreaches = [o for o in outreaches if o.status == "Failed" or o.delivery_status == "failed"]

        emails_sent = len(sent_outreaches)
        failed_emails = len(failed_outreaches)
        replies_received = len(replies)
        reply_rate = compute_reply_rate(replies_received, emails_sent)

        eligible_jobs = [j for j in jobs if j.qualification_status in {"qualified", "accepted"}]
        qualified_recruiters = len(
            {j.recruiter_id for j in eligible_jobs}
        )
        opted_out_recruiters = sum(1 for r in recruiters if r.consent_status in {"opted_out", "suppressed"})

        has_demo_data = any(c.is_demo for c in candidates) or any(r.is_demo for r in recruiters)

        total_attempted = emails_sent + failed_emails
        outreach_success_rate = round((emails_sent / total_attempted) * 100.0, 2) if total_attempted > 0 else 0.0

        # Daily time-series
        daily_sent: Dict[str, int] = defaultdict(int)
        daily_replies: Dict[str, int] = defaultdict(int)
        for o in sent_outreaches:
            if o.sent_at:
                daily_sent[o.sent_at.strftime("%Y-%m-%d")] += 1
        for rep in replies:
            if rep.received_at:
                daily_replies[rep.received_at.strftime("%Y-%m-%d")] += 1

        all_dates = sorted(set(daily_sent.keys()) | set(daily_replies.keys()))
        activity_series = [
            ActivityPoint(
                date=d,
                emails_sent=daily_sent[d],
                replies_received=daily_replies[d],
                reply_rate=compute_reply_rate(daily_replies[d], daily_sent[d]),
            )
            for d in all_dates
        ]

        # Candidate-wise performance
        replies_by_outreach = defaultdict(int)
        for rep in replies:
            replies_by_outreach[rep.outreach_id] += 1

        candidate_perf: List[CandidatePerformance] = []
        for c in candidates:
            c_jobs = [j for j in jobs if j.candidate_id == c.id]
            c_sent = [o for o in sent_outreaches if o.candidate_id == c.id]
            c_replies = sum(replies_by_outreach[o.id] for o in c_sent)
            candidate_perf.append(
                CandidatePerformance(
                    candidate_id=c.id,
                    candidate_name=c.full_name,
                    target_role=c.target_role,
                    opportunities=len(c_jobs),
                    emails_sent=len(c_sent),
                    replies_received=c_replies,
                    reply_rate=compute_reply_rate(c_replies, len(c_sent)),
                )
            )

        # Role-wise performance
        role_map: Dict[str, dict] = defaultdict(lambda: {"opp": 0, "sent": 0, "rep": 0})
        for j in jobs:
            role_map[j.job_role]["opp"] += 1
        for o in sent_outreaches:
            role_name = o.job_post.job_role if o.job_post else o.candidate.target_role
            role_map[role_name]["sent"] += 1
            role_map[role_name]["rep"] += replies_by_outreach[o.id]

        role_perf = [
            RolePerformance(
                role=role_name,
                opportunities=vals["opp"],
                emails_sent=vals["sent"],
                replies_received=vals["rep"],
                reply_rate=compute_reply_rate(vals["rep"], vals["sent"]),
            )
            for role_name, vals in sorted(role_map.items())
        ]

        kpis = DashboardKPIs(
            total_candidates=len(candidates),
            total_recruiters=len(recruiters),
            eligible_opportunities=len(eligible_jobs),
            emails_sent=emails_sent,
            failed_emails=failed_emails,
            replies_received=replies_received,
            pending_follow_ups=pending_follow_ups,
            opted_out_recruiters=opted_out_recruiters,
            reply_rate=reply_rate,
            has_demo_data=has_demo_data,
        )

        return AnalyticsOverview(
            kpis=kpis,
            total_leads_imported=len(recruiters),
            qualified_recruiters=qualified_recruiters,
            outreach_success_rate=outreach_success_rate,
            activity_series=activity_series,
            candidate_performance=candidate_perf,
            role_performance=role_perf,
        )

    def generate_csv_report(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        candidate_id: Optional[int] = None,
    ) -> str:
        overview = self.get_overview(start_date=start_date, end_date=end_date, candidate_id=candidate_id)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["C2C Recruitment Analytics Report", datetime.now(timezone.utc).isoformat()])
        writer.writerow([])
        writer.writerow(["Metric", "Value"])
        writer.writerow(["Total Candidates", overview.kpis.total_candidates])
        writer.writerow(["Total Leads / Recruiters", overview.kpis.total_recruiters])
        writer.writerow(["Qualified Recruiters", overview.qualified_recruiters])
        writer.writerow(["Eligible Opportunities", overview.kpis.eligible_opportunities])
        writer.writerow(["Emails Sent", overview.kpis.emails_sent])
        writer.writerow(["Failed Emails", overview.kpis.failed_emails])
        writer.writerow(["Replies Received", overview.kpis.replies_received])
        writer.writerow(["Pending Follow-ups", overview.kpis.pending_follow_ups])
        writer.writerow(["Reply Rate (%)", overview.kpis.reply_rate])
        writer.writerow(["Outreach Delivery Success Rate (%)", overview.outreach_success_rate])
        writer.writerow([])
        writer.writerow(["Candidate Performance"])
        writer.writerow(["Candidate", "Target Role", "Opportunities", "Emails Sent", "Replies", "Reply Rate (%)"])
        for c in overview.candidate_performance:
            writer.writerow([c.candidate_name, c.target_role, c.opportunities, c.emails_sent, c.replies_received, c.reply_rate])
        writer.writerow([])
        writer.writerow(["Role Performance"])
        writer.writerow(["Role", "Opportunities", "Emails Sent", "Replies", "Reply Rate (%)"])
        for r in overview.role_performance:
            writer.writerow([r.role, r.opportunities, r.emails_sent, r.replies_received, r.reply_rate])
        return buf.getvalue()

    def generate_html_report(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        candidate_id: Optional[int] = None,
    ) -> str:
        overview = self.get_overview(start_date=start_date, end_date=end_date, candidate_id=candidate_id)
        k = overview.kpis
        demo_badge = (
            '<span style="background:#f59e0b;color:#111827;padding:4px 8px;border-radius:4px;font-size:12px;font-weight:600;">CONTAINS DEMO DATA</span>'
            if k.has_demo_data
            else ""
        )
        cand_rows = "".join(
            f"<tr><td>{escape(c.candidate_name)}</td><td>{escape(c.target_role)}</td>"
            f"<td>{c.opportunities}</td><td>{c.emails_sent}</td><td>{c.replies_received}</td><td>{c.reply_rate}%</td></tr>"
            for c in overview.candidate_performance
        ) or "<tr><td colspan='6'>No candidate records</td></tr>"

        role_rows = "".join(
            f"<tr><td>{escape(r.role)}</td><td>{r.opportunities}</td>"
            f"<td>{r.emails_sent}</td><td>{r.replies_received}</td><td>{r.reply_rate}%</td></tr>"
            for r in overview.role_performance
        ) or "<tr><td colspan='5'>No role records</td></tr>"

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>C2C Recruitment Analytics Report</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f172a; color: #e2e8f0; margin: 32px; }}
  .header {{ display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #334155; padding-bottom:16px; margin-bottom:24px; }}
  .grid {{ display:grid; grid-template-columns: repeat(4, minmax(160px, 1fr)); gap:16px; margin-bottom:28px; }}
  .card {{ background:#1e293b; border:1px solid #334155; border-radius:10px; padding:16px; }}
  .label {{ color:#94a3b8; font-size:12px; text-transform:uppercase; }}
  .val {{ font-size:26px; font-weight:700; margin-top:6px; color:#f8fafc; }}
  table {{ width:100%; border-collapse:collapse; margin-bottom:28px; background:#1e293b; border-radius:8px; overflow:hidden; }}
  th, td {{ padding:10px 14px; border-bottom:1px solid #334155; text-align:left; font-size:14px; }}
  th {{ background:#0f172a; color:#94a3b8; font-weight:600; }}
</style>
</head>
<body>
  <div class="header">
    <div>
      <h1 style="margin:0;">C2C Recruitment Analytics Report</h1>
      <p style="margin:4px 0 0;color:#94a3b8;">Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}</p>
    </div>
    {demo_badge}
  </div>
  <div class="grid">
    <div class="card"><div class="label">Total Candidates</div><div class="val">{k.total_candidates}</div></div>
    <div class="card"><div class="label">Leads / Recruiters</div><div class="val">{k.total_recruiters}</div></div>
    <div class="card"><div class="label">Emails Sent</div><div class="val">{k.emails_sent}</div></div>
    <div class="card"><div class="label">Reply Rate</div><div class="val">{k.reply_rate}%</div></div>
    <div class="card"><div class="label">Eligible Opportunities</div><div class="val">{k.eligible_opportunities}</div></div>
    <div class="card"><div class="label">Replies Received</div><div class="val">{k.replies_received}</div></div>
    <div class="card"><div class="label">Pending Follow-ups</div><div class="val">{k.pending_follow_ups}</div></div>
    <div class="card"><div class="label">Failed Emails</div><div class="val">{k.failed_emails}</div></div>
  </div>
  <h2>Candidate Performance</h2>
  <table><thead><tr><th>Candidate</th><th>Target Role</th><th>Opportunities</th><th>Sent</th><th>Replies</th><th>Reply Rate</th></tr></thead><tbody>{cand_rows}</tbody></table>
  <h2>Role Performance</h2>
  <table><thead><tr><th>Role</th><th>Opportunities</th><th>Sent</th><th>Replies</th><th>Reply Rate</th></tr></thead><tbody>{role_rows}</tbody></table>
</body>
</html>"""
