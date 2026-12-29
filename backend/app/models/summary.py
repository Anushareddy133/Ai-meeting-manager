from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.dialects.sqlite import CHAR
from sqlalchemy.orm import relationship
from ..database.connection import Base
import uuid
from datetime import datetime

class Summary(Base):
    __tablename__ = "summaries"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    meeting_id = Column(CHAR(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    model_version = Column(String(50), nullable=False)
    summary_short = Column(Text)
    summary_long = Column(Text)
    action_items = Column(Text)  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    meeting = relationship("Meeting", back_populates="summaries")
