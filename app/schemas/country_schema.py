#app/schemas/country_schema.py
from datetime import datetime
from pydantic import BaseModel, Field


class CountryRegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    code: str | None = Field(None, min_length=2, max_length=3)


class CountryUpdateRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    code: str | None = Field(None, min_length=2, max_length=3)


class CountryStatusUpdateRequest(BaseModel):
    is_active: bool


class CountryResponse(BaseModel):
    id: int
    name: str
    code: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CountryListResponse(BaseModel):
    total: int
    items: list[CountryResponse]