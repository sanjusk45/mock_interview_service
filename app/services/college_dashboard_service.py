# app/services/college_dashboard_service.py
import uuid
from datetime import date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.student_model import Student
from app.models.domain_model import Domain
from app.models.department_model import Department
from app.models.result_model import InterviewResult
from app.models.interview_schedule_model import InterviewSchedule, InterviewScheduleStudent


def _week_bounds(today: date) -> tuple[date, date]:
    # Monday–Sunday of the current week, matching a typical "This Week" filter.
    start = today - timedelta(days=today.weekday())
    end = start + timedelta(days=7)
    return start, end


class CollegeDashboardService:

    # ── Students by branch (department), total only ────────────────────────
    # The frontend's BranchYearBreakdown had year1..year4 fields, but
    # StudentsTrendChart only ever renders the *sum* of those four as a
    # single bar per branch — there's no per-year field on Student in the
    # schema (no "year" column at all), so this returns the real total per
    # department, which is the only number the chart actually displays.
    async def _get_students_by_branch(self, db: AsyncSession, college_id: uuid.UUID) -> list[dict]:
        query = (
            select(Department.name, func.count(Student.id).label("total"))
            .join(Student, Student.department_id == Department.id)
            .where(Department.college_id == college_id)
            .group_by(Department.name)
            .order_by(func.count(Student.id).desc())
        )
        rows = (await db.execute(query)).all()
        return [{"branch": name, "total": total} for name, total in rows]

    # ── Top performers by average score ─────────────────────────────────────
    async def _get_top_performers(self, db: AsyncSession, college_id: uuid.UUID, limit: int = 4) -> list[dict]:
        query = (
            select(
                Student.id,
                Student.name,
                Student.department_name,
                func.avg(InterviewResult.score).label("avg_score"),
            )
            .join(InterviewResult, InterviewResult.student_id == Student.id)
            .where(Student.college_id == college_id)
            .group_by(Student.id, Student.name, Student.department_name)
            .order_by(func.avg(InterviewResult.score).desc())
            .limit(limit)
        )
        rows = (await db.execute(query)).all()
        return [
            {"id": r.id, "name": r.name, "department_name": r.department_name, "avg_score": round(float(r.avg_score), 1)}
            for r in rows
        ]

    # ── Today's interviews ───────────────────────────────────────────────────
    # NOTE: a schedule can technically have multiple enrolled students
    # (InterviewScheduleStudent is a join table), but the frontend card only
    # has room for one student name per schedule — this picks the first
    # enrolled student per schedule. If schedules are group interviews in
    # practice, this under-represents who's on each card; worth a follow-up
    # if that's the real usage pattern.
    async def _get_today_interviews(self, db: AsyncSession, college_id: uuid.UUID, today: date) -> list[dict]:
        first_student_subq = (
            select(
                InterviewScheduleStudent.schedule_id,
                func.min(InterviewScheduleStudent.created_at).label("first_created_at"),
            )
            .group_by(InterviewScheduleStudent.schedule_id)
            .subquery()
        )

        query = (
            select(
                InterviewSchedule.id,
                InterviewSchedule.scheduled_date,
                InterviewSchedule.scheduled_time,
                InterviewSchedule.status,
                Domain.name.label("domain_name"),
                Student.name.label("student_name"),
            )
            .join(Domain, Domain.id == InterviewSchedule.domain_id)
            .join(first_student_subq, first_student_subq.c.schedule_id == InterviewSchedule.id)
            .join(
                InterviewScheduleStudent,
                (InterviewScheduleStudent.schedule_id == first_student_subq.c.schedule_id)
                & (InterviewScheduleStudent.created_at == first_student_subq.c.first_created_at),
            )
            .join(Student, Student.id == InterviewScheduleStudent.student_id)
            .where(InterviewSchedule.college_id == college_id, InterviewSchedule.scheduled_date == today)
            .order_by(InterviewSchedule.scheduled_time)
        )
        rows = (await db.execute(query)).all()
        return [
            {
                "id": r.id,
                "student_name": r.student_name,
                "domain_name": r.domain_name,
                "scheduled_date": r.scheduled_date,
                "scheduled_time": r.scheduled_time,
                "status": r.status,
            }
            for r in rows
        ]

    # ── Interviews this week: completed vs scheduled ────────────────────────
    async def _get_interview_week_stats(self, db: AsyncSession, college_id: uuid.UUID, total_students: int) -> dict:
        today = date.today()
        start, end = _week_bounds(today)

        base_query = (
            select(InterviewScheduleStudent.status, func.count().label("cnt"))
            .join(InterviewSchedule, InterviewSchedule.id == InterviewScheduleStudent.schedule_id)
            .where(
                InterviewSchedule.college_id == college_id,
                InterviewSchedule.scheduled_date >= start,
                InterviewSchedule.scheduled_date < end,
            )
            .group_by(InterviewScheduleStudent.status)
        )
        rows = (await db.execute(base_query)).all()
        counts = {status: cnt for status, cnt in rows}
        completed = counts.get("Completed", 0)
        scheduled = counts.get("Pending", 0)

        # No "target" field exists anywhere in the schema — this isn't a
        # stored goal, just a stand-in so the donut has a denominator.
        # Swap this for a real settings value if/when one exists.
        target = max(total_students, completed + scheduled, 1)

        return {"completed": completed, "scheduled": scheduled, "target": target}

    # ── Active domains, ranked by distinct students with a result ──────────
    # LEFT JOIN (isouter=True) so an Active domain with zero InterviewResult
    # rows still shows up here with student_count=0, instead of silently
    # disappearing. Previously this used an inner join, which meant
    # active_domains_count (a plain count of Domain rows with status=Active)
    # and this list could disagree — e.g. count=1 but list=[] when that one
    # active domain has no results yet.
    async def _get_active_domains(self, db: AsyncSession, college_id: uuid.UUID) -> list[dict]:
        query = (
            select(Domain.name, func.count(func.distinct(InterviewResult.student_id)).label("student_count"))
            .join(InterviewResult, InterviewResult.domain_id == Domain.id, isouter=True)
            .where(Domain.college_id == college_id, Domain.status == "Active")
            .group_by(Domain.name)
            .order_by(func.count(func.distinct(InterviewResult.student_id)).desc())
        )
        rows = (await db.execute(query)).all()
        return [{"name": name, "student_count": cnt} for name, cnt in rows]

    # ── Combined overview ────────────────────────────────────────────────────
    async def get_overview(self, db: AsyncSession, college_id: uuid.UUID) -> dict:
        today = date.today()

        total_students = (await db.execute(
            select(func.count()).select_from(Student).where(Student.college_id == college_id)
        )).scalar_one()

        active_domains_count = (await db.execute(
            select(func.count()).select_from(Domain).where(Domain.college_id == college_id, Domain.status == "Active")
        )).scalar_one()

        scheduled_today = (await db.execute(
            select(func.count()).select_from(InterviewSchedule).where(
                InterviewSchedule.college_id == college_id,
                InterviewSchedule.scheduled_date == today,
            )
        )).scalar_one()

        students_by_branch = await self._get_students_by_branch(db, college_id)
        top_performers = await self._get_top_performers(db, college_id)
        today_interviews = await self._get_today_interviews(db, college_id, today)
        interview_week_stats = await self._get_interview_week_stats(db, college_id, total_students)
        active_domains = await self._get_active_domains(db, college_id)

        return {
            "total_students": total_students,
            "active_domains_count": active_domains_count,
            "interviews_this_week": interview_week_stats["completed"],
            "scheduled_today": scheduled_today,
            "students_by_branch": students_by_branch,
            "top_performers": top_performers,
            "today_interviews": today_interviews,
            "interview_week_stats": interview_week_stats,
            "active_domains": active_domains,
        }


college_dashboard_service = CollegeDashboardService()