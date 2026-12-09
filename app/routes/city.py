from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import get_db
from app.dependencies.auth_dependencies import require_super_admin
from app.schemas.city_schema import (
    CityRegisterRequest,
    CityUpdateRequest,
    CityStatusUpdateRequest,
    CityResponse,
    CityListResponse,
)
from app.services.city_service import city_service

router = APIRouter(
    prefix="/cities",
    tags=["Cities"],
)


# ==========================================================
# Register City (Super Admin Only) 🔒 JWT
# ==========================================================
@router.post("/register", response_model=CityResponse, status_code=201)
async def register_city(
    data: CityRegisterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await city_service.register(db=db, data=data)


# ==========================================================
# Get All Cities (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("", response_model=CityListResponse)
async def list_cities(
    district_id: int | None = Query(None),
    is_active: bool | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await city_service.get_all(
        db=db,
        district_id=district_id,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


# ==========================================================
# Get Active Cities (Public — no auth) 🌐
# Same rationale as /districts/public — supports filtering by district_id
# so the frontend can populate a city dropdown after the district pick.
# Must stay registered before "/{city_id}" below.
# ==========================================================
@router.get("/public", response_model=CityListResponse)
async def list_cities_public(
    district_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    return await city_service.get_all(
        db=db,
        district_id=district_id,
        is_active=True,
        skip=0,
        limit=200,
    )


# ==========================================================
# Get City By ID (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("/{city_id}", response_model=CityResponse)
async def get_city(
    city_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await city_service.get_by_id(db=db, city_id=city_id)


# ==========================================================
# Update City Status (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{city_id}/status", response_model=CityResponse)
async def update_city_status(
    city_id: int,
    data: CityStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await city_service.update_status(db=db, city_id=city_id, data=data)


# ==========================================================
# Update City (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{city_id}", response_model=CityResponse)
async def update_city(
    city_id: int,
    data: CityUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await city_service.update(db=db, city_id=city_id, data=data)


# ==========================================================
# Delete City (Super Admin Only) 🔒 JWT
# ==========================================================
@router.delete("/{city_id}")
async def delete_city(
    city_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await city_service.delete(db=db, city_id=city_id)