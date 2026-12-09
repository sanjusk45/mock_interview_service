# app/schemas/schedule_schema.py
import uuid
from datetime import date, time, datetime
from pydantic import BaseModel

class ScheduleCreateRequest(BaseModel):
    department_id: uuid.UUID
    domain_id: uuid.UUID
    type: str = "Technical"
    difficulty: str = "Medium"
    scheduled_date: date
    scheduled_time: time

class ScheduleStatusUpdateRequest(BaseModel):
    status: str  # Scheduled | Ongoing | Completed | Cancelled

class ScheduleResponse(BaseModel):
    id: uuid.UUID
    college_id: uuid.UUID
    department_id: uuid.UUID
    domain_id: uuid.UUID
    domain_name: str | None = None   # 👈 NEW — resolved domain name for display
    type: str
    difficulty: str
    scheduled_date: date
    scheduled_time: time
    status: str
    created_by: uuid.UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class ScheduleListResponse(BaseModel):
    total: int
    schedules: list[ScheduleResponse]

# ── Per-student schedule entry ────────────────────────────────────
class ScheduleStudentResponse(BaseModel):
    id: uuid.UUID
    schedule_id: uuid.UUID
    student_id: uuid.UUID
    status: str
    notified_at: datetime | None

    model_config = {"from_attributes": True}

class ScheduleStudentListResponse(BaseModel):
    total: int
    students: list[ScheduleStudentResponse]