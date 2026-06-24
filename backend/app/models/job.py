from sqlalchemy import Column, Integer, String, Text, JSON, DateTime, Boolean, Enum as SAEnum, ForeignKey, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import enum


class JobStatus(str, enum.Enum):
    open = "open"
    paused = "paused"
    closed = "closed"
    filled = "filled"


class ExperienceLevel(str, enum.Enum):
    intern = "Intern"
    junior = "Junior"
    mid = "Mid-Level"
    senior = "Senior"
    lead = "Lead"
    principal = "Principal"


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    department = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    requirements = Column(Text, nullable=False)
    required_skills = Column(JSON, default=list)
    nice_to_have_skills = Column(JSON, default=list)
    experience_level = Column(SAEnum(ExperienceLevel, native_enum=False), default=ExperienceLevel.mid)
    min_experience_years = Column(Float, default=0)
    location = Column(String, nullable=True)
    remote_allowed = Column(Boolean, default=False)
    salary_min = Column(Integer, nullable=True)
    salary_max = Column(Integer, nullable=True)
    status = Column(SAEnum(JobStatus, native_enum=False), default=JobStatus.open)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    applications = relationship("Application", back_populates="job", cascade="all, delete-orphan")
    created_by = relationship("User", foreign_keys=[created_by_id])

