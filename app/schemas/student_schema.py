# app/schemas/student_schema.py
import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr

# ── Register ──────────────────────────────────────────────────────
class StudentRegisterRequest(BaseModel):
    name: str
    university_id: int
    college_master_id: int
    college_id: uuid.UUID | None = None
    college_name: str
    department_id: uuid.UUID | None = None
    department_name: str | None = None
    reg_no: str
    phone: str
    email: EmailStr
    password: str

# ── Profile Update ────────────────────────────────────────────────
class StudentUpdateRequest(BaseModel):
    name: str | None = None
    phone: str | None = None

# ── Response ──────────────────────────────────────────────────────
class StudentResponse(BaseModel):
    id: uuid.UUID
    name: str
    university_id: int
    college_master_id: int
    college_id: uuid.UUID | None
    college_name: str
    department_id: uuid.UUID | None
    department_name: str | None
    reg_no: str
    phone: str
    email: str
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class StudentListResponse(BaseModel):
    total: int
    students: list[StudentResponse]