# app/services/schedule_service.py
import uuid
from datetime import datetime, timezone, date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status
from app.models.interview_schedule_model import InterviewSchedule, InterviewScheduleStudent
from app.models.student_model import Student
from app.models.topic_model import Topic
from app.models.question_model import Question
from app.models.domain_model import Domain
from app.models.college_model import College
from app.schemas.schedule_schema import ScheduleCreateRequest, ScheduleStatusUpdateRequest

ALLOWED_TYPES = {"MCQ", "Voice", "Coding", "Technical", "Conceptual"}
ALLOWED_DIFFICULTIES = {"Easy", "Medium", "Hard"}
ALLOWED_STATUSES = {"Scheduled", "Ongoing", "Completed", "Cancelled"}

class ScheduleService:

    # ── Create schedule + auto-enroll all dept students ───────────
    async def create(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        created_by: uuid.UUID,
        data: ScheduleCreateRequest,
    ) -> InterviewSchedule:
        if data.type not in ALLOWED_TYPES:
            raise HTTPException(status_code=400, detail=f"Invalid type. Allowed: {ALLOWED_TYPES}")
        if data.difficulty not in ALLOWED_DIFFICULTIES:
            raise HTTPException(status_code=400, detail=f"Invalid difficulty. Allowed: {ALLOWED_DIFFICULTIES}")

        # Create schedule
        schedule = InterviewSchedule(
            college_id=college_id,
            department_id=data.department_id,
            domain_id=data.domain_id,
            type=data.type,
            difficulty=data.difficulty,
            scheduled_date=data.scheduled_date,
            scheduled_time=data.scheduled_time,
            created_by=created_by,
        )
        db.add(schedule)
        await db.flush()  # get schedule.id before commit

        # Auto-enroll all active students in the department
        students = (await db.execute(
            select(Student).where(
                Student.college_id == college_id,
                Student.department_id == data.department_id,
                Student.is_active == True,
            )
        )).scalars().all()

        for student in students:
            db.add(InterviewScheduleStudent(
                schedule_id=schedule.id,
                student_id=student.id,
            ))

        await db.commit()
        await db.refresh(schedule)
        return schedule

    # ── List (scoped to college) ──────────────────────────────────
    async def get_all(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        department_id: uuid.UUID | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(InterviewSchedule).where(InterviewSchedule.college_id == college_id)
        if department_id:
            query = query.where(InterviewSchedule.department_id == department_id)
        if status:
            query = query.where(InterviewSchedule.status == status)
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        schedules = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "schedules": schedules}

    # ── Platform-wide: interviews scheduled today (Super Admin) ────
    # Powers the super-admin dashboard's "Interviews / Day" stat. Distinct
    # from get_all above: get_all is college-admin scoped (mandatory
    # college_id from JWT) and returns full rows; this is super-admin
    # scoped (no college_id required), filters by today's scheduled_date,
    # and returns only a count. InterviewSchedule stores college_id but not
    # university_id directly, so the university filter goes through a
    # subquery against College — same relationship the dashboard already
    # uses for its college dropdown (college.university_id).
    async def count_today_platform(
        self,
        db: AsyncSession,
        university_id: int | None = None,
        college_id: uuid.UUID | None = None,
    ) -> int:
        today = date.today()
        query = select(func.count()).select_from(InterviewSchedule).where(
            InterviewSchedule.scheduled_date == today
        )
        if college_id:
            query = query.where(InterviewSchedule.college_id == college_id)
        elif university_id:
            college_ids_subq = select(College.id).where(College.university_id == university_id)
            query = query.where(InterviewSchedule.college_id.in_(college_ids_subq))
        return (await db.execute(query)).scalar_one()

    # ── Get by ID ─────────────────────────────────────────────────
    async def get_by_id(
        self,
        db: AsyncSession,
        schedule_id: str,
        college_id: uuid.UUID,
    ) -> InterviewSchedule:
        schedule = (await db.execute(
            select(InterviewSchedule).where(
                InterviewSchedule.id == schedule_id,
                InterviewSchedule.college_id == college_id,
            )
        )).scalar_one_or_none()
        if not schedule:
            raise HTTPException(status_code=404, detail="Schedule not found.")
        return schedule

    # ── Update status ─────────────────────────────────────────────
    async def update_status(
        self,
        db: AsyncSession,
        schedule_id: str,
        college_id: uuid.UUID,
        data: ScheduleStatusUpdateRequest,
    ) -> InterviewSchedule:
        if data.status not in ALLOWED_STATUSES:
            raise HTTPException(status_code=400, detail=f"Invalid status. Allowed: {ALLOWED_STATUSES}")
        schedule = await self.get_by_id(db, schedule_id, college_id)
        schedule.status = data.status
        await db.commit()
        await db.refresh(schedule)
        return schedule

    # ── Delete ────────────────────────────────────────────────────
    async def delete(
        self,
        db: AsyncSession,
        schedule_id: str,
        college_id: uuid.UUID,
    ) -> dict:
        schedule = await self.get_by_id(db, schedule_id, college_id)
        await db.delete(schedule)
        await db.commit()
        return {"message": "Schedule deleted successfully."}

    # ── List enrolled students ────────────────────────────────────
    async def get_students(
        self,
        db: AsyncSession,
        schedule_id: str,
        college_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        await self.get_by_id(db, schedule_id, college_id)
        query = select(InterviewScheduleStudent).where(
            InterviewScheduleStudent.schedule_id == schedule_id
        )
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        students = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "students": students}

    # ── Mark notification sent ────────────────────────────────────
    async def mark_notified(
        self,
        db: AsyncSession,
        schedule_id: str,
        student_id: str,
    ) -> InterviewScheduleStudent:
        entry = (await db.execute(
            select(InterviewScheduleStudent).where(
                InterviewScheduleStudent.schedule_id == schedule_id,
                InterviewScheduleStudent.student_id == student_id,
            )
        )).scalar_one_or_none()
        if not entry:
            raise HTTPException(status_code=404, detail="Student schedule entry not found.")
        entry.notified_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(entry)
        return entry

    # ── Student: get my schedules ─────────────────────────────────
    # Returns each schedule's resolved domain_name alongside domain_id so
    # the student UI can display a real name instead of a raw UUID.
    # InterviewSchedule has no ORM relationship() to Domain (just a bare
    # domain_id FK column), so we join Domain manually here rather than
    # using joinedload().
    async def get_my_schedules(
        self,
        db: AsyncSession,
        student_id: uuid.UUID,
        status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = (
            select(InterviewSchedule, Domain.name.label("domain_name"))
            .join(InterviewScheduleStudent, InterviewScheduleStudent.schedule_id == InterviewSchedule.id)
            .outerjoin(Domain, Domain.id == InterviewSchedule.domain_id)
            .where(InterviewScheduleStudent.student_id == student_id)
        )
        if status:
            query = query.where(InterviewSchedule.status == status)

        # Separate, join-free count query — counting rows doesn't need
        # the Domain join.
        count_query = (
            select(func.count())
            .select_from(InterviewSchedule)
            .join(InterviewScheduleStudent, InterviewScheduleStudent.schedule_id == InterviewSchedule.id)
            .where(InterviewScheduleStudent.student_id == student_id)
        )
        if status:
            count_query = count_query.where(InterviewSchedule.status == status)
        total = (await db.execute(count_query)).scalar_one()

        rows = (await db.execute(query.offset(skip).limit(limit))).all()

        schedules = [
            {
                "id": schedule.id,
                "college_id": schedule.college_id,
                "department_id": schedule.department_id,
                "domain_id": schedule.domain_id,
                "domain_name": domain_name,
                "type": schedule.type,
                "difficulty": schedule.difficulty,
                "scheduled_date": schedule.scheduled_date,
                "scheduled_time": schedule.scheduled_time,
                "status": schedule.status,
                "created_by": schedule.created_by,
                "created_at": schedule.created_at,
                "updated_at": schedule.updated_at,
            }
            for schedule, domain_name in rows
        ]
        return {"total": total, "schedules": schedules}

    # ── Student: get everything needed to run one interview ────────
    # The mock-interview agent previously had to call THREE admin-only
    # endpoints (GET /schedules/{id}, GET /domains/{id}/topics,
    # GET /topics/{id}/questions) using the *student's* JWT — all three
    # require require_college_admin, so every one of those calls returned
    # 403 for a real student session. The agent silently swallowed that
    # and fell back to a hardcoded generic question set (type "Voice",
    # only 3 Voice questions in it) regardless of what the schedule's
    # actual type was — which is exactly why an "MCQ" interview appeared
    # to switch to "Voice" with only 3 questions.
    # This single endpoint is student-accessible (scoped to schedules the
    # student is actually enrolled in) and returns the schedule's type/
    # difficulty plus every question across its domain's topics in one call.
    async def get_interview_content(
        self,
        db: AsyncSession,
        schedule_id: str,
        student_id: uuid.UUID,
    ) -> dict:
        enrollment = (await db.execute(
            select(InterviewScheduleStudent).where(
                InterviewScheduleStudent.schedule_id == schedule_id,
                InterviewScheduleStudent.student_id == student_id,
            )
        )).scalar_one_or_none()
        if not enrollment:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not enrolled in this interview schedule.",
            )

        # Without this, a student can re-open an already-finished interview
        # and sit through the whole thing again — the questions get served
        # again fine, but /api/results rejects the second submission at the
        # very end (UniqueConstraint on schedule_id+student_id in
        # result_service.submit), so it silently fails to save after the
        # student has already spent the time redoing it. Block the restart
        # up front instead, with a clear reason, before any time is wasted.
        if enrollment.status == "Completed":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already completed this interview.",
            )

        schedule = (await db.execute(
            select(InterviewSchedule).where(InterviewSchedule.id == schedule_id)
        )).scalar_one_or_none()
        if not schedule:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found.")

        domain = (await db.execute(
            select(Domain).where(Domain.id == schedule.domain_id)
        )).scalar_one_or_none()

        topics = (await db.execute(
            select(Topic).where(Topic.domain_id == schedule.domain_id)
        )).scalars().all()
        topic_ids = [t.id for t in topics]
        topic_names = {t.id: t.name for t in topics}

        questions = []
        if topic_ids:
            questions = (await db.execute(
                select(Question).where(Question.topic_id.in_(topic_ids))
            )).scalars().all()

        return {
            "schedule": {
                "id": schedule.id,
                "type": schedule.type,
                "difficulty": schedule.difficulty,
                "domain_id": schedule.domain_id,
                "domain_name": domain.name if domain else None,
            },
            "questions": [
                {
                    "id": q.id,
                    "text": q.text,
                    "type": q.type,
                    "difficulty": q.difficulty,
                    "topic": topic_names.get(q.topic_id, "General"),
                    "options": q.options,
                    "correct_option": q.correct_option,
                    # Reference solution/model answer for Coding & Voice
                    # questions, so the agent's grader has something to
                    # check the candidate's answer against instead of
                    # guessing correctness blind.
                    "answer": q.answer,
                }
                for q in questions
            ],
        }

schedule_service = ScheduleService()