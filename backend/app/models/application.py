from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, JSON, Boolean, Enum as SAEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import enum


class ApplicationStatus(str, enum.Enum):
    submitted = "submitted"
    under_review = "under_review"
    shortlisted = "shortlisted"
    forwarded_to_recruiter = "forwarded_to_recruiter"
    recruiter_review = "recruiter_review"
    interview_scheduled = "interview_scheduled"
    interview_completed = "interview_completed"
    interviewed = "interviewed"
    recommended = "recommended"
    offer_extended = "offer_extended"
    offer_sent = "offer_sent"
    rejected = "rejected"
    withdrawn = "withdrawn"
    hired = "hired"


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=True)   # nullable for email applicants
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=True)
    status = Column(SAEnum(ApplicationStatus, native_enum=False), default=ApplicationStatus.submitted)
    cover_letter = Column(Text, nullable=True)
    match_score = Column(Float, nullable=True)
    strengths = Column(JSON, default=list)
    skill_gaps = Column(JSON, default=list)
    ai_recommendation = Column(Text, nullable=True)
    recruiter_notes = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    applied_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # ── Recruiter workflow ───────────────────────────────────────────────────
    assigned_recruiter_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    forwarded_at = Column(DateTime(timezone=True), nullable=True)

    # Interview scheduling
    interview_date = Column(String, nullable=True)   # "2024-07-20"
    interview_time = Column(String, nullable=True)   # "10:00 AM"
    interview_mode = Column(String, nullable=True)   # online | offline
    interview_link = Column(String, nullable=True)

    # Recruiter feedback
    technical_rating = Column(Integer, nullable=True)        # 1–10
    communication_rating = Column(Integer, nullable=True)    # 1–10
    problem_solving_rating = Column(Integer, nullable=True)  # 1–10
    overall_recommendation = Column(String, nullable=True)   # strongly_recommend | recommend | neutral | reject
    interview_notes = Column(Text, nullable=True)
    recruiter_decision = Column(String, nullable=True)       # proceed | reject

    # HR final stage
    returned_to_hr = Column(Boolean, default=False)
    final_hr_decision = Column(String, nullable=True)        # offer | reject

    # Round tracking & archiving
    current_round = Column(Integer, default=1)               # 1=Round1, 2=Round2, 3=HR Round
    archived = Column(Boolean, default=False)                # True once final decision is made → moved to admin

    # Day-of-interview email tracking
    meeting_link_sent = Column(Boolean, default=False)

    # Relationships
    candidate = relationship("Candidate", back_populates="applications")
    job = relationship("Job", back_populates="applications")
    resume = relationship("Resume")
    assigned_recruiter = relationship("User", foreign_keys=[assigned_recruiter_id])


class ApplicationHistory(Base):
    __tablename__ = "application_history"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=True)
    job_title = Column(String, nullable=True)
    application_date = Column(DateTime(timezone=True), nullable=False)
    outcome = Column(String, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    interview_feedback = Column(JSON, default=list)
    skills_at_time = Column(JSON, default=list)
    certifications_at_time = Column(JSON, default=list)
    match_score_at_time = Column(Float, nullable=True)
    ai_growth_analysis = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    candidate = relationship("Candidate", back_populates="application_history")
    job = relationship("Job")
