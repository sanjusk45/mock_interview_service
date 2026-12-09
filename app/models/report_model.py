# app/models/report_model.py
import uuid
from sqlalchemy import String, Integer, Text, DateTime, func, CheckConstraint, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database.database import Base


class PlatformReport(Base):
    __tablename__ = "platform_reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)          # Usage | Summary | Billing | Analytics
    format: Mapped[str] = mapped_column(String(10), nullable=False, default="csv")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Ready")  # Ready | Generating | Failed
    storage_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    params: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    generated_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("super_admin.id", ondelete="SET NULL"), nullable=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("type IN ('Usage','Summary','Billing','Analytics')", name="platform_reports_type_check"),
        CheckConstraint("status IN ('Ready','Generating','Failed')", name="platform_reports_status_check"),
    )