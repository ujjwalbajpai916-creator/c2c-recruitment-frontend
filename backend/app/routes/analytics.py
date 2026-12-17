"""Analytics overview and downloadable CSV / HTML report routes."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.analytics.reporting import AnalyticsService
from app.database import get_db
from app.schemas.analytics import AnalyticsOverview
from app.utils.security import AuthContext, get_current_auth

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
def get_analytics_overview(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    candidate_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    return AnalyticsService(db).get_overview(
        start_date=start_date,
        end_date=end_date,
        candidate_id=candidate_id,
    )


@router.get("/report/csv")
def download_csv_report(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    candidate_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    csv_data = AnalyticsService(db).generate_csv_report(
        start_date=start_date,
        end_date=end_date,
        candidate_id=candidate_id,
    )
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=c2c_analytics_report.csv"},
    )


@router.get("/report/html")
def download_html_report(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    candidate_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(get_current_auth),
):
    html_data = AnalyticsService(db).generate_html_report(
        start_date=start_date,
        end_date=end_date,
        candidate_id=candidate_id,
    )
    return Response(
        content=html_data,
        media_type="text/html",
        headers={"Content-Disposition": "attachment; filename=c2c_analytics_report.html"},
    )
