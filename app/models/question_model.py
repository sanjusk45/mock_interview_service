# app/models/question_model.py
import uuid
from sqlalchemy import String, Text, DateTime, func, CheckConstraint, BigInteger
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database.database import Base

class Question(Base):
    __tablename__ = "questions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    topic_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    text: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False, default="MCQ")
    difficulty: Mapped[str] = mapped_column(String(10), nullable=False, default="Easy")

    # MCQ specific
    options: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    correct_option: Mapped[str | None] = mapped_column(String(10), nullable=True)

    # Reference/expected answer — for Coding (a sample solution) and Voice/
    # Conceptual/etc. (a model answer). Previously there was nowhere for
    # this to live at all: a bulk-uploaded file's "Answer:" section (code
    # solutions, explanations) was read by the extractor and then silently
    # thrown away, because only options/correct_option (MCQ-only) existed.
    # That meant every Coding/Voice question went into interviews with no
    # ground truth for the grader to check the candidate's answer against.
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)

    # File attachment
    attachment_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    attachment_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    attachment_storage_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    attachment_mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    attachment_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(
            "type IN ('MCQ', 'Voice', 'Coding', 'Conceptual', 'Technical', 'Design', 'Behavioral')",
            name="questions_type_check"
        ),
        CheckConstraint(
            "difficulty IN ('Easy', 'Medium', 'Hard')",
            name="questions_difficulty_check"
        ),
    )