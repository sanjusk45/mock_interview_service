# app/schemas/topic_schema.py
import uuid
from datetime import datetime
from pydantic import BaseModel

class TopicCreateRequest(BaseModel):
    name: str

class TopicUpdateRequest(BaseModel):
    name: str | None = None

class TopicAttachmentUpdate(BaseModel):
    attachment_name: str
    attachment_url: str
    attachment_storage_key: str
    attachment_mime_type: str
    attachment_size_bytes: int

class TopicResponse(BaseModel):
    id: uuid.UUID
    domain_id: uuid.UUID
    name: str
    questions_count: int
    attachment_name: str | None
    attachment_url: str | None
    attachment_mime_type: str | None
    attachment_size_bytes: int | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class TopicListResponse(BaseModel):
    total: int
    topics: list[TopicResponse]