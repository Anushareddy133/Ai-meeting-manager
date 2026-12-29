from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.dialects.sqlite import CHAR
from sqlalchemy.orm import relationship
from ..database.connection import Base
import uuid
from datetime import datetime

class User(Base):
    __tablename__ = "users"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)  # customer, organizer, admin
    client_id = Column(CHAR(36), ForeignKey("clients.id"), nullable=True)
    department_id = Column(CHAR(36), ForeignKey("departments.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    phone = Column(String(20))
    device_tokens = Column(Text)  # JSON array for push notifications
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    client = relationship("Client", back_populates="users")
    department = relationship("Department", back_populates="users")
    meetings = relationship("Meeting", back_populates="organizer")
    created_tags = relationship("Tag", back_populates="created_by_user")
    audit_logs = relationship("AuditLog", back_populates="user")
