from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import get_db
from app.dependencies.auth_dependencies import require_super_admin
from app.schemas.university_schema import (
    UniversityRegisterRequest,
    UniversityUpdateRequest,
    UniversityStatusUpdateRequest,
    UniversityResponse,
    UniversityListResponse,
)
from app.services.university_service import university_service

router = APIRouter(
    prefix="/universities",
    tags=["Universities"],
)


# ==========================================================
# Register University (Super Admin Only) 🔒 JWT
# ==========================================================
@router.post("/register", response_model=UniversityResponse, status_code=201)
async def register_university(
    data: UniversityRegisterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await university_service.register(db=db, data=data)


# ==========================================================
# Get All Universities (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("", response_model=UniversityListResponse)
async def list_universities(
    is_active: bool | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await university_service.get_all(db=db, is_active=is_active, skip=skip, limit=limit)


# ==========================================================
# Get Active Universities (Public — no auth) 🌐
# Same rationale as /countries/public — needed by pre-login forms
# (e.g. college registration form referencing a university).
# Must stay registered before "/{university_id}" below.
# ==========================================================
@router.get("/public", response_model=UniversityListResponse)
async def list_universities_public(
    db: AsyncSession = Depends(get_db),
):
    return await university_service.get_all(db=db, is_active=True, skip=0, limit=200)


# ==========================================================
# Get University By ID (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("/{university_id}", response_model=UniversityResponse)
async def get_university(
    university_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await university_service.get_by_id(db=db, university_id=university_id)


# ==========================================================
# Update University Status (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{university_id}/status", response_model=UniversityResponse)
async def update_university_status(
    university_id: int,
    data: UniversityStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await university_service.update_status(db=db, university_id=university_id, data=data)


# ==========================================================
# Update University (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{university_id}", response_model=UniversityResponse)
async def update_university(
    university_id: int,
    data: UniversityUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await university_service.update(db=db, university_id=university_id, data=data)


# ==========================================================
# Delete University (Super Admin Only) 🔒 JWT
# ==========================================================
@router.delete("/{university_id}")
async def delete_university(
    university_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await university_service.delete(db=db, university_id=university_id)