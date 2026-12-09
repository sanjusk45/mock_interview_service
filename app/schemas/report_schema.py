# app/schemas/report_schema.py
import uuid
from datetime import datetime
from pydantic import BaseModel

ALLOWED_REPORT_TYPES = {"Usage", "Summary", "Billing", "Analytics"}


class ReportGenerateRequest(BaseModel):
    type: str          # Usage | Summary | Billing | Analytics
    name: str | None = None    # optional override; auto-named if omitted


class ReportResponse(BaseModel):
    id: uuid.UUID
    name: str
    type: str
    format: str
    status: str
    file_size_bytes: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportListResponse(BaseModel):
    total: int
    items: list[ReportResponse]