from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import get_db
from app.dependencies.auth_dependencies import require_super_admin
from app.schemas.district_schema import (
    DistrictRegisterRequest,
    DistrictUpdateRequest,
    DistrictStatusUpdateRequest,
    DistrictResponse,
    DistrictListResponse,
)
from app.services.district_service import district_service

router = APIRouter(
    prefix="/districts",
    tags=["Districts"],
)


# ==========================================================
# Register District (Super Admin Only) 🔒 JWT
# ==========================================================
@router.post("/register", response_model=DistrictResponse, status_code=201)
async def register_district(
    data: DistrictRegisterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await district_service.register(db=db, data=data)


# ==========================================================
# Get All Districts (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("", response_model=DistrictListResponse)
async def list_districts(
    states_id: int | None = Query(None),
    is_active: bool | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await district_service.get_all(
        db=db,
        states_id=states_id,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


# ==========================================================
# Get Active Districts (Public — no auth) 🌐
# Same rationale as /states/public — supports filtering by states_id
# so the frontend can populate a district dropdown after the state pick.
# Must stay registered before "/{district_id}" below.
# ==========================================================
@router.get("/public", response_model=DistrictListResponse)
async def list_districts_public(
    states_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    return await district_service.get_all(
        db=db,
        states_id=states_id,
        is_active=True,
        skip=0,
        limit=200,
    )


# ==========================================================
# Get District By ID (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("/{district_id}", response_model=DistrictResponse)
async def get_district(
    district_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await district_service.get_by_id(db=db, district_id=district_id)


# ==========================================================
# Update District Status (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{district_id}/status", response_model=DistrictResponse)
async def update_district_status(
    district_id: int,
    data: DistrictStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await district_service.update_status(db=db, district_id=district_id, data=data)


# ==========================================================
# Update District (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{district_id}", response_model=DistrictResponse)
async def update_district(
    district_id: int,
    data: DistrictUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await district_service.update(db=db, district_id=district_id, data=data)


# ==========================================================
# Delete District (Super Admin Only) 🔒 JWT
# ==========================================================
@router.delete("/{district_id}")
async def delete_district(
    district_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await district_service.delete(db=db, district_id=district_id)