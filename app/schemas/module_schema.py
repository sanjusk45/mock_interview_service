# app/schemas/module_schema.py
import uuid
from datetime import datetime
from pydantic import BaseModel

# ── Module ────────────────────────────────────────────────────────
class ModuleCreateRequest(BaseModel):
    name: str
    level: str = "Beginner"   # Beginner | Intermediate | Advanced
    duration: str | None = None

class ModuleUpdateRequest(BaseModel):
    name: str | None = None
    level: str | None = None
    duration: str | None = None

class ModuleResponse(BaseModel):
    id: uuid.UUID
    college_id: uuid.UUID
    name: str
    level: str
    duration: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class ModuleListResponse(BaseModel):
    total: int
    modules: list[ModuleResponse]

# ── Module Questions ──────────────────────────────────────────────
class ModuleQuestionImportItem(BaseModel):
    text: str
    topic: str = "General"
    type: str = "MCQ"
    difficulty: str = "Easy"
    imported_from_name: str | None = None
    imported_from_storage_key: str | None = None
    imported_from_mime_type: str | None = None

class ModuleQuestionResponse(BaseModel):
    id: uuid.UUID
    module_id: uuid.UUID
    topic_id: uuid.UUID | None
    topic: str
    text: str
    type: str
    difficulty: str
    imported_from_name: str | None
    created_at: datetime

    model_config = {"from_attributes": True}

class ModuleQuestionListResponse(BaseModel):
    total: int
    questions: list[ModuleQuestionResponse]