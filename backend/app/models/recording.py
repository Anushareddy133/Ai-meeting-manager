from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, BigInteger
from sqlalchemy.dialects.sqlite import CHAR
from sqlalchemy.orm import relationship
from ..database.connection import Base
import uuid
from datetime import datetime

class Recording(Base):
    __tablename__ = "recordings"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    meeting_id = Column(CHAR(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    s3_url = Column(String(1000))
    local_path = Column(String(1000))
    duration_seconds = Column(Integer)
    file_size_bytes = Column(BigInteger)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)
    
    # Relationships
    meeting = relationship("Meeting", back_populates="recordings")
