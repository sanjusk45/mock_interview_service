# app/schemas/interview_list_schema.py
import uuid
from datetime import date, time
from pydantic import BaseModel


class InterviewListItem(BaseModel):
    id: uuid.UUID                  # interview_schedule_students.id — unique per row
    schedule_id: uuid.UUID
    student_id: uuid.UUID
    student_name: str
    department_name: str | None
    domain_name: str
    type: str                      # MCQ | Voice | Coding | Technical | Conceptual
    difficulty: str                # Easy | Medium | Hard
    scheduled_date: date
    scheduled_time: time
    status: str                    # per-student status: Pending | Completed | Absent | Cancelled


class InterviewListResponse(BaseModel):
    total: int
    items: list[InterviewListItem]