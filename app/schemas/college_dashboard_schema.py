# app/schemas/college_dashboard_schema.py
import uuid
from datetime import date, time
from pydantic import BaseModel


class BranchTotal(BaseModel):
    branch: str            # department name
    total: int


class TopPerformer(BaseModel):
    id: uuid.UUID
    name: str
    department_name: str | None
    avg_score: float


class TodayInterviewItem(BaseModel):
    id: uuid.UUID
    student_name: str      # first enrolled student on the schedule — see
                            # service note if a schedule has multiple students
    domain_name: str
    scheduled_date: date
    scheduled_time: time
    status: str


class InterviewWeekStats(BaseModel):
    completed: int
    scheduled: int
    target: int             # NOTE: no "target" concept exists in the schema —
                             # this is a stand-in (total_students), not a
                             # stored goal. See service docstring.


class ActiveDomainStat(BaseModel):
    name: str
    student_count: int      # distinct students with a result in this domain


class CollegeDashboardOverviewResponse(BaseModel):
    total_students: int
    active_domains_count: int
    interviews_this_week: int      # = interview_week_stats.completed
    scheduled_today: int
    students_by_branch: list[BranchTotal]
    top_performers: list[TopPerformer]
    today_interviews: list[TodayInterviewItem]
    interview_week_stats: InterviewWeekStats
    active_domains: list[ActiveDomainStat]