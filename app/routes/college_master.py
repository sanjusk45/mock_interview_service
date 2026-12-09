from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import get_db
from app.dependencies.auth_dependencies import require_super_admin
from app.schemas.college_master_schema import (
    CollegeMasterRegisterRequest,
    CollegeMasterUpdateRequest,
    CollegeMasterStatusUpdateRequest,
    CollegeMasterResponse,
    CollegeMasterListResponse,
)
from app.services.college_master_service import college_master_service

router = APIRouter(
    prefix="/college-master",
    tags=["College Master"],
)


# ==========================================================
# Register College Master (Super Admin Only) 🔒 JWT
# ==========================================================
@router.post("/register", response_model=CollegeMasterResponse, status_code=201)
async def register_college_master(
    data: CollegeMasterRegisterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await college_master_service.register(db=db, data=data)


# ==========================================================
# Get All College Master Records (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("", response_model=CollegeMasterListResponse)
async def list_college_master(
    university_id: int | None = Query(None),
    is_active: bool | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await college_master_service.get_all(
        db=db,
        university_id=university_id,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


# ==========================================================
# Get Active College Master Records (Public — no auth) 🌐
# Same rationale as /universities/public — supports filtering by
# university_id so the frontend can populate a college dropdown
# after a university pick, before login.
# Must stay registered before "/{college_id}" below.
# ==========================================================
@router.get("/public", response_model=CollegeMasterListResponse)
async def list_college_master_public(
    university_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    return await college_master_service.get_all(
        db=db,
        university_id=university_id,
        is_active=True,
        skip=0,
        limit=200,
    )


# ==========================================================
# Get College Master By ID (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("/{college_id}", response_model=CollegeMasterResponse)
async def get_college_master(
    college_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await college_master_service.get_by_id(db=db, college_id=college_id)


# ==========================================================
# Update College Master Status (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{college_id}/status", response_model=CollegeMasterResponse)
async def update_college_master_status(
    college_id: int,
    data: CollegeMasterStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await college_master_service.update_status(db=db, college_id=college_id, data=data)


# ==========================================================
# Update College Master (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{college_id}", response_model=CollegeMasterResponse)
async def update_college_master(
    college_id: int,
    data: CollegeMasterUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await college_master_service.update(db=db, college_id=college_id, data=data)


# ==========================================================
# Delete College Master (Super Admin Only) 🔒 JWT
# ==========================================================
@router.delete("/{college_id}")
async def delete_college_master(
    college_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await college_master_service.delete(db=db, college_id=college_id)