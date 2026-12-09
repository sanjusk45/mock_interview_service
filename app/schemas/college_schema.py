# app/schemas/college_schema.py
import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr


# ── Request ───────────────────────────────────────────────────────
class CollegeRegisterRequest(BaseModel):
    college_master_id: int
    university_id: int
    email: EmailStr
    contact_number: str
    address_line1: str | None = None
    address_line2: str | None = None
    country_id: int | None = None
    state_id: int | None = None
    district_id: int | None = None
    city_id: int | None = None
    pin_code: str | None = None
    password: str


class CollegeStatusUpdateRequest(BaseModel):
    status: str  # Active | Suspended | Rejected | Pending


class CollegeUpdateRequest(BaseModel):
    college_master_id: int | None = None
    university_id: int | None = None
    email: EmailStr | None = None
    contact_number: str | None = None
    address_line1: str | None = None
    address_line2: str | None = None
    country_id: int | None = None
    state_id: int | None = None
    district_id: int | None = None
    city_id: int | None = None
    pin_code: str | None = None
    fcm_token: str | None = None


# ── Response ──────────────────────────────────────────────────────
class CollegeResponse(BaseModel):
    id: uuid.UUID
    college_master_id: int
    university_id: int
    email: str
    contact_number: str
    address_line1: str | None
    address_line2: str | None
    country_id: int | None
    state_id: int | None
    district_id: int | None
    city_id: int | None
    pin_code: str | None
    role: str
    students_count: int
    domains_count: int
    status: str
    fcm_token: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CollegeListResponse(BaseModel):
    total: int
    colleges: list[CollegeResponse]


# GET /colleges/me — same fields as CollegeResponse, plus college_name
# resolved server-side from CollegeMaster (College itself has no name
# column — see college_service.py, register() only ever sets
# college_master_id). Saves the frontend a second round trip to
# collegeMasterApi just to display/submit the college's own name.
class CollegeMeResponse(CollegeResponse):
    college_name: str