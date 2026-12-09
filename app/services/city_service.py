from sqlalchemy import select, func as sa_func
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.city_model import City
from app.schemas.city_schema import (
    CityRegisterRequest,
    CityUpdateRequest,
    CityStatusUpdateRequest,
)


class CityService:

    async def register(self, db: AsyncSession, data: CityRegisterRequest) -> City:
        existing = await db.execute(
            select(City).where(
                City.district_id == data.district_id,
                City.name == data.name,
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="City already exists for this district",
            )

        city = City(district_id=data.district_id, name=data.name)
        db.add(city)
        await db.commit()
        await db.refresh(city)
        return city

    async def get_all(
        self,
        db: AsyncSession,
        district_id: int | None,
        is_active: bool | None,
        skip: int,
        limit: int,
    ):
        query = select(City)
        count_query = select(sa_func.count()).select_from(City)

        if district_id is not None:
            query = query.where(City.district_id == district_id)
            count_query = count_query.where(City.district_id == district_id)

        if is_active is not None:
            query = query.where(City.is_active == is_active)
            count_query = count_query.where(City.is_active == is_active)

        total = (await db.execute(count_query)).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(City.name))

        return {"total": total, "items": result.scalars().all()}

    async def get_by_id(self, db: AsyncSession, city_id: int) -> City:
        city = await db.get(City, city_id)
        if not city:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="City not found")
        return city

    async def update_status(self, db: AsyncSession, city_id: int, data: CityStatusUpdateRequest) -> City:
        city = await self.get_by_id(db, city_id)
        city.is_active = data.is_active
        await db.commit()
        await db.refresh(city)
        return city

    async def update(self, db: AsyncSession, city_id: int, data: CityUpdateRequest) -> City:
        city = await self.get_by_id(db, city_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(city, field, value)
        await db.commit()
        await db.refresh(city)
        return city

    async def delete(self, db: AsyncSession, city_id: int):
        city = await self.get_by_id(db, city_id)
        await db.delete(city)
        await db.commit()
        return {"detail": "City deleted successfully"}


city_service = CityService()