from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Enum as SAEnum, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import enum


class InterviewStatus(str, enum.Enum):
    scheduled = "scheduled"
    confirmed = "confirmed"
    completed = "completed"
    cancelled = "cancelled"
    rescheduled = "rescheduled"
    no_show = "no_show"


class InterviewType(str, enum.Enum):
    phone_screen = "Phone Screen"
    technical = "Technical"
    system_design = "System Design"
    behavioral = "Behavioral"
    panel = "Panel"
    final = "Final Round"


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=True)
    interviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    interview_type = Column(SAEnum(InterviewType, native_enum=False), default=InterviewType.technical)
    status = Column(SAEnum(InterviewStatus, native_enum=False), default=InterviewStatus.scheduled)

    scheduled_at = Column(DateTime(timezone=True), nullable=False)
    duration_minutes = Column(Integer, default=60)
    location = Column(String, nullable=True)  # "Remote" or room name
    meeting_link = Column(String, nullable=True)
    google_calendar_event_id = Column(String, nullable=True)

    # Interview content
    preparation_brief = Column(Text, nullable=True)
    suggested_questions = Column(JSON, default=list)
    feedback = Column(Text, nullable=True)
    rating = Column(Integer, nullable=True)  # 1-5
    outcome = Column(String, nullable=True)  # pass, fail, hold

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    candidate = relationship("Candidate", back_populates="interviews")
    interviewer = relationship("User", foreign_keys=[interviewer_id])
    job = relationship("Job")

