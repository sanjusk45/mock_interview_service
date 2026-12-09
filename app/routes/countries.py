from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import get_db
from app.dependencies.auth_dependencies import require_super_admin
from app.schemas.country_schema import (
    CountryRegisterRequest,
    CountryUpdateRequest,
    CountryStatusUpdateRequest,
    CountryResponse,
    CountryListResponse,
)
from app.services.country_service import country_service

router = APIRouter(
    prefix="/countries",
    tags=["Countries"],
)


# ==========================================================
# Register Country (Super Admin Only) 🔒 JWT
# ==========================================================
@router.post("/register", response_model=CountryResponse, status_code=201)
async def register_country(
    data: CountryRegisterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await country_service.register(db=db, data=data)


# ==========================================================
# Get All Countries (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("", response_model=CountryListResponse)
async def list_countries(
    is_active: bool | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await country_service.get_all(db=db, is_active=is_active, skip=skip, limit=limit)


# ==========================================================
# Get Active Countries (Public — no auth) 🌐
# Same rationale as /colleges/public — needed by pre-login forms.
# Must stay registered before "/{country_id}" below.
# ==========================================================
@router.get("/public", response_model=CountryListResponse)
async def list_countries_public(
    db: AsyncSession = Depends(get_db),
):
    return await country_service.get_all(db=db, is_active=True, skip=0, limit=200)


# ==========================================================
# Get Country By ID (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("/{country_id}", response_model=CountryResponse)
async def get_country(
    country_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await country_service.get_by_id(db=db, country_id=country_id)


# ==========================================================
# Update Country Status (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{country_id}/status", response_model=CountryResponse)
async def update_country_status(
    country_id: int,
    data: CountryStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await country_service.update_status(db=db, country_id=country_id, data=data)


# ==========================================================
# Update Country (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{country_id}", response_model=CountryResponse)
async def update_country(
    country_id: int,
    data: CountryUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await country_service.update(db=db, country_id=country_id, data=data)


# ==========================================================
# Delete Country (Super Admin Only) 🔒 JWT
# ==========================================================
@router.delete("/{country_id}")
async def delete_country(
    country_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await country_service.delete(db=db, country_id=country_id)