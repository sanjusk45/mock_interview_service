# app/services/analytics_service.py
import uuid
from datetime import date, timedelta
from calendar import month_abbr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract, and_
from app.models.result_model import InterviewResult
from app.models.interview_schedule_model import InterviewSchedule, InterviewScheduleStudent
from app.models.student_model import Student
from app.models.domain_model import Domain


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


class AnalyticsService:

    # ── Shared filter helper ────────────────────────────────────────────────
    # InterviewResult / InterviewScheduleStudent only store student_id, not
    # college_id or university_id directly (same reasoning as
    # schedule_service.count_today_platform for InterviewSchedule).
    # Student stores both directly, so every platform-wide query here joins
    # through Student and filters there — college_id takes precedence over
    # university_id, matching the dashboard's cascading dropdowns.
    def _student_filter(self, university_id: int | None, college_id: uuid.UUID | None):
        if college_id:
            return Student.college_id == college_id
        if university_id:
            return Student.university_id == university_id
        return None

    # ── Overview (stat cards) ────────────────────────────────────────────────
    async def get_overview(
        self,
        db: AsyncSession,
        university_id: int | None = None,
        college_id: uuid.UUID | None = None,
    ) -> dict:
        today = date.today()
        this_start, this_end = _month_bounds(today.year, today.month)
        prev_month = 12 if today.month == 1 else today.month - 1
        prev_year = today.year - 1 if today.month == 1 else today.year
        prev_start, prev_end = _month_bounds(prev_year, prev_month)

        student_filter = self._student_filter(university_id, college_id)

        # Interviews this month
        this_month_query = (
            select(func.count())
            .select_from(InterviewResult)
            .join(Student, Student.id == InterviewResult.student_id)
            .where(InterviewResult.interviewed_at >= this_start, InterviewResult.interviewed_at < this_end)
        )
        if student_filter is not None:
            this_month_query = this_month_query.where(student_filter)
        interviews_this_month = (await db.execute(this_month_query)).scalar_one()

        # Interviews previous month (for growth %)
        prev_month_query = (
            select(func.count())
            .select_from(InterviewResult)
            .join(Student, Student.id == InterviewResult.student_id)
            .where(InterviewResult.interviewed_at >= prev_start, InterviewResult.interviewed_at < prev_end)
        )
        if student_filter is not None:
            prev_month_query = prev_month_query.where(student_filter)
        interviews_prev_month = (await db.execute(prev_month_query)).scalar_one()

        growth_pct = (
            round(((interviews_this_month - interviews_prev_month) / interviews_prev_month) * 100, 1)
            if interviews_prev_month
            else 0.0
        )

        # Average score (all-time, filtered)
        avg_score_query = (
            select(func.avg(InterviewResult.score))
            .select_from(InterviewResult)
            .join(Student, Student.id == InterviewResult.student_id)
        )
        if student_filter is not None:
            avg_score_query = avg_score_query.where(student_filter)
        avg_score = (await db.execute(avg_score_query)).scalar_one()
        avg_score = round(float(avg_score), 1) if avg_score is not None else 0.0

        # Completion rate: Completed / total enrolled schedule-students
        total_query = (
            select(func.count())
            .select_from(InterviewScheduleStudent)
            .join(Student, Student.id == InterviewScheduleStudent.student_id)
        )
        completed_query = total_query.where(InterviewScheduleStudent.status == "Completed")
        if student_filter is not None:
            total_query = total_query.where(student_filter)
            completed_query = completed_query.where(student_filter)
        total_enrolled = (await db.execute(total_query)).scalar_one()
        total_completed = (await db.execute(completed_query)).scalar_one()
        completion_rate = round((total_completed / total_enrolled) * 100, 1) if total_enrolled else 0.0

        return {
            "interviews_this_month": interviews_this_month,
            "interviews_growth_pct": growth_pct,
            "avg_score": avg_score,
            "completion_rate": completion_rate,
        }

    # ── Monthly performance (bar chart, last N months) ──────────────────────
    async def get_monthly_performance(
        self,
        db: AsyncSession,
        university_id: int | None = None,
        college_id: uuid.UUID | None = None,
        months: int = 6,
    ) -> dict:
        student_filter = self._student_filter(university_id, college_id)
        today = date.today()

        # Walk back `months` calendar months, oldest first
        year, month = today.year, today.month
        month_keys: list[tuple[int, int]] = []
        for _ in range(months):
            month_keys.append((year, month))
            month -= 1
            if month == 0:
                month = 12
                year -= 1
        month_keys.reverse()

        items = []
        for y, m in month_keys:
            start, end = _month_bounds(y, m)
            query = (
                select(func.avg(InterviewResult.score))
                .select_from(InterviewResult)
                .join(Student, Student.id == InterviewResult.student_id)
                .where(InterviewResult.interviewed_at >= start, InterviewResult.interviewed_at < end)
            )
            if student_filter is not None:
                query = query.where(student_filter)
            avg = (await db.execute(query)).scalar_one()
            items.append({
                "month": month_abbr[m],
                "score": round(float(avg), 1) if avg is not None else 0.0,
            })

        return {"items": items}

    # ── Top domains by usage (horizontal bar chart) ─────────────────────────
    async def get_domain_usage(
        self,
        db: AsyncSession,
        university_id: int | None = None,
        college_id: uuid.UUID | None = None,
        limit: int = 6,
    ) -> dict:
        student_filter = self._student_filter(university_id, college_id)

        query = (
            select(Domain.id, Domain.name, func.count(InterviewResult.id).label("cnt"))
            .select_from(InterviewResult)
            .join(Domain, Domain.id == InterviewResult.domain_id)
            .join(Student, Student.id == InterviewResult.student_id)
            .group_by(Domain.id, Domain.name)
            .order_by(func.count(InterviewResult.id).desc())
            .limit(limit)
        )
        if student_filter is not None:
            query = query.where(student_filter)

        rows = (await db.execute(query)).all()
        items = [{"id": r.id, "name": r.name, "questions": r.cnt} for r in rows]
        return {"items": items}


analytics_service = AnalyticsService()