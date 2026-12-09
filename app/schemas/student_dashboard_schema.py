# app/schemas/student_dashboard_schema.py
import uuid
from datetime import date
from pydantic import BaseModel


class RecentResultItem(BaseModel):
    id: uuid.UUID
    verdict: str
    duration: str
    interviewed_at: date
    score: float


class TrendPoint(BaseModel):
    id: uuid.UUID
    interviewed_at: date
    score: float


class StudentDashboardOverviewResponse(BaseModel):
    count: int                     # total interviews taken
    avg_score: float
    best_domain: str | None        # domain NAME, not a truncated UUID
    best_domain_avg: float
    recent: list[RecentResultItem]     # last 4, most recent first
    trend: list[TrendPoint]            # last 6, chronological (oldest first)