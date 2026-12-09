# app/services/department_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status
from app.models.department_model import Department
from app.schemas.department_schema import DepartmentCreateRequest

class DepartmentService:

    # ── Create ────────────────────────────────────────────────────
    async def create(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        data: DepartmentCreateRequest,
    ) -> Department:
        # Check duplicate name within college
        existing = await db.execute(
            select(Department).where(
                Department.college_id == college_id,
                Department.name == data.name,
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Department already exists in this college.",
            )

        dept = Department(
            college_id=college_id,
            name=data.name,
            code=data.code,
        )
        db.add(dept)
        await db.commit()
        await db.refresh(dept)
        return dept

    # ── List (scoped to college) ──────────────────────────────────
    async def get_all(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(Department).where(Department.college_id == college_id)
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        departments = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "departments": departments}

    # ── Get by ID ─────────────────────────────────────────────────
    async def get_by_id(
        self,
        db: AsyncSession,
        department_id: str,
        college_id: uuid.UUID,
    ) -> Department:
        dept = (
            await db.execute(
                select(Department).where(
                    Department.id == department_id,
                    Department.college_id == college_id,
                )
            )
        ).scalar_one_or_none()
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
        return dept

    # ── Delete ────────────────────────────────────────────────────
    async def delete(
        self,
        db: AsyncSession,
        department_id: str,
        college_id: uuid.UUID,
    ) -> dict:
        dept = await self.get_by_id(db, department_id, college_id)
        await db.delete(dept)
        await db.commit()
        return {"message": "Department deleted successfully."}

department_service = DepartmentService()