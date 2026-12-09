# app/schemas/question_schema.py
import uuid
from datetime import datetime
from pydantic import BaseModel
from typing import Any

class McqOption(BaseModel):
    id: str       # "a", "b", "c", "d"
    label: str    # "Queue", "Stack", etc.

class QuestionCreateRequest(BaseModel):
    text: str
    type: str = "MCQ"
    difficulty: str = "Easy"
    options: list[McqOption] | None = None       # MCQ only
    correct_option: str | None = None            # MCQ only e.g. "b"
    answer: str | None = None                    # Coding/Voice reference answer

class QuestionUpdateRequest(BaseModel):
    text: str | None = None
    type: str | None = None
    difficulty: str | None = None
    options: list[McqOption] | None = None
    correct_option: str | None = None
    answer: str | None = None

class QuestionAttachmentUpdate(BaseModel):
    attachment_name: str
    attachment_url: str
    attachment_storage_key: str
    attachment_mime_type: str
    attachment_size_bytes: int

class QuestionResponse(BaseModel):
    id: uuid.UUID
    topic_id: uuid.UUID
    text: str
    type: str
    difficulty: str
    options: list[Any] | None
    correct_option: str | None
    answer: str | None
    attachment_name: str | None
    attachment_url: str | None
    attachment_mime_type: str | None
    attachment_size_bytes: int | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class QuestionListResponse(BaseModel):
    total: int
    questions: list[QuestionResponse]