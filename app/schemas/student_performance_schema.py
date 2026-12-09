# app/schemas/student_performance_schema.py
import uuid
from pydantic import BaseModel


class PerformanceTrendPoint(BaseModel):
    id: uuid.UUID
    interviewed_at: str
    score: float


class DomainSkillItem(BaseModel):
    domain_name: str
    score: float        # average score in this domain, rounded


class StudentPerformanceOverviewResponse(BaseModel):
    avg_score: float
    growth: float                  # second-half avg minus first-half avg, chronologically
    strongest_domain: str | None
    strongest_domain_avg: float
    active_days: int               # distinct interview dates
    trend: list[PerformanceTrendPoint]     # last 8, chronological (oldest first)
    by_domain: list[DomainSkillItem]       # every domain this student has results in