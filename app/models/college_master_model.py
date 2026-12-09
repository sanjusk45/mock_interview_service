from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database.database import Base


class CollegeMaster(Base):
    __tablename__ = "college_master"

    id = Column(Integer, primary_key=True, index=True)
    college_name = Column(String(255), nullable=False, unique=True)
    college_code = Column(String(50), nullable=False, unique=True)
    university_id = Column(
        Integer,
        ForeignKey("universities.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    university = relationship("University", backref="colleges")