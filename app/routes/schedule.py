# app/routes/schedule.py
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.schedule_schema import (
    ScheduleCreateRequest,
    ScheduleStatusUpdateRequest,
    ScheduleResponse,
    ScheduleListResponse,
    ScheduleStudentResponse,
    ScheduleStudentListResponse,
)
from app.services.schedule_service import schedule_service
from app.dependencies.auth_dependencies import require_college_admin, require_student, require_super_admin

router = APIRouter(prefix="/schedules", tags=["Schedules"])

# GET /api/schedules/platform-stats/today-count  ← super admin only
# Powers the super-admin dashboard's "Interviews / Day" stat — count of
# schedules whose scheduled_date is today, across the whole platform,
# optionally narrowed by university_id / college_id (matching the
# dashboard's University / College filter dropdowns).
# NOTE: registered before "/{schedule_id}" and after "/me" — both are
# literal path segments and must be declared ahead of the "/{schedule_id}"
# catch-all, same reasoning as student.py's "/count" route.
@router.get("/platform-stats/today-count")
async def get_today_interviews_count(
    university_id: int | None = Query(None),
    college_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),      # 🔒 JWT, role=ADMIN
):
    today_count = await schedule_service.count_today_platform(
        db,
        university_id=university_id,
        college_id=college_id,
    )
    return {"today_count": today_count}

# POST /api/schedules  ← college admin only
# Auto-enrolls all active students in the department
@router.post("", response_model=ScheduleResponse, status_code=201)
async def create_schedule(
    data: ScheduleCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await schedule_service.create(
        db,
        college_id=uuid.UUID(current_user["sub"]),
        created_by=uuid.UUID(current_user["sub"]),
        data=data,
    )

# GET /api/schedules  ← college admin only
@router.get("", response_model=ScheduleListResponse)
async def list_schedules(
    department_id: uuid.UUID | None = Query(None),
    status: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await schedule_service.get_all(
        db,
        college_id=uuid.UUID(current_user["sub"]),
        department_id=department_id,
        status=status,
        skip=skip,
        limit=limit,
    )

# GET /api/schedules/me  ← student: see my scheduled interviews
@router.get("/me", response_model=ScheduleListResponse)
async def get_my_schedules(
    status: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_student),          # 🔒 JWT
):
    return await schedule_service.get_my_schedules(
        db,
        student_id=uuid.UUID(current_user["sub"]),
        status=status,
        skip=skip,
        limit=limit,
    )

# GET /api/schedules/{schedule_id}  ← college admin only
@router.get("/{schedule_id}", response_model=ScheduleResponse)
async def get_schedule(
    schedule_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await schedule_service.get_by_id(
        db,
        schedule_id=schedule_id,
        college_id=uuid.UUID(current_user["sub"]),
    )

# PATCH /api/schedules/{schedule_id}/status  ← college admin only
@router.patch("/{schedule_id}/status", response_model=ScheduleResponse)
async def update_schedule_status(
    schedule_id: str,
    data: ScheduleStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await schedule_service.update_status(
        db,
        schedule_id=schedule_id,
        college_id=uuid.UUID(current_user["sub"]),
        data=data,
    )

# DELETE /api/schedules/{schedule_id}  ← college admin only
@router.delete("/{schedule_id}")
async def delete_schedule(
    schedule_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await schedule_service.delete(
        db,
        schedule_id=schedule_id,
        college_id=uuid.UUID(current_user["sub"]),
    )

# GET /api/schedules/{schedule_id}/students  ← college admin only
@router.get("/{schedule_id}/students", response_model=ScheduleStudentListResponse)
async def get_schedule_students(
    schedule_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await schedule_service.get_students(
        db,
        schedule_id=schedule_id,
        college_id=uuid.UUID(current_user["sub"]),
        skip=skip,
        limit=limit,
    )

# PATCH /api/schedules/{schedule_id}/students/{student_id}/notify  ← college admin only
@router.patch("/{schedule_id}/students/{student_id}/notify", response_model=ScheduleStudentResponse)
async def mark_student_notified(
    schedule_id: str,
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await schedule_service.mark_notified(db, schedule_id=schedule_id, student_id=student_id)

# GET /api/schedules/{schedule_id}/interview-content  ← student (must be enrolled)
# Used by the mock-interview agent to fetch everything it needs (schedule
# type/difficulty + every question across the domain's topics) in one call,
# scoped to schedules the calling student is actually enrolled in.
@router.get("/{schedule_id}/interview-content")
async def get_interview_content(
    schedule_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_student),          # 🔒 JWT
):
    return await schedule_service.get_interview_content(
        db,
        schedule_id=schedule_id,
        student_id=uuid.UUID(current_user["sub"]),
    )