from sqlalchemy import select, func as sa_func
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.country_model import Country
from app.schemas.country_schema import (
    CountryRegisterRequest,
    CountryUpdateRequest,
    CountryStatusUpdateRequest,
)


class CountryService:

    async def register(self, db: AsyncSession, data: CountryRegisterRequest) -> Country:
        existing = await db.execute(select(Country).where(Country.name == data.name))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Country already exists")

        country = Country(name=data.name, code=data.code)
        db.add(country)
        await db.commit()
        await db.refresh(country)
        return country

    async def get_all(self, db: AsyncSession, is_active: bool | None, skip: int, limit: int):
        query = select(Country)
        count_query = select(sa_func.count()).select_from(Country)

        if is_active is not None:
            query = query.where(Country.is_active == is_active)
            count_query = count_query.where(Country.is_active == is_active)

        total = (await db.execute(count_query)).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(Country.name))

        return {"total": total, "items": result.scalars().all()}

    async def get_by_id(self, db: AsyncSession, country_id: int) -> Country:
        country = await db.get(Country, country_id)
        if not country:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Country not found")
        return country

    async def update_status(self, db: AsyncSession, country_id: int, data: CountryStatusUpdateRequest) -> Country:
        country = await self.get_by_id(db, country_id)
        country.is_active = data.is_active
        await db.commit()
        await db.refresh(country)
        return country

    async def update(self, db: AsyncSession, country_id: int, data: CountryUpdateRequest) -> Country:
        country = await self.get_by_id(db, country_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(country, field, value)
        await db.commit()
        await db.refresh(country)
        return country

    async def delete(self, db: AsyncSession, country_id: int):
        country = await self.get_by_id(db, country_id)
        await db.delete(country)
        await db.commit()
        return {"detail": "Country deleted successfully"}


country_service = CountryService()