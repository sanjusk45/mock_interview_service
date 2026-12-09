from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import get_db
from app.dependencies.auth_dependencies import require_super_admin
from app.schemas.state_schema import (
    StateRegisterRequest,
    StateUpdateRequest,
    StateStatusUpdateRequest,
    StateResponse,
    StateListResponse,
)
from app.services.state_service import state_service

router = APIRouter(
    prefix="/states",
    tags=["States"],
)


# ==========================================================
# Register State (Super Admin Only) 🔒 JWT
# ==========================================================
@router.post("/register", response_model=StateResponse, status_code=201)
async def register_state(
    data: StateRegisterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await state_service.register(db=db, data=data)


# ==========================================================
# Get All States (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("", response_model=StateListResponse)
async def list_states(
    country_id: int | None = Query(None),
    is_active: bool | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await state_service.get_all(
        db=db,
        country_id=country_id,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


# ==========================================================
# Get Active States (Public — no auth) 🌐
# Same rationale as /colleges/public and /countries/public.
# Supports filtering by country_id so the frontend can populate
# a state dropdown after the user picks a country.
# Must stay registered before "/{state_id}" below.
# ==========================================================
@router.get("/public", response_model=StateListResponse)
async def list_states_public(
    country_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    return await state_service.get_all(
        db=db,
        country_id=country_id,
        is_active=True,
        skip=0,
        limit=200,
    )


# ==========================================================
# Get State By ID (Super Admin Only) 🔒 JWT
# ==========================================================
@router.get("/{state_id}", response_model=StateResponse)
async def get_state(
    state_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await state_service.get_by_id(db=db, state_id=state_id)


# ==========================================================
# Update State Status (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{state_id}/status", response_model=StateResponse)
async def update_state_status(
    state_id: int,
    data: StateStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await state_service.update_status(db=db, state_id=state_id, data=data)


# ==========================================================
# Update State (Super Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{state_id}", response_model=StateResponse)
async def update_state(
    state_id: int,
    data: StateUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await state_service.update(db=db, state_id=state_id, data=data)


# ==========================================================
# Delete State (Super Admin Only) 🔒 JWT
# ==========================================================
@router.delete("/{state_id}")
async def delete_state(
    state_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    return await state_service.delete(db=db, state_id=state_id)