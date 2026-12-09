from sqlalchemy import select, func as sa_func
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.state_model import State
from app.schemas.state_schema import (
    StateRegisterRequest,
    StateUpdateRequest,
    StateStatusUpdateRequest,
)


class StateService:

    async def register(self, db: AsyncSession, data: StateRegisterRequest) -> State:
        existing = await db.execute(
            select(State).where(
                State.country_id == data.country_id,
                State.name == data.name,
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="State already exists for this country",
            )

        state = State(country_id=data.country_id, name=data.name)
        db.add(state)
        await db.commit()
        await db.refresh(state)
        return state

    async def get_all(
        self,
        db: AsyncSession,
        country_id: int | None,
        is_active: bool | None,
        skip: int,
        limit: int,
    ):
        query = select(State)
        count_query = select(sa_func.count()).select_from(State)

        if country_id is not None:
            query = query.where(State.country_id == country_id)
            count_query = count_query.where(State.country_id == country_id)

        if is_active is not None:
            query = query.where(State.is_active == is_active)
            count_query = count_query.where(State.is_active == is_active)

        total = (await db.execute(count_query)).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(State.name))

        return {"total": total, "items": result.scalars().all()}

    async def get_by_id(self, db: AsyncSession, state_id: int) -> State:
        state = await db.get(State, state_id)
        if not state:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="State not found")
        return state

    async def update_status(self, db: AsyncSession, state_id: int, data: StateStatusUpdateRequest) -> State:
        state = await self.get_by_id(db, state_id)
        state.is_active = data.is_active
        await db.commit()
        await db.refresh(state)
        return state

    async def update(self, db: AsyncSession, state_id: int, data: StateUpdateRequest) -> State:
        state = await self.get_by_id(db, state_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(state, field, value)
        await db.commit()
        await db.refresh(state)
        return state

    async def delete(self, db: AsyncSession, state_id: int):
        state = await self.get_by_id(db, state_id)
        await db.delete(state)
        await db.commit()
        return {"detail": "State deleted successfully"}


state_service = StateService()