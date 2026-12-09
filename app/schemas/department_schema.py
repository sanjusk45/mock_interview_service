# app/schemas/department_schema.py
import uuid
from datetime import datetime
from pydantic import BaseModel

class DepartmentCreateRequest(BaseModel):
    name: str
    code: str | None = None

class DepartmentResponse(BaseModel):
    id: uuid.UUID
    college_id: uuid.UUID
    name: str
    code: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class DepartmentListResponse(BaseModel):
    total: int
    departments: list[DepartmentResponse]