# app/models/learning_module_model.py
import uuid
from sqlalchemy import String, Text, DateTime, func, CheckConstraint, UniqueConstraint, BigInteger
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.database.database import Base

class Module(Base):
    __tablename__ = "modules"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    college_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    level: Mapped[str] = mapped_column(String(20), nullable=False, default="Beginner")
    duration: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("level IN ('Beginner', 'Intermediate', 'Advanced')", name="modules_level_check"),
        UniqueConstraint("college_id", "name", name="uq_modules_college_name"),
    )


class ModuleQuestion(Base):
    __tablename__ = "module_questions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    module_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    topic_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    topic: Mapped[str] = mapped_column(String(255), nullable=False, default="General")
    text: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False, default="MCQ")
    difficulty: Mapped[str] = mapped_column(String(10), nullable=False, default="Easy")

    # File import metadata
    imported_from_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    imported_from_storage_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    imported_from_mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(
            "type IN ('MCQ', 'Voice', 'Coding', 'Conceptual', 'Technical', 'Design', 'Behavioral')",
            name="module_questions_type_check"
        ),
        CheckConstraint(
            "difficulty IN ('Easy', 'Medium', 'Hard')",
            name="module_questions_difficulty_check"
        ),
    )