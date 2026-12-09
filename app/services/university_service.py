from sqlalchemy import select, func as sa_func
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.university_model import University
from app.schemas.university_schema import (
    UniversityRegisterRequest,
    UniversityUpdateRequest,
    UniversityStatusUpdateRequest,
)


class UniversityService:

    async def register(self, db: AsyncSession, data: UniversityRegisterRequest) -> University:
        existing = await db.execute(select(University).where(University.name == data.name))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="University already exists")

        university = University(name=data.name)
        db.add(university)
        await db.commit()
        await db.refresh(university)
        return university

    async def get_all(self, db: AsyncSession, is_active: bool | None, skip: int, limit: int):
        query = select(University)
        count_query = select(sa_func.count()).select_from(University)

        if is_active is not None:
            query = query.where(University.is_active == is_active)
            count_query = count_query.where(University.is_active == is_active)

        total = (await db.execute(count_query)).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(University.name))

        return {"total": total, "items": result.scalars().all()}

    async def get_by_id(self, db: AsyncSession, university_id: int) -> University:
        university = await db.get(University, university_id)
        if not university:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="University not found")
        return university

    async def update_status(self, db: AsyncSession, university_id: int, data: UniversityStatusUpdateRequest) -> University:
        university = await self.get_by_id(db, university_id)
        university.is_active = data.is_active
        await db.commit()
        await db.refresh(university)
        return university

    async def update(self, db: AsyncSession, university_id: int, data: UniversityUpdateRequest) -> University:
        university = await self.get_by_id(db, university_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(university, field, value)
        await db.commit()
        await db.refresh(university)
        return university

    async def delete(self, db: AsyncSession, university_id: int):
        university = await self.get_by_id(db, university_id)
        await db.delete(university)
        await db.commit()
        return {"detail": "University deleted successfully"}


university_service = UniversityService()