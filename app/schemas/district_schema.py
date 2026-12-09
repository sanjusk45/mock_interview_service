from datetime import datetime
from pydantic import BaseModel, Field


class DistrictRegisterRequest(BaseModel):
    states_id: int
    name: str = Field(..., min_length=1, max_length=100)


class DistrictUpdateRequest(BaseModel):
    states_id: int | None = None
    name: str | None = Field(None, min_length=1, max_length=100)


class DistrictStatusUpdateRequest(BaseModel):
    is_active: bool


class DistrictResponse(BaseModel):
    id: int
    states_id: int
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DistrictListResponse(BaseModel):
    total: int
    items: list[DistrictResponse]