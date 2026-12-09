# app/routes/college_admin.py
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.college_admin_schema import (
    CollegeAdminCreateRequest,
    CollegeAdminUpdateRequest,
    CollegeAdminResponse,
    CollegeAdminListResponse,
)
from app.services.college_admin_service import college_admin_service
from app.dependencies.auth_dependencies import require_college_admin

router = APIRouter(prefix="/college-admins", tags=["College Admins"])

# POST /api/college-admins  ← college admin creates a new staff admin
@router.post("", response_model=CollegeAdminResponse, status_code=201)
async def create_college_admin(
    data: CollegeAdminCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await college_admin_service.create(
        db,
        college_id=uuid.UUID(current_user["sub"]),
        data=data,
    )

# GET /api/college-admins  ← list all admins in college
@router.get("", response_model=CollegeAdminListResponse)
async def list_college_admins(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await college_admin_service.get_all(
        db,
        college_id=uuid.UUID(current_user["sub"]),
        skip=skip,
        limit=limit,
    )

# GET /api/college-admins/me  ← self profile
@router.get("/me", response_model=CollegeAdminResponse)
async def get_my_profile(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await college_admin_service.get_profile(db, current_user["sub"])

# GET /api/college-admins/{admin_id}
@router.get("/{admin_id}", response_model=CollegeAdminResponse)
async def get_college_admin(
    admin_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await college_admin_service.get_by_id(
        db,
        admin_id=admin_id,
        college_id=uuid.UUID(current_user["sub"]),
    )

# PATCH /api/college-admins/{admin_id}
@router.patch("/{admin_id}", response_model=CollegeAdminResponse)
async def update_college_admin(
    admin_id: str,
    data: CollegeAdminUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await college_admin_service.update(
        db,
        admin_id=admin_id,
        college_id=uuid.UUID(current_user["sub"]),
        data=data,
    )

# PATCH /api/college-admins/{admin_id}/toggle-active
@router.patch("/{admin_id}/toggle-active", response_model=CollegeAdminResponse)
async def toggle_college_admin_active(
    admin_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await college_admin_service.toggle_active(
        db,
        admin_id=admin_id,
        college_id=uuid.UUID(current_user["sub"]),
    )

# DELETE /api/college-admins/{admin_id}
@router.delete("/{admin_id}")
async def delete_college_admin(
    admin_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await college_admin_service.delete(
        db,
        admin_id=admin_id,
        college_id=uuid.UUID(current_user["sub"]),
    )