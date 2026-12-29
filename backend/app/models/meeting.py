from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Integer
from sqlalchemy.dialects.sqlite import CHAR
from sqlalchemy.orm import relationship
from ..database.connection import Base
import uuid
from datetime import datetime

class Meeting(Base):
    __tablename__ = "meetings"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(500), nullable=False)
    description = Column(Text)
    organizer_id = Column(CHAR(36), ForeignKey("users.id"), nullable=False)
    client_id = Column(CHAR(36), ForeignKey("clients.id"), nullable=False)
    department_id = Column(CHAR(36), ForeignKey("departments.id"), nullable=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    platform_link = Column(String(500))
    # Generic JSON metadata used by semantic search, pipeline status, etc.
    metadata_json = Column(Text, nullable=True)
    status = Column(String(20), nullable=False, default="scheduled")  # scheduled, in_progress, completed, cancelled
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organizer = relationship("User", back_populates="meetings")
    client = relationship("Client", back_populates="meetings")
    department = relationship("Department", back_populates="meetings")
    participants = relationship("Participant", back_populates="meeting", cascade="all, delete-orphan")
    recordings = relationship("Recording", back_populates="meeting", cascade="all, delete-orphan")
    transcripts = relationship("Transcript", back_populates="meeting", cascade="all, delete-orphan")
    summaries = relationship("Summary", back_populates="meeting", cascade="all, delete-orphan")
    tags = relationship("Tag", back_populates="meeting", cascade="all, delete-orphan")
