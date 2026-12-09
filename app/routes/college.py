# app/routes/college.py

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import get_db
from app.dependencies.auth_dependencies import require_super_admin, require_college_admin
from app.schemas.college_schema import (
    CollegeRegisterRequest,
    CollegeUpdateRequest,
    CollegeStatusUpdateRequest,
    CollegeResponse,
    CollegeListResponse,
    CollegeMeResponse,
)
from app.services.college_service import college_service

router = APIRouter(
    prefix="/colleges",
    tags=["Colleges"],
)


# ==========================================================
# Register College (Super Admin Only) 🔒 JWT
# ==========================================================
@router.post("/register", response_model=CollegeResponse, status_code=201)
async def register_college(
    data: CollegeRegisterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await college_service.register(
        db=db,
        data=data,
        created_by=int(current_user["sub"]),
    )


# ==========================================================
# Get All Colleges (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("", response_model=CollegeListResponse)
async def list_colleges(
    status: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await college_service.get_all(
        db=db,
        status=status,
        skip=skip,
        limit=limit,
    )


# ==========================================================
# Get Active Colleges (Public — no auth) 🌐
# Used by the student registration form, which runs before login and
# therefore can't call any route behind require_super_admin /
# require_college_admin. Only exposes active colleges; same shape as the
# authenticated list endpoint so the frontend can reuse existing types.
# NOTE: this must stay registered before "/{college_id}" below, otherwise
# FastAPI will try to match "public" as a college_id path param instead.
# ==========================================================
@router.get("/public", response_model=CollegeListResponse)
async def list_colleges_public(
    db: AsyncSession = Depends(get_db),
):
    return await college_service.get_all(
        db=db,
        status="Active",
        skip=0,
        limit=200,
    )


# ==========================================================
# Get My Own College Profile (College Admin — either login type) 🔒 JWT
# Powers the "Register Student" dialog on the college-admin Students page,
# which needs college_id / university_id / college_master_id / college_name
# without asking the admin to pick their own college. current_user["sub"]
# is the college's own id for BOTH college_login and college_admin_login
# (see auth_service.py) so this works regardless of login path.
# NOTE: must stay registered before "/{college_id}" below, same reason as
# "/public" above — otherwise FastAPI matches "me" as a college_id param.
# ==========================================================
@router.get("/me", response_model=CollegeMeResponse)
async def get_my_college(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),  # 🔒 JWT
):
    college = await college_service.get_my_profile(db=db, college_id=current_user["sub"])
    return CollegeMeResponse(
        **CollegeResponse.model_validate(college).model_dump(),
        college_name=college.college_master.college_name if college.college_master else "",
    )


# ==========================================================
# Get College By ID (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("/{college_id}", response_model=CollegeResponse)
async def get_college(
    college_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await college_service.get_by_id(
        db=db,
        college_id=college_id,
    )


# ==========================================================
# Update College Status (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{college_id}/status", response_model=CollegeResponse)
async def update_college_status(
    college_id: str,
    data: CollegeStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await college_service.update_status(
        db=db,
        college_id=college_id,
        data=data,
        modified_by=int(current_user["sub"]),
    )

# PATCH /api/colleges/{college_id}  ← super admin only
@router.patch("/{college_id}", response_model=CollegeResponse)
async def update_college(
    college_id: str,
    data: CollegeUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),   # 🔒 JWT
):
    return await college_service.update(db, college_id, data, modified_by=current_user["sub"])

# ==========================================================
# Delete College (Super Admin Only) 🔒 JWT
# ==========================================================
@router.delete("/{college_id}")
async def delete_college(
    college_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await college_service.delete(
        db=db,
        college_id=college_id,
    )