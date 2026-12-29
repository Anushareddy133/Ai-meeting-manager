from sqlalchemy import Column, String, DateTime, ForeignKey, Numeric
from sqlalchemy.dialects.sqlite import CHAR
from sqlalchemy.orm import relationship
from ..database.connection import Base
import uuid
from datetime import datetime

class Tag(Base):
    __tablename__ = "tags"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    meeting_id = Column(CHAR(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    tag_name = Column(String(100), nullable=False)
    score = Column(Numeric(3, 2), default=1.0)
    source = Column(String(20), nullable=False)  # manual, auto
    created_by = Column(CHAR(36), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    meeting = relationship("Meeting", back_populates="tags")
    created_by_user = relationship("User", back_populates="created_tags")
