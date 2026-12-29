"""
Job model for background task processing
"""

from sqlalchemy import Column, String, DateTime, Text, Integer, Boolean, Enum
from sqlalchemy.dialects.sqlite import CHAR
from ..database.connection import Base
import uuid
from datetime import datetime
import enum

class JobType(str, enum.Enum):
    TRANSCRIPTION = "transcription"
    SUMMARIZATION = "summarization"
    TAG_GENERATION = "tag_generation"
    REPORT_GENERATION = "report_generation"
    EMAIL_NOTIFICATION = "email_notification"
    SMS_NOTIFICATION = "sms_notification"
    PUSH_NOTIFICATION = "push_notification"

class JobStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class Job(Base):
    __tablename__ = "jobs"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_type = Column(Enum(JobType), nullable=False)
    payload = Column(Text)  # JSON string with job data
    priority = Column(Integer, default=1)  # Higher number = higher priority
    status = Column(Enum(JobStatus), nullable=False, default=JobStatus.PENDING)
    progress = Column(Integer, default=0)  # 0-100
    result = Column(Text)  # JSON string with job result
    error = Column(Text)  # Error message if failed
    scheduled_for = Column(DateTime, nullable=False, default=datetime.utcnow)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
