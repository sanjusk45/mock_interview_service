# app/models/college_model.py
import uuid
from sqlalchemy import String, Integer, Text, DateTime, func, CheckConstraint, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.database import Base


class College(Base):
    __tablename__ = "colleges"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    college_master_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("college_master.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    university_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("universities.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    contact_number: Mapped[str] = mapped_column(String(20), nullable=False)

    address_line1: Mapped[str | None] = mapped_column(String(255), nullable=True)
    address_line2: Mapped[str | None] = mapped_column(String(255), nullable=True)

    country_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("countries.id", ondelete="SET NULL"), nullable=True, index=True
    )
    state_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("states.id", ondelete="SET NULL"), nullable=True, index=True
    )
    district_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    city_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("cities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    pin_code: Mapped[str | None] = mapped_column(String(20), nullable=True)

    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    fcm_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="COLLEGE_ADMIN")

    students_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    domains_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Pending")

    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("super_admin.id", ondelete="SET NULL"), nullable=True, index=True
    )
    modified_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("super_admin.id", ondelete="SET NULL"), nullable=True, index=True
    )

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    college_master = relationship("CollegeMaster", backref="college_accounts")
    university = relationship("University", backref="college_accounts")
    country = relationship("Country")
    state = relationship("State")
    district = relationship("District")
    city = relationship("City")

    __table_args__ = (
        CheckConstraint(
            "status IN ('Pending', 'Active', 'Suspended', 'Rejected')",
            name="colleges_status_check"
        ),
        CheckConstraint("students_count >= 0", name="colleges_students_count_check"),
        CheckConstraint("domains_count >= 0", name="colleges_domains_count_check"),
    )