# app/schemas/analytics_schema.py
import uuid
from pydantic import BaseModel


# ── Overview (stat cards) ──────────────────────────────────────────────────
class AnalyticsOverviewResponse(BaseModel):
    interviews_this_month: int
    interviews_growth_pct: float          # vs previous month, e.g. 22.0 for "+22%"
    avg_score: float                       # out of 100
    completion_rate: float                 # 0-100, % of scheduled interviews completed


# ── Monthly performance (bar chart) ────────────────────────────────────────
class MonthlyPerformancePoint(BaseModel):
    month: str                             # e.g. "Jan", "Feb"
    score: float                           # average score for that month, out of 100


class MonthlyPerformanceResponse(BaseModel):
    items: list[MonthlyPerformancePoint]


# ── Top domains by usage (horizontal bar chart) ────────────────────────────
class DomainUsageItem(BaseModel):
    id: uuid.UUID
    name: str
    questions: int                         # count of interviews conducted in this domain


class DomainUsageResponse(BaseModel):
    items: list[DomainUsageItem]