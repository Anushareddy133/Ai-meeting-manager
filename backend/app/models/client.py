from sqlalchemy import Column, String, DateTime, Text
from sqlalchemy.dialects.sqlite import CHAR
from sqlalchemy.orm import relationship
from ..database.connection import Base
import uuid
from datetime import datetime

class Client(Base):
    __tablename__ = "clients"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    contact_email = Column(String(255), nullable=False)
    billing_info = Column(Text)  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    users = relationship("User", back_populates="client")
    meetings = relationship("Meeting", back_populates="client")
    invoices = relationship("Invoice", back_populates="client")
