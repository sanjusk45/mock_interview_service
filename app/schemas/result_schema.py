# app/schemas/result_schema.py
import uuid
from datetime import date, datetime
from pydantic import BaseModel

# ── Round result ──────────────────────────────────────────────────
class RoundResultItem(BaseModel):
    round: int          # 1 | 2 | 3
    round_type: str     # MCQ | Voice | Coding
    score: float

# ── Per-question Q&A log item ──────────────────────────────────────
class AnswerItem(BaseModel):
    round: int                          # 1 | 2 | 3
    question_number: int
    question_type: str                  # MCQ | Voice | Coding | Conceptual | Technical | Design | Behavioral
    question_text: str
    options: dict | None = None         # MCQ options, if any
    answer_text: str                    # what the student answered/typed/coded
    correct_answer: str | None = None   # MCQ correct option, if applicable
    is_correct: bool | None = None      # null where "correct" isn't well-defined (Voice/Coding)

# ── Submit result (from AI agent after interview) ─────────────────
class ResultSubmitRequest(BaseModel):
    schedule_id: uuid.UUID
    student_id: uuid.UUID
    domain_id: uuid.UUID
    score: float                        # overall average
    duration: str                       # e.g. "60 min"
    verdict: str                        # Excellent | Strong | Average | Poor
    interviewed_at: date
    rounds: list[RoundResultItem]       # per-round scores
    answers: list[AnswerItem] = []      # full per-question Q&A log (optional — older agent calls without it still work)
    start_photo_base64: str | None = None  # face-check snapshot taken right before the interview started (data URL or raw base64, optional)

# ── Response ──────────────────────────────────────────────────────
class RoundResultResponse(BaseModel):
    id: uuid.UUID
    result_id: uuid.UUID
    round: int
    round_type: str
    score: float
    created_at: datetime

    model_config = {"from_attributes": True}

class ResultResponse(BaseModel):
    id: uuid.UUID
    schedule_id: uuid.UUID
    student_id: uuid.UUID
    domain_id: uuid.UUID
    domain_name: str
    type: str
    score: float
    duration: str
    verdict: str
    interviewed_at: date
    start_photo_url: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class AnswerResponse(BaseModel):
    id: uuid.UUID
    round: int
    question_number: int
    question_type: str
    question_text: str
    options: dict | None = None
    answer_text: str
    correct_answer: str | None = None
    is_correct: bool | None = None
    created_at: datetime

    model_config = {"from_attributes": True}

class ResultDetailResponse(ResultResponse):
    rounds: list[RoundResultResponse]
    answers: list[AnswerResponse]

class ResultListResponse(BaseModel):
    total: int
    results: list[ResultResponse]