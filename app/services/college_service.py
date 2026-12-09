# app/services/college_service.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload
from passlib.context import CryptContext
from fastapi import HTTPException, status
from app.models.college_model import College
from app.schemas.college_schema import (
    CollegeRegisterRequest,
    CollegeStatusUpdateRequest,
    CollegeUpdateRequest,
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class CollegeService:

    # ── Register ──────────────────────────────────────────────────
    async def register(
        self,
        db: AsyncSession,
        data: CollegeRegisterRequest,
        created_by: int | None = None,
    ) -> College:

        existing_email = await db.execute(
            select(College).where(College.email == data.email)
        )
        if existing_email.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered."
            )

        college = College(
            college_master_id=data.college_master_id,
            university_id=data.university_id,
            email=data.email,
            contact_number=data.contact_number,
            address_line1=data.address_line1,
            address_line2=data.address_line2,
            country_id=data.country_id,
            state_id=data.state_id,
            district_id=data.district_id,
            city_id=data.city_id,
            pin_code=data.pin_code,
            password_hash=pwd_context.hash(data.password),
            created_by=created_by,
        )
        db.add(college)
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid college_master_id, university_id, or location reference.",
            )
        await db.refresh(college)
        return college

    # ── List all ──────────────────────────────────────────────────
    async def get_all(
        self,
        db: AsyncSession,
        status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(College)
        if status:
            query = query.where(College.status == status)

        total_result = await db.execute(select(func.count()).select_from(query.subquery()))
        total = total_result.scalar_one()

        result = await db.execute(query.offset(skip).limit(limit))
        colleges = result.scalars().all()

        return {"total": total, "colleges": colleges}

    # ── Get by ID ─────────────────────────────────────────────────
    async def get_by_id(self, db: AsyncSession, college_id: str) -> College:
        result = await db.execute(
            select(College).where(College.id == college_id)
        )
        college = result.scalar_one_or_none()
        if not college:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="College not found."
            )
        return college

    # ── Get my own profile (college admin — either login type) ─────
    # current_user["sub"] is always the college's own id for both
    # college_login and college_admin_login (see auth_service.py), so this
    # is safe for either session type. Eager-loads college_master the same
    # way auth_service.college_login does, to avoid a lazy-load
    # MissingGreenlet error in this async context.
    async def get_my_profile(self, db: AsyncSession, college_id: str) -> College:
        result = await db.execute(
            select(College)
            .options(selectinload(College.college_master))
            .where(College.id == college_id)
        )
        college = result.scalar_one_or_none()
        if not college:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="College not found."
            )
        return college

    # ── Update status ─────────────────────────────────────────────
    async def update_status(
        self,
        db: AsyncSession,
        college_id: str,
        data: CollegeStatusUpdateRequest,
        modified_by: int | None = None,
    ) -> College:
        allowed = {"Active", "Suspended", "Rejected", "Pending"}
        if data.status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Allowed: {allowed}"
            )

        college = await self.get_by_id(db, college_id)
        college.status = data.status
        college.modified_by = modified_by
        await db.commit()
        await db.refresh(college)
        return college

    # ── Update details ────────────────────────────────────────────
    async def update(
        self,
        db: AsyncSession,
        college_id: str,
        data: CollegeUpdateRequest,
        modified_by: int | None = None,
    ) -> College:
        college = await self.get_by_id(db, college_id)

        updates = data.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(college, field, value)

        college.modified_by = modified_by
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid reference id, or email already in use.",
            )
        await db.refresh(college)
        return college

    # ── Delete ────────────────────────────────────────────────────
    async def delete(self, db: AsyncSession, college_id: str) -> dict:
        college = await self.get_by_id(db, college_id)
        await db.delete(college)
        await db.commit()
        return {"message": "College deleted successfully."}


college_service = CollegeService()