from datetime import datetime
from pydantic import BaseModel, Field


class CityRegisterRequest(BaseModel):
    district_id: int
    name: str = Field(..., min_length=1, max_length=100)


class CityUpdateRequest(BaseModel):
    district_id: int | None = None
    name: str | None = Field(None, min_length=1, max_length=100)


class CityStatusUpdateRequest(BaseModel):
    is_active: bool


class CityResponse(BaseModel):
    id: int
    district_id: int
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CityListResponse(BaseModel):
    total: int
    items: list[CityResponse]