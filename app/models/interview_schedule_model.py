# app/models/interview_schedule_model.py
import uuid
from sqlalchemy import String, Date, Time, DateTime, func, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.database.database import Base

class InterviewSchedule(Base):
    __tablename__ = "interview_schedules"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    college_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    department_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    domain_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False, default="Technical")
    difficulty: Mapped[str] = mapped_column(String(10), nullable=False, default="Medium")
    scheduled_date: Mapped[Date] = mapped_column(Date, nullable=False)
    scheduled_time: Mapped[Time] = mapped_column(Time, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Scheduled")
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(
            "type IN ('MCQ', 'Voice', 'Coding', 'Technical', 'Conceptual')",
            name="schedules_type_check"
        ),
        CheckConstraint(
            "difficulty IN ('Easy', 'Medium', 'Hard')",
            name="schedules_difficulty_check"
        ),
        CheckConstraint(
            "status IN ('Scheduled', 'Ongoing', 'Completed', 'Cancelled')",
            name="schedules_status_check"
        ),
    )


class InterviewScheduleStudent(Base):
    __tablename__ = "interview_schedule_students"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    schedule_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Pending")
    notified_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(
            "status IN ('Pending', 'Completed', 'Absent', 'Cancelled')",
            name="schedule_students_status_check"
        ),
    )