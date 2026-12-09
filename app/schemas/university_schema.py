from datetime import datetime
from pydantic import BaseModel, Field


class UniversityRegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)


class UniversityUpdateRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)


class UniversityStatusUpdateRequest(BaseModel):
    is_active: bool


class UniversityResponse(BaseModel):
    id: int
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UniversityListResponse(BaseModel):
    total: int
    items: list[UniversityResponse]