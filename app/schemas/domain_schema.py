# app/schemas/domain_schema.py
import uuid
from datetime import datetime
from pydantic import BaseModel


# ── Request ───────────────────────────────────────────────────────
class DomainCreateRequest(BaseModel):
    name: str
    status: str = "Active"  # Active | Inactive


class DomainUpdateRequest(BaseModel):
    name: str | None = None


class DomainStatusUpdateRequest(BaseModel):
    status: str  # Active | Inactive


# ── Response ──────────────────────────────────────────────────────
class DomainResponse(BaseModel):
    id: uuid.UUID
    college_id: uuid.UUID
    name: str
    status: str
    topics_count: int
    questions_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DomainListResponse(BaseModel):
    total: int
    domains: list[DomainResponse]


class DomainActiveCountResponse(BaseModel):
    active_count: int