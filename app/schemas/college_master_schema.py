from datetime import datetime
from pydantic import BaseModel, Field


class CollegeMasterRegisterRequest(BaseModel):
    college_name: str = Field(..., min_length=1, max_length=255)
    college_code: str = Field(..., min_length=1, max_length=50)
    university_id: int


class CollegeMasterUpdateRequest(BaseModel):
    college_name: str | None = Field(None, min_length=1, max_length=255)
    college_code: str | None = Field(None, min_length=1, max_length=50)
    university_id: int | None = None


class CollegeMasterStatusUpdateRequest(BaseModel):
    is_active: bool


class CollegeMasterResponse(BaseModel):
    id: int
    college_name: str
    college_code: str
    university_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CollegeMasterListResponse(BaseModel):
    total: int
    items: list[CollegeMasterResponse]