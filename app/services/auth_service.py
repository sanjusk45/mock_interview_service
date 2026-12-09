# app/services/auth_service.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status
from app.models.college_model import College
from app.models.college_admin_model import CollegeAdmin
from app.models.super_admin_model import SuperAdmin
from app.models.student_model import Student
from app.schemas.auth_schema import LoginRequest, TokenResponse
from app.utils.auth_utils import verify_password, create_access_token

class AuthService:

    # ── Super Admin Login ─────────────────────────────────────────
    async def super_admin_login(self, db: AsyncSession, data: LoginRequest) -> TokenResponse:
        result = await db.execute(select(SuperAdmin).where(SuperAdmin.email == data.email))
        admin = result.scalar_one_or_none()

        if not admin or not verify_password(data.password, admin.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

        if not admin.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive.")

        token = create_access_token({
            "sub": str(admin.id),
            "role": admin.role,
            "email": admin.email,
        })

        return TokenResponse(
            access_token=token,
            role=admin.role,
            name=f"{admin.first_name} {admin.last_name}",
            id=str(admin.id),
        )

    # ── College Login (the institution's own account) ──────────────
    async def college_login(self, db: AsyncSession, data: LoginRequest) -> TokenResponse:
        # college_name lives on CollegeMaster now, not College — eager-load
        # the relationship so we don't hit a lazy-load in an async context
        # (which raises MissingGreenlet, not just a plain AttributeError).
        result = await db.execute(
            select(College)
            .options(selectinload(College.college_master))
            .where(College.email == data.email)
        )
        college = result.scalar_one_or_none()

        if not college or not verify_password(data.password, college.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

        if college.status != "Active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Your account is {college.status}. Please contact the admin."
            )

        token = create_access_token({
            "sub": str(college.id),
            "role": college.role,
            "email": college.email,
        })

        return TokenResponse(
            access_token=token,
            role=college.role,
            name=college.college_master.college_name if college.college_master else "",
            id=str(college.id),
        )

    # ── College Admin Login (named staff sub-account) ──────────────
    async def college_admin_login(self, db: AsyncSession, data: LoginRequest) -> TokenResponse:
        result = await db.execute(select(CollegeAdmin).where(CollegeAdmin.email == data.email))
        admin = result.scalar_one_or_none()

        if not admin or not verify_password(data.password, admin.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

        if not admin.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive.")

        token = create_access_token({
            # IMPORTANT: "sub" must be the college_id, not admin.id — every
            # college-scoped route (domains, topics, schedules, ...) reads
            # current_user["sub"] directly as the college_id.
            "sub": str(admin.college_id),
            "role": admin.role,
            "email": admin.email,
        })

        return TokenResponse(
            access_token=token,
            role=admin.role,
            name=f"{admin.first_name} {admin.last_name}",
            id=str(admin.id),
        )

    # ── Student Login ─────────────────────────────────────────────
    async def student_login(self, db: AsyncSession, data: LoginRequest) -> TokenResponse:
        result = await db.execute(select(Student).where(Student.email == data.email))
        student = result.scalar_one_or_none()

        if not student or not verify_password(data.password, student.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

        if not student.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive.")

        token = create_access_token({
            "sub": str(student.id),
            "role": student.role,
            "email": student.email,
            "college_id": str(student.college_id) if student.college_id else None,
        })

        return TokenResponse(
            access_token=token,
            role=student.role,
            name=student.name,
            id=str(student.id),
        )

auth_service = AuthService()