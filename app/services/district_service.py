from sqlalchemy import select, func as sa_func
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.district_model import District
from app.schemas.district_schema import (
    DistrictRegisterRequest,
    DistrictUpdateRequest,
    DistrictStatusUpdateRequest,
)


class DistrictService:

    async def register(self, db: AsyncSession, data: DistrictRegisterRequest) -> District:
        existing = await db.execute(
            select(District).where(
                District.states_id == data.states_id,
                District.name == data.name,
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="District already exists for this state",
            )

        district = District(states_id=data.states_id, name=data.name)
        db.add(district)
        await db.commit()
        await db.refresh(district)
        return district

    async def get_all(
        self,
        db: AsyncSession,
        states_id: int | None,
        is_active: bool | None,
        skip: int,
        limit: int,
    ):
        query = select(District)
        count_query = select(sa_func.count()).select_from(District)

        if states_id is not None:
            query = query.where(District.states_id == states_id)
            count_query = count_query.where(District.states_id == states_id)

        if is_active is not None:
            query = query.where(District.is_active == is_active)
            count_query = count_query.where(District.is_active == is_active)

        total = (await db.execute(count_query)).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(District.name))

        return {"total": total, "items": result.scalars().all()}

    async def get_by_id(self, db: AsyncSession, district_id: int) -> District:
        district = await db.get(District, district_id)
        if not district:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="District not found")
        return district

    async def update_status(self, db: AsyncSession, district_id: int, data: DistrictStatusUpdateRequest) -> District:
        district = await self.get_by_id(db, district_id)
        district.is_active = data.is_active
        await db.commit()
        await db.refresh(district)
        return district

    async def update(self, db: AsyncSession, district_id: int, data: DistrictUpdateRequest) -> District:
        district = await self.get_by_id(db, district_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(district, field, value)
        await db.commit()
        await db.refresh(district)
        return district

    async def delete(self, db: AsyncSession, district_id: int):
        district = await self.get_by_id(db, district_id)
        await db.delete(district)
        await db.commit()
        return {"detail": "District deleted successfully"}


district_service = DistrictService()