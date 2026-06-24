from sqlalchemy import (
    Column, Integer, String, Text, Float, DateTime, JSON,
    ForeignKey, Enum as SAEnum, Boolean
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import enum


class CandidateStatus(str, enum.Enum):
    applied = "applied"
    screening = "screening"
    shortlisted = "shortlisted"
    interview_scheduled = "interview_scheduled"
    interviewed = "interviewed"
    offer_sent = "offer_sent"
    hired = "hired"
    rejected = "rejected"
    withdrawn = "withdrawn"


class Department(str, enum.Enum):
    backend = "Backend Engineering"
    frontend = "Frontend Engineering"
    ai_ml = "AI/ML"
    data_science = "Data Science"
    devops = "DevOps"
    product = "Product"
    qa = "QA"
    unknown = "Unknown"


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, nullable=True)
    location = Column(String, nullable=True)
    linkedin_url = Column(String, nullable=True)
    github_url = Column(String, nullable=True)
    portfolio_url = Column(String, nullable=True)

    # Parsed resume data
    skills = Column(JSON, default=list)
    experience_years = Column(Float, default=0)
    education = Column(JSON, default=list)
    work_experience = Column(JSON, default=list)
    projects = Column(JSON, default=list)
    certifications = Column(JSON, default=list)
    languages = Column(JSON, default=list)

    # Origin / raw data
    source = Column(String, default="upload")          # upload | email | manual
    resume_text = Column(Text, nullable=True)          # raw extracted text
    cover_letter = Column(Text, nullable=True)
    current_company = Column(String, nullable=True)
    current_role = Column(String, nullable=True)
    summary = Column(Text, nullable=True)              # short human-readable summary

    # AI-generated fields
    department = Column(SAEnum(Department, native_enum=False), default=Department.unknown)
    ai_summary = Column(Text, nullable=True)
    match_score = Column(Float, nullable=True)
    strengths = Column(JSON, default=list)
    skill_gaps = Column(JSON, default=list)
    ai_recommendation = Column(Text, nullable=True)

    # Status
    status = Column(SAEnum(CandidateStatus, native_enum=False), default=CandidateStatus.applied)
    current_job_id = Column(Integer, ForeignKey("jobs.id"), nullable=True)

    # Scheduling preferences (candidate memory)
    scheduling_preferences = Column(JSON, default=dict)
    communication_history = Column(JSON, default=list)

    is_reapplicant = Column(Boolean, default=False)
    reapplication_count = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    resumes = relationship("Resume", back_populates="candidate", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="candidate", cascade="all, delete-orphan")
    interviews = relationship("Interview", back_populates="candidate")
    current_job = relationship("Job", foreign_keys=[current_job_id])
    application_history = relationship("ApplicationHistory", back_populates="candidate", cascade="all, delete-orphan")

