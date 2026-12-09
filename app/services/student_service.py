# app/services/student_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status
from sqlalchemy import case
from app.models.student_model import Student
from app.models.college_model import College
from app.models.university_model import University
from app.models.college_master_model import CollegeMaster
from app.models.interview_schedule_model import InterviewScheduleStudent
from app.schemas.student_schema import StudentRegisterRequest, StudentUpdateRequest
from app.utils.auth_utils import hash_password

class StudentService:

    # ── Register ──────────────────────────────────────────────────
    async def register(self, db: AsyncSession, data: StudentRegisterRequest) -> Student:
        # University must exist
        university = (await db.execute(
            select(University).where(University.id == data.university_id)
        )).scalar_one_or_none()
        if not university:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected university was not found.")

        # College master must exist
        college_master = (await db.execute(
            select(CollegeMaster).where(CollegeMaster.id == data.college_master_id)
        )).scalar_one_or_none()
        if not college_master:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected college was not found.")

        # A student must be linked to a real, registered college account.
        # Without this, students who typed a custom/unlisted college name at
        # registration would end up with college_id = None and silently
        # vanish from every college admin's student list (get_all below
        # filters strictly by college_id), with no error ever surfaced.
        if not data.college_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please select your college from the list. If it isn't listed yet, ask your college admin to register it first.",
            )

        college = (await db.execute(
            select(College).where(College.id == data.college_id)
        )).scalar_one_or_none()
        if not college:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected college was not found.")

        # Check duplicate email
        if (await db.execute(select(Student).where(Student.email == data.email))).scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered.")

        # Check duplicate reg_no within same college_master (matches DB unique constraint)
        if (await db.execute(
            select(Student).where(
                Student.college_master_id == data.college_master_id,
                Student.reg_no == data.reg_no,
            )
        )).scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Register number already exists in this college.")

        student = Student(
            **data.model_dump(exclude={"password"}),
            password_hash=hash_password(data.password),
        )
        db.add(student)

        # Keep College.students_count in sync — it's a stored counter, not
        # computed on the fly (see college_model.py), so it must be
        # incremented explicitly here, in the same transaction as the
        # student insert, so the two can never drift apart.
        college.students_count += 1

        await db.commit()
        await db.refresh(student)
        return student

    # ── Get profile (self) ────────────────────────────────────────
    async def get_profile(self, db: AsyncSession, student_id: str) -> Student:
        student = (await db.execute(
            select(Student).where(Student.id == student_id)
        )).scalar_one_or_none()
        if not student:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
        return student

    # ── Update profile (self) ─────────────────────────────────────
    async def update_profile(
        self,
        db: AsyncSession,
        student_id: str,
        data: StudentUpdateRequest,
    ) -> Student:
        student = await self.get_profile(db, student_id)
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(student, field, value)
        await db.commit()
        await db.refresh(student)
        return student

    # ── List (college admin scoped) ───────────────────────────────
    async def get_all(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        department_id: uuid.UUID | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(Student).where(Student.college_id == college_id)
        if department_id:
            query = query.where(Student.department_id == department_id)
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        students = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "students": students}

    # ── Count (super admin scoped, platform-wide, optional filters) ─
    # Distinct from get_all above: get_all is college-scoped (mandatory
    # college_id from the JWT) and returns full student rows for a table.
    # This is super-admin-scoped (no college_id required), takes optional
    # university_id / college_id filters matching the dashboard's filter
    # dropdowns, and returns only a count — no row data needed for a stat card.
    async def get_count(
        self,
        db: AsyncSession,
        university_id: int | None = None,
        college_id: uuid.UUID | None = None,
    ) -> int:
        query = select(func.count()).select_from(Student)
        if university_id:
            query = query.where(Student.university_id == university_id)
        if college_id:
            query = query.where(Student.college_id == college_id)
        return (await db.execute(query)).scalar_one()

    # ── List (super admin scoped, platform-wide, with interview counts) ─
    # Powers the new super-admin "Students" page. Distinct from get_all
    # above: get_all is college-scoped (mandatory college_id from the JWT)
    # and returns bare Student rows for a college admin's own table. This
    # is super-admin-scoped (no college_id required), takes the same
    # optional university_id / college_id filters as get_count, and enriches
    # each student row with two counts pulled from InterviewScheduleStudent:
    # scheduled_count (every enrollment row, any status) and completed_count
    # (status == "Completed" only) — matching the "total scheduled and total
    # completed side by side" requirement for the page.
    async def get_all_platform(
        self,
        db: AsyncSession,
        university_id: int | None = None,
        college_id: uuid.UUID | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        base_query = select(Student)
        if university_id:
            base_query = base_query.where(Student.university_id == university_id)
        if college_id:
            base_query = base_query.where(Student.college_id == college_id)

        total = (await db.execute(
            select(func.count()).select_from(base_query.subquery())
        )).scalar_one()

        query = (
            select(
                Student,
                func.count(InterviewScheduleStudent.id).label("scheduled_count"),
                func.sum(
                    case((InterviewScheduleStudent.status == "Completed", 1), else_=0)
                ).label("completed_count"),
            )
            .outerjoin(InterviewScheduleStudent, InterviewScheduleStudent.student_id == Student.id)
            .group_by(Student.id)
            .order_by(Student.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        if university_id:
            query = query.where(Student.university_id == university_id)
        if college_id:
            query = query.where(Student.college_id == college_id)

        rows = (await db.execute(query)).all()

        students = [
            {
                "id": student.id,
                "name": student.name,
                "email": student.email,
                "phone": student.phone,
                "reg_no": student.reg_no,
                "university_id": student.university_id,
                "college_id": student.college_id,
                "college_name": student.college_name,
                "department_id": student.department_id,
                "department_name": student.department_name,
                "is_active": student.is_active,
                "created_at": student.created_at,
                "scheduled_count": scheduled_count or 0,
                "completed_count": int(completed_count or 0),
            }
            for student, scheduled_count, completed_count in rows
        ]
        return {"total": total, "students": students}

    # ── Get by ID (college admin) ─────────────────────────────────
    async def get_by_id(self, db: AsyncSession, student_id: str) -> Student:
        student = (await db.execute(
            select(Student).where(Student.id == student_id)
        )).scalar_one_or_none()
        if not student:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
        return student

    # ── Toggle active (college admin) ─────────────────────────────
    async def toggle_active(self, db: AsyncSession, student_id: str) -> Student:
        student = await self.get_by_id(db, student_id)
        student.is_active = not student.is_active
        await db.commit()
        await db.refresh(student)
        return student

    # ── Delete (college admin) ────────────────────────────────────
    async def delete(self, db: AsyncSession, student_id: str) -> dict:
        student = await self.get_by_id(db, student_id)

        # Mirror the increment in register() — decrement the owning
        # college's students_count so it stays accurate after deletion.
        # student.college_id can be None (see the register() comment
        # about custom/unlisted colleges), so guard against that case.
        if student.college_id:
            college = (await db.execute(
                select(College).where(College.id == student.college_id)
            )).scalar_one_or_none()
            if college and college.students_count > 0:
                college.students_count -= 1

        await db.delete(student)
        await db.commit()
        return {"message": "Student deleted successfully."}

student_service = StudentService()