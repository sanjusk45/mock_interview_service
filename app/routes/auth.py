# app/routes/auth.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.auth_schema import LoginRequest, TokenResponse
from app.services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])

# POST /api/auth/super-admin/login
@router.post("/super-admin/login", response_model=TokenResponse)
async def super_admin_login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    return await auth_service.super_admin_login(db, data)

# POST /api/auth/college/login
@router.post("/college/login", response_model=TokenResponse)
async def college_login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    return await auth_service.college_login(db, data)

# POST /api/auth/college-admin/login
@router.post("/college-admin/login", response_model=TokenResponse)
async def college_admin_login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    return await auth_service.college_admin_login(db, data)

# POST /api/auth/student/login
@router.post("/student/login", response_model=TokenResponse)
async def student_login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    return await auth_service.student_login(db, data)