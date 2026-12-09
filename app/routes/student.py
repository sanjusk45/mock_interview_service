# app/routes/student.py
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.student_schema import (
    StudentRegisterRequest,
    StudentUpdateRequest,
    StudentResponse,
    StudentListResponse,
)
from app.services.student_service import student_service
from app.dependencies.auth_dependencies import (
    require_college_admin,
    require_student,
    require_super_admin,
)

router = APIRouter(prefix="/students", tags=["Students"])

# POST /api/students/register  ← public (register page)
@router.post("/register", response_model=StudentResponse, status_code=201)
async def register_student(
    data: StudentRegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    return await student_service.register(db, data)

# GET /api/students/me  ← student self profile
@router.get("/me", response_model=StudentResponse)
async def get_my_profile(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_student),          # 🔒 JWT
):
    return await student_service.get_profile(db, current_user["sub"])

# PATCH /api/students/me  ← student update own profile
@router.patch("/me", response_model=StudentResponse)
async def update_my_profile(
    data: StudentUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_student),          # 🔒 JWT
):
    return await student_service.update_profile(db, current_user["sub"], data)

# GET /api/students/count  ← super admin only, platform-wide with optional filters
# NOTE: this must be declared BEFORE /{student_id} below, otherwise FastAPI
# will try to match "count" as a student_id path param and the route below
# will shadow this one.
@router.get("/count")
async def count_students(
    university_id: int | None = Query(None),
    college_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),      # 🔒 JWT, role=ADMIN
):
    total = await student_service.get_count(
        db,
        university_id=university_id,
        college_id=college_id,
    )
    return {"total": total}

# GET /api/students/platform-list  ← super admin only, full student details
# platform-wide with interview scheduled/completed counts per student.
# NOTE: also declared before /{student_id}, same reasoning as /count above.
@router.get("/platform-list")
async def list_students_platform(
    university_id: int | None = Query(None),
    college_id: uuid.UUID | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),      # 🔒 JWT, role=ADMIN
):
    return await student_service.get_all_platform(
        db,
        university_id=university_id,
        college_id=college_id,
        skip=skip,
        limit=limit,
    )

# GET /api/students  ← college admin only
@router.get("", response_model=StudentListResponse)
async def list_students(
    department_id: uuid.UUID | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await student_service.get_all(
        db,
        college_id=uuid.UUID(current_user["sub"]),
        department_id=department_id,
        skip=skip,
        limit=limit,
    )

# GET /api/students/{student_id}  ← college admin only
@router.get("/{student_id}", response_model=StudentResponse)
async def get_student(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await student_service.get_by_id(db, student_id)

# PATCH /api/students/{student_id}/toggle-active  ← college admin only
@router.patch("/{student_id}/toggle-active", response_model=StudentResponse)
async def toggle_student_active(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await student_service.toggle_active(db, student_id)

# DELETE /api/students/{student_id}  ← college admin only
@router.delete("/{student_id}")
async def delete_student(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await student_service.delete(db, student_id)