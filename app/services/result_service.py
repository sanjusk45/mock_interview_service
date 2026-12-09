# app/services/result_service.py
import base64
import os
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status
from app.models.result_model import InterviewResult, InterviewRoundResult, InterviewAnswer
from app.models.domain_model import Domain
from app.models.interview_schedule_model import InterviewScheduleStudent, InterviewSchedule
from app.schemas.result_schema import ResultSubmitRequest
from app.utils.file_upload_utils import UPLOAD_DIR, ensure_folder

ALLOWED_VERDICTS = {"Excellent", "Strong", "Average", "Poor"}


def _save_start_photo(raw: str) -> str | None:
    """
    Decode the base64 face-check snapshot the agent sends alongside a result
    and save it to disk under app/uploads/start_photos, same convention as
    the other file uploads (topics/questions/modules) in this app. Returns
    the relative /uploads/... URL to store on the result row, or None if the
    data couldn't be decoded (never raises — a bad/missing photo shouldn't
    block saving the rest of the result).
    """
    try:
        data = raw.split(",", 1)[1] if "," in raw else raw
        image_bytes = base64.b64decode(data)
        if not image_bytes:
            return None
        folder_path = ensure_folder("start_photos")
        filename = f"{uuid.uuid4().hex}.jpg"
        with open(os.path.join(folder_path, filename), "wb") as f:
            f.write(image_bytes)
        return f"/uploads/start_photos/{filename}"
    except Exception:
        return None


class ResultService:

    # ── Helper: once no enrolled student on this schedule is still
    # "Pending", the schedule itself (shared across everyone on it) is
    # done — mark it Completed. Absent/Cancelled students count as
    # "resolved" too, so one no-show doesn't leave the schedule stuck
    # on "Scheduled" forever.
    async def _maybe_complete_schedule(self, db: AsyncSession, schedule_id) -> None:
        still_pending = (await db.execute(
            select(func.count()).select_from(InterviewScheduleStudent).where(
                InterviewScheduleStudent.schedule_id == schedule_id,
                InterviewScheduleStudent.status == "Pending",
            )
        )).scalar_one()
        if still_pending == 0:
            schedule = (await db.execute(
                select(InterviewSchedule).where(InterviewSchedule.id == schedule_id)
            )).scalar_one_or_none()
            if schedule and schedule.status not in ("Completed", "Cancelled"):
                schedule.status = "Completed"

    # ── Submit result (called by AI agent) ────────────────────────
    async def submit(
        self,
        db: AsyncSession,
        data: ResultSubmitRequest,
    ) -> dict:
        if data.verdict not in ALLOWED_VERDICTS:
            raise HTTPException(status_code=400, detail=f"Invalid verdict. Allowed: {ALLOWED_VERDICTS}")

        # Prevent duplicate result for same student + schedule
        if (await db.execute(
            select(InterviewResult).where(
                InterviewResult.schedule_id == data.schedule_id,
                InterviewResult.student_id == data.student_id,
            )
        )).scalar_one_or_none():
            # Self-heal: a result already exists (e.g. saved before this
            # Completed-status logic existed), but the enrollment might
            # still be stuck on "Pending" since nothing ever fixed it after
            # the fact. Fix it here too so it can't stay stuck forever.
            enrollment = (await db.execute(
                select(InterviewScheduleStudent).where(
                    InterviewScheduleStudent.schedule_id == data.schedule_id,
                    InterviewScheduleStudent.student_id == data.student_id,
                )
            )).scalar_one_or_none()
            if enrollment and enrollment.status != "Completed":
                enrollment.status = "Completed"
                await self._maybe_complete_schedule(db, data.schedule_id)
                await db.commit()
            raise HTTPException(status_code=400, detail="Result already submitted for this student and schedule.")

        start_photo_url = _save_start_photo(data.start_photo_base64) if data.start_photo_base64 else None

        result = InterviewResult(
            schedule_id=data.schedule_id,
            student_id=data.student_id,
            domain_id=data.domain_id,
            score=data.score,
            duration=data.duration,
            verdict=data.verdict,
            interviewed_at=data.interviewed_at,
            start_photo_url=start_photo_url,
        )
        db.add(result)
        await db.flush()

        # Save per-round scores
        for r in data.rounds:
            db.add(InterviewRoundResult(
                result_id=result.id,
                round=r.round,
                round_type=r.round_type,
                score=r.score,
            ))

        # Save the per-question Q&A log — this is what lets the college open
        # a result later and see exactly what was asked and how the student
        # answered, instead of just the aggregate score.
        for a in data.answers:
            db.add(InterviewAnswer(
                result_id=result.id,
                round=a.round,
                question_number=a.question_number,
                question_type=a.question_type,
                question_text=a.question_text,
                options=a.options,
                answer_text=a.answer_text,
                correct_answer=a.correct_answer,
                is_correct=a.is_correct,
            ))

        # Mark THIS student's enrollment as Completed — this is the field
        # the college-admin "Interviews" page reads directly
        # (InterviewScheduleStudent.status). Nothing was updating it before,
        # so it stayed "Pending" forever even after a result was saved.
        enrollment = (await db.execute(
            select(InterviewScheduleStudent).where(
                InterviewScheduleStudent.schedule_id == data.schedule_id,
                InterviewScheduleStudent.student_id == data.student_id,
            )
        )).scalar_one_or_none()
        if enrollment:
            enrollment.status = "Completed"
            await self._maybe_complete_schedule(db, data.schedule_id)

        await db.commit()
        await db.refresh(result)

        # submit_result's response_model is ResultResponse, which needs
        # domain_name (joined from Domain) and type (joined from
        # InterviewSchedule) — neither lives on InterviewResult itself.
        # Returning the bare ORM row here always failed FastAPI's response
        # validation (500, *after* the save had already committed) — this
        # was happening on every successful submission, not just this one.
        domain_name = (await db.execute(
            select(Domain.name).where(Domain.id == result.domain_id)
        )).scalar_one_or_none() or ""
        itype = (await db.execute(
            select(InterviewSchedule.type).where(InterviewSchedule.id == result.schedule_id)
        )).scalar_one_or_none() or ""

        return self._to_response_dict(result, domain_name, itype)

    # ── List results (college admin) ──────────────────────────────
    async def get_all(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        schedule_id: uuid.UUID | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = (
            select(InterviewResult, Domain.name.label("domain_name"), InterviewSchedule.type.label("type"))
            .join(InterviewSchedule, InterviewSchedule.id == InterviewResult.schedule_id)
            .join(Domain, Domain.id == InterviewResult.domain_id)
            .where(InterviewSchedule.college_id == college_id)
        )
        if schedule_id:
            query = query.where(InterviewResult.schedule_id == schedule_id)
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        rows = (await db.execute(query.offset(skip).limit(limit))).all()
        results = [self._to_response_dict(r, domain_name, itype) for r, domain_name, itype in rows]
        return {"total": total, "results": results}

    # ── Get by ID with rounds + Q&A answers ────────────────────────
    async def get_by_id(
        self,
        db: AsyncSession,
        result_id: str,
        college_id: uuid.UUID | None = None,
    ) -> dict:
        query = (
            select(InterviewResult, Domain.name.label("domain_name"), InterviewSchedule.type.label("type"))
            .join(Domain, Domain.id == InterviewResult.domain_id)
            .join(InterviewSchedule, InterviewSchedule.id == InterviewResult.schedule_id)
            .where(InterviewResult.id == result_id)
        )
        # Scope to the requesting college so one college admin can't pull up
        # a result belonging to another college just by guessing/incrementing
        # a result_id.
        if college_id:
            query = query.where(InterviewSchedule.college_id == college_id)

        row = (await db.execute(query)).first()
        if not row:
            raise HTTPException(status_code=404, detail="Result not found.")
        result, domain_name, itype = row

        rounds = (await db.execute(
            select(InterviewRoundResult)
            .where(InterviewRoundResult.result_id == result_id)
            .order_by(InterviewRoundResult.round)
        )).scalars().all()

        answers = (await db.execute(
            select(InterviewAnswer)
            .where(InterviewAnswer.result_id == result_id)
            .order_by(InterviewAnswer.round, InterviewAnswer.question_number)
        )).scalars().all()

        return {
            "result": self._to_response_dict(result, domain_name, itype),
            "rounds": rounds,
            "answers": answers,
        }

    # ── Student: get my results ───────────────────────────────────
    async def get_my_results(
        self,
        db: AsyncSession,
        student_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = (
            select(InterviewResult, Domain.name.label("domain_name"), InterviewSchedule.type.label("type"))
            .join(Domain, Domain.id == InterviewResult.domain_id)
            .join(InterviewSchedule, InterviewSchedule.id == InterviewResult.schedule_id)
            .where(InterviewResult.student_id == student_id)
        )
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        rows = (await db.execute(query.offset(skip).limit(limit))).all()
        results = [self._to_response_dict(r, domain_name, itype) for r, domain_name, itype in rows]
        return {"total": total, "results": results}

    # ── Helper: ORM row + domain_name + type -> ResultResponse-shaped dict ─
    def _to_response_dict(self, result: InterviewResult, domain_name: str, itype: str) -> dict:
        return {
            "id": result.id,
            "schedule_id": result.schedule_id,
            "student_id": result.student_id,
            "domain_id": result.domain_id,
            "domain_name": domain_name,
            "type": itype,
            "score": result.score,
            "duration": result.duration,
            "verdict": result.verdict,
            "interviewed_at": result.interviewed_at,
            "start_photo_url": result.start_photo_url,
            "created_at": result.created_at,
            "updated_at": result.updated_at,
        }

result_service = ResultService()