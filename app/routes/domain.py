# app/routes/domain.py
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import get_db
from app.dependencies.auth_dependencies import require_college_admin, require_super_admin
from app.schemas.domain_schema import (
    DomainCreateRequest,
    DomainUpdateRequest,
    DomainStatusUpdateRequest,
    DomainResponse,
    DomainListResponse,
    DomainActiveCountResponse,
)
from app.services.domain_service import domain_service

router = APIRouter(
    prefix="/domains",
    tags=["Domains"],
)


# ==========================================================
# Platform-wide Active Domains Count (Super Admin Only) 🔒 JWT
# Powers the super-admin dashboard's "Active Domains" stat — a true count
# of Active-status domains across every college, since College.domains_count
# mixes Active + Inactive together.
# NOTE: registered before "/{domain_id}" below, same reasoning as
# college.py's "/public" and "/me" routes — otherwise FastAPI would try to
# match "platform-stats" as a domain_id path param.
# ==========================================================
@router.get("/platform-stats/active-count", response_model=DomainActiveCountResponse)
async def get_active_domains_count(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),  # 🔒 JWT
):
    count = await domain_service.count_active_platform(db)
    return DomainActiveCountResponse(active_count=count)


# ==========================================================
# Create Domain (College Admin Only) 🔒 JWT
# current_user["sub"] is the college's own id — same pattern as
# student_service.get_all's college_id scoping.
# ==========================================================
@router.post("", response_model=DomainResponse, status_code=201)
async def create_domain(
    data: DomainCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),  # 🔒 JWT
):
    return await domain_service.create(
        db=db,
        college_id=uuid.UUID(current_user["sub"]),
        data=data,
    )


# ==========================================================
# List Domains (College Admin Only, scoped to own college) 🔒 JWT
# ==========================================================
@router.get("", response_model=DomainListResponse)
async def list_domains(
    status: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),  # 🔒 JWT
):
    return await domain_service.get_all(
        db=db,
        college_id=uuid.UUID(current_user["sub"]),
        status=status,
        skip=skip,
        limit=limit,
    )


# ==========================================================
# Get Domain By ID (College Admin Only) 🔒 JWT
# ==========================================================
@router.get("/{domain_id}", response_model=DomainResponse)
async def get_domain(
    domain_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),  # 🔒 JWT
):
    return await domain_service.get_by_id(
        db=db,
        domain_id=domain_id,
        college_id=uuid.UUID(current_user["sub"]),
    )


# ==========================================================
# Update Domain Name (College Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{domain_id}", response_model=DomainResponse)
async def update_domain(
    domain_id: str,
    data: DomainUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),  # 🔒 JWT
):
    return await domain_service.update(
        db=db,
        domain_id=domain_id,
        college_id=uuid.UUID(current_user["sub"]),
        data=data,
    )


# ==========================================================
# Toggle Domain Status (College Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{domain_id}/toggle-status", response_model=DomainResponse)
async def toggle_domain_status(
    domain_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),  # 🔒 JWT
):
    return await domain_service.toggle_status(
        db=db,
        domain_id=domain_id,
        college_id=uuid.UUID(current_user["sub"]),
    )


# ==========================================================
# Update Domain Status Explicitly (College Admin Only) 🔒 JWT
# ==========================================================
@router.patch("/{domain_id}/status", response_model=DomainResponse)
async def update_domain_status(
    domain_id: str,
    data: DomainStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),  # 🔒 JWT
):
    return await domain_service.update_status(
        db=db,
        domain_id=domain_id,
        college_id=uuid.UUID(current_user["sub"]),
        data=data,
    )


# ==========================================================
# Delete Domain (College Admin Only) 🔒 JWT
# ==========================================================
@router.delete("/{domain_id}")
async def delete_domain(
    domain_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),  # 🔒 JWT
):
    return await domain_service.delete(
        db=db,
        domain_id=domain_id,
        college_id=uuid.UUID(current_user["sub"]),
    )