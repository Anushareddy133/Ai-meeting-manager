from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Numeric, Text
from sqlalchemy.dialects.sqlite import CHAR
from sqlalchemy.orm import relationship
from ..database.connection import Base
import uuid
from datetime import datetime

class Transcript(Base):
    __tablename__ = "transcripts"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    meeting_id = Column(CHAR(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    speaker_label = Column(String(100))
    start_time = Column(Numeric(10, 3), nullable=False)
    end_time = Column(Numeric(10, 3), nullable=False)
    text = Column(Text, nullable=False)
    confidence = Column(Numeric(3, 2))
    chunk_index = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    meeting = relationship("Meeting", back_populates="transcripts")
