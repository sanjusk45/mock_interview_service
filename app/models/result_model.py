# app/models/result_model.py
import uuid
from sqlalchemy import String, Numeric, Interval, Date, DateTime, func, CheckConstraint, UniqueConstraint, SmallInteger, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database.database import Base

class InterviewResult(Base):
    __tablename__ = "interview_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    schedule_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    domain_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    duration: Mapped[str] = mapped_column(String(20), nullable=False)  # e.g. "45 min"
    verdict: Mapped[str] = mapped_column(String(20), nullable=False)
    interviewed_at: Mapped[Date] = mapped_column(Date, nullable=False)
    # One snapshot taken during the face-check gate, right before the
    # interview begins — lets the college confirm who actually sat the
    # interview alongside the Q&A log. Relative path under /uploads,
    # same convention as other file uploads in this app (topics/questions).
    start_photo_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(
            "verdict IN ('Excellent', 'Strong', 'Average', 'Poor')",
            name="results_verdict_check"
        ),
        UniqueConstraint("schedule_id", "student_id", name="uq_result_schedule_student"),
    )


class InterviewRoundResult(Base):
    __tablename__ = "interview_round_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    result_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    round: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    round_type: Mapped[str] = mapped_column(String(20), nullable=False)
    score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("round IN (1, 2, 3)", name="round_results_round_check"),
        CheckConstraint("round_type IN ('MCQ', 'Voice', 'Coding')", name="round_results_type_check"),
        UniqueConstraint("result_id", "round", name="uq_round_result"),
    )


# Per-question Q&A log — one row per question the student was asked, so the
# college can open a result and see exactly what was asked, what the student
# answered, and (for MCQ) what the correct answer was. Submitted by the AI
# agent alongside the round scores when the interview finishes.
class InterviewAnswer(Base):
    __tablename__ = "interview_answers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    result_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    round: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    question_number: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    question_type: Mapped[str] = mapped_column(String(20), nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[dict | None] = mapped_column(JSONB, nullable=True)      # MCQ options, if any
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)          # what the student answered/typed/coded
    correct_answer: Mapped[str | None] = mapped_column(Text, nullable=True) # MCQ correct option, if applicable
    is_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True) # null where "correct" isn't well-defined (Voice/Coding)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "question_type IN ('MCQ', 'Voice', 'Coding', 'Conceptual', 'Technical', 'Design', 'Behavioral')",
            name="answers_question_type_check",
        ),
        CheckConstraint("round IN (1, 2, 3)", name="answers_round_check"),
        UniqueConstraint("result_id", "round", "question_number", name="uq_answer_result_round_qn"),
    )