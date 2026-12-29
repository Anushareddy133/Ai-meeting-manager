from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Integer
from sqlalchemy.dialects.sqlite import CHAR
from sqlalchemy.orm import relationship
from ..database.connection import Base
import uuid
from datetime import datetime

class Report(Base):
    __tablename__ = "reports"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(CHAR(36), ForeignKey("users.id"), nullable=False)
    client_id = Column(CHAR(36), ForeignKey("clients.id"), nullable=False)
    report_type = Column(String(100), nullable=False)  # meeting_summary, system_overview, etc.
    format = Column(String(20), nullable=False)  # json, csv, pdf
    title = Column(String(255), nullable=False)
    description = Column(Text)
    filters_json = Column(Text)  # JSON string of filters used
    file_path = Column(String(500))  # Path to stored file (if any)
    file_size_bytes = Column(Integer)
    status = Column(String(20), default="completed")  # completed, failed, processing
    generated_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)  # Optional expiration date
    
    # Relationships
    user = relationship("User")
    client = relationship("Client")
    
    def to_dict(self):
        return {
            "report_id": self.id,
            "title": self.title,
            "description": self.description,
            "report_type": self.report_type,
            "format": self.format,
            "status": self.status,
            "generated_at": self.generated_at.isoformat() if self.generated_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "file_size_bytes": self.file_size_bytes,
            "download_url": f"/api/reports/{self.id}/download" if self.file_path else None
        }
