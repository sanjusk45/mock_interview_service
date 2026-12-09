# app/services/interview_list_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.interview_schedule_model import InterviewSchedule, InterviewScheduleStudent
from app.models.student_model import Student
from app.models.domain_model import Domain


class InterviewListService:

    # ── College-admin "Interviews" page ─────────────────────────────────────
    # The existing /schedules endpoints are schedule-level (one row per
    # department+domain batch, students hidden behind a join table). This
    # page wants one row PER STUDENT per interview, with names already
    # resolved — so it's a separate read model rather than reusing
    # schedule_service.get_all, which would need every caller to also fetch
    # /schedules/{id}/students and re-flatten client-side.
    async def list_interviews(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        status: str | None = None,
        domain_id: uuid.UUID | None = None,
        department_id: uuid.UUID | None = None,
        search: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = (
            select(
                InterviewScheduleStudent.id,
                InterviewScheduleStudent.schedule_id,
                InterviewScheduleStudent.student_id,
                InterviewScheduleStudent.status,
                Student.name.label("student_name"),
                Student.department_name.label("department_name"),
                Domain.name.label("domain_name"),
                InterviewSchedule.type,
                InterviewSchedule.difficulty,
                InterviewSchedule.scheduled_date,
                InterviewSchedule.scheduled_time,
                InterviewSchedule.department_id,
            )
            .join(InterviewSchedule, InterviewSchedule.id == InterviewScheduleStudent.schedule_id)
            .join(Student, Student.id == InterviewScheduleStudent.student_id)
            .join(Domain, Domain.id == InterviewSchedule.domain_id)
            .where(InterviewSchedule.college_id == college_id)
        )

        if status:
            query = query.where(InterviewScheduleStudent.status == status)
        if domain_id:
            query = query.where(InterviewSchedule.domain_id == domain_id)
        if department_id:
            query = query.where(InterviewSchedule.department_id == department_id)
        if search:
            query = query.where(Student.name.ilike(f"%{search}%"))

        query = query.order_by(InterviewSchedule.scheduled_date.desc(), InterviewSchedule.scheduled_time.desc())

        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        rows = (await db.execute(query.offset(skip).limit(limit))).all()

        items = [
            {
                "id": r.id,
                "schedule_id": r.schedule_id,
                "student_id": r.student_id,
                "student_name": r.student_name,
                "department_name": r.department_name,
                "domain_name": r.domain_name,
                "type": r.type,
                "difficulty": r.difficulty,
                "scheduled_date": r.scheduled_date,
                "scheduled_time": r.scheduled_time,
                "status": r.status,
            }
            for r in rows
        ]
        return {"total": total, "items": items}


interview_list_service = InterviewListService()