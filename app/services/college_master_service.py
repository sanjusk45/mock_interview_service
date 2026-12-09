from sqlalchemy import select, func as sa_func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status

from app.models.college_master_model import CollegeMaster
from app.schemas.college_master_schema import (
    CollegeMasterRegisterRequest,
    CollegeMasterUpdateRequest,
    CollegeMasterStatusUpdateRequest,
)


class CollegeMasterService:

    async def register(self, db: AsyncSession, data: CollegeMasterRegisterRequest) -> CollegeMaster:
        existing = await db.execute(
            select(CollegeMaster).where(
                (CollegeMaster.college_name == data.college_name)
                | (CollegeMaster.college_code == data.college_code)
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="College name or code already exists",
            )

        college = CollegeMaster(
            college_name=data.college_name,
            college_code=data.college_code,
            university_id=data.university_id,
        )
        db.add(college)
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid university_id",
            )
        await db.refresh(college)
        return college

    async def get_all(
        self,
        db: AsyncSession,
        university_id: int | None,
        is_active: bool | None,
        skip: int,
        limit: int,
    ):
        query = select(CollegeMaster)
        count_query = select(sa_func.count()).select_from(CollegeMaster)

        if university_id is not None:
            query = query.where(CollegeMaster.university_id == university_id)
            count_query = count_query.where(CollegeMaster.university_id == university_id)

        if is_active is not None:
            query = query.where(CollegeMaster.is_active == is_active)
            count_query = count_query.where(CollegeMaster.is_active == is_active)

        total = (await db.execute(count_query)).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(CollegeMaster.college_name))

        return {"total": total, "items": result.scalars().all()}

    async def get_by_id(self, db: AsyncSession, college_id: int) -> CollegeMaster:
        college = await db.get(CollegeMaster, college_id)
        if not college:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")
        return college

    async def update_status(self, db: AsyncSession, college_id: int, data: CollegeMasterStatusUpdateRequest) -> CollegeMaster:
        college = await self.get_by_id(db, college_id)
        college.is_active = data.is_active
        await db.commit()
        await db.refresh(college)
        return college

    async def update(self, db: AsyncSession, college_id: int, data: CollegeMasterUpdateRequest) -> CollegeMaster:
        college = await self.get_by_id(db, college_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(college, field, value)
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid university_id, or name/code already taken",
            )
        await db.refresh(college)
        return college

    async def delete(self, db: AsyncSession, college_id: int):
        college = await self.get_by_id(db, college_id)
        await db.delete(college)
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete: this college is referenced by other records",
            )
        return {"detail": "College deleted successfully"}


college_master_service = CollegeMasterService()