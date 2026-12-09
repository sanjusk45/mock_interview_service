from datetime import datetime
from pydantic import BaseModel, Field


class StateRegisterRequest(BaseModel):
    country_id: int
    name: str = Field(..., min_length=1, max_length=100)


class StateUpdateRequest(BaseModel):
    country_id: int | None = None
    name: str | None = Field(None, min_length=1, max_length=100)


class StateStatusUpdateRequest(BaseModel):
    is_active: bool


class StateResponse(BaseModel):
    id: int
    country_id: int
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class StateListResponse(BaseModel):
    total: int
    items: list[StateResponse]