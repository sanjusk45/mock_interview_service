# app/schemas/dashboard_schema.py
import uuid
from datetime import datetime
from pydantic import BaseModel
from app.schemas.analytics_schema import MonthlyPerformancePoint


class RecentCollegeItem(BaseModel):
    id: uuid.UUID
    college_name: str
    students_count: int
    status: str
    created_at: datetime


class DashboardOverviewResponse(BaseModel):
    total_colleges: int
    recent_colleges: list[RecentCollegeItem]
    total_students: int
    active_domains: int
    interviews_today: int
    monthly_performance: list[MonthlyPerformancePoint]