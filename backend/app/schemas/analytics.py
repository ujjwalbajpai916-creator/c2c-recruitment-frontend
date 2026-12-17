"""Analytics and reporting schemas."""

from typing import List

from pydantic import BaseModel


class DashboardKPIs(BaseModel):
    total_candidates: int
    total_recruiters: int
    eligible_opportunities: int
    emails_sent: int
    failed_emails: int
    replies_received: int
    pending_follow_ups: int
    opted_out_recruiters: int
    reply_rate: float
    has_demo_data: bool


class ActivityPoint(BaseModel):
    date: str
    emails_sent: int
    replies_received: int
    reply_rate: float


class CandidatePerformance(BaseModel):
    candidate_id: int
    candidate_name: str
    target_role: str
    opportunities: int
    emails_sent: int
    replies_received: int
    reply_rate: float


class RolePerformance(BaseModel):
    role: str
    opportunities: int
    emails_sent: int
    replies_received: int
    reply_rate: float


class AnalyticsOverview(BaseModel):
    kpis: DashboardKPIs
    total_leads_imported: int
    qualified_recruiters: int
    outreach_success_rate: float
    activity_series: List[ActivityPoint]
    candidate_performance: List[CandidatePerformance]
    role_performance: List[RolePerformance]
