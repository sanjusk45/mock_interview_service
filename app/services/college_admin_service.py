# app/services/college_admin_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status
from app.models.college_admin_model import CollegeAdmin
from app.schemas.college_admin_schema import CollegeAdminCreateRequest, CollegeAdminUpdateRequest
from app.utils.auth_utils import hash_password

class CollegeAdminService:

    # ── Create ────────────────────────────────────────────────────
    async def create(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        data: CollegeAdminCreateRequest,
    ) -> CollegeAdmin:
        if (await db.execute(select(CollegeAdmin).where(CollegeAdmin.email == data.email))).scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered.")

        admin = CollegeAdmin(
            college_id=college_id,
            first_name=data.first_name,
            last_name=data.last_name,
            email=data.email,
            phone=data.phone,
            password_hash=hash_password(data.password),
        )
        db.add(admin)
        await db.commit()
        await db.refresh(admin)
        return admin

    # ── List (scoped to college) ──────────────────────────────────
    async def get_all(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(CollegeAdmin).where(CollegeAdmin.college_id == college_id)
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        admins = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "admins": admins}

    # ── Get by ID ─────────────────────────────────────────────────
    async def get_by_id(
        self,
        db: AsyncSession,
        admin_id: str,
        college_id: uuid.UUID,
    ) -> CollegeAdmin:
        admin = (await db.execute(
            select(CollegeAdmin).where(
                CollegeAdmin.id == admin_id,
                CollegeAdmin.college_id == college_id,
            )
        )).scalar_one_or_none()
        if not admin:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College admin not found.")
        return admin

    # ── Get profile (self) ────────────────────────────────────────
    async def get_profile(self, db: AsyncSession, admin_id: str) -> CollegeAdmin:
        admin = (await db.execute(
            select(CollegeAdmin).where(CollegeAdmin.id == admin_id)
        )).scalar_one_or_none()
        if not admin:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admin not found.")
        return admin

    # ── Update ────────────────────────────────────────────────────
    async def update(
        self,
        db: AsyncSession,
        admin_id: str,
        college_id: uuid.UUID,
        data: CollegeAdminUpdateRequest,
    ) -> CollegeAdmin:
        admin = await self.get_by_id(db, admin_id, college_id)
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(admin, field, value)
        await db.commit()
        await db.refresh(admin)
        return admin

    # ── Toggle active ─────────────────────────────────────────────
    async def toggle_active(
        self,
        db: AsyncSession,
        admin_id: str,
        college_id: uuid.UUID,
    ) -> CollegeAdmin:
        admin = await self.get_by_id(db, admin_id, college_id)
        admin.is_active = not admin.is_active
        await db.commit()
        await db.refresh(admin)
        return admin

    # ── Delete ────────────────────────────────────────────────────
    async def delete(
        self,
        db: AsyncSession,
        admin_id: str,
        college_id: uuid.UUID,
    ) -> dict:
        admin = await self.get_by_id(db, admin_id, college_id)
        await db.delete(admin)
        await db.commit()
        return {"message": "College admin deleted successfully."}

college_admin_service = CollegeAdminService()