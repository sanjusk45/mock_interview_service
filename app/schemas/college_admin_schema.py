# app/schemas/college_admin_schema.py
import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr

class CollegeAdminCreateRequest(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    password: str
    phone: str | None = None

class CollegeAdminUpdateRequest(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None

class CollegeAdminResponse(BaseModel):
    id: uuid.UUID
    college_id: uuid.UUID
    first_name: str
    last_name: str
    email: str
    phone: str | None
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class CollegeAdminListResponse(BaseModel):
    total: int
    admins: list[CollegeAdminResponse]