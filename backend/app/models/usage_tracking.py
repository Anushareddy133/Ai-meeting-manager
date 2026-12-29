from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Numeric, Text, Enum
from sqlalchemy.dialects.sqlite import CHAR
from sqlalchemy.orm import relationship
from ..database.connection import Base
import uuid
from datetime import datetime
import enum

class UsageType(str, enum.Enum):
    MEETING_ATTENDED = "meeting_attended"
    TRANSCRIPTION = "transcription"
    SUMMARY = "summary"
    REPORT = "report"
    TAG_GENERATION = "tag_generation"
    FILE_STORAGE = "file_storage"

class BillingStatus(str, enum.Enum):
    PENDING = "pending"
    GENERATED = "generated"
    SENT = "sent"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"

class UsageTracking(Base):
    __tablename__ = "usage_tracking"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(CHAR(36), ForeignKey("users.id"), nullable=False)
    client_id = Column(CHAR(36), ForeignKey("clients.id"), nullable=False)
    meeting_id = Column(CHAR(36), ForeignKey("meetings.id"), nullable=True)
    billing_period_id = Column(CHAR(36), ForeignKey("billing_periods.id"), nullable=True)
    usage_type = Column(Enum(UsageType), nullable=False)
    quantity = Column(Integer, default=1)
    cost_per_unit = Column(Numeric(10, 4), nullable=False)
    total_cost = Column(Numeric(10, 2), nullable=False)
    metadata_json = Column(Text)  # JSON with additional details
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User")
    client = relationship("Client")
    meeting = relationship("Meeting")

class BillingRule(Base):
    __tablename__ = "billing_rules"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    usage_type = Column(String(50), nullable=False, unique=True)
    cost_per_unit = Column(Numeric(10, 4), nullable=False)
    is_active = Column(String(10), default="true")
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class BillingPeriod(Base):
    __tablename__ = "billing_periods"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id = Column(CHAR(36), ForeignKey("clients.id"), nullable=False)
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)
    status = Column(Enum(BillingStatus), nullable=False, default=BillingStatus.PENDING)
    created_at = Column(DateTime, default=datetime.utcnow)
    paid_at = Column(DateTime)
    
    # Relationships
    client = relationship("Client")
    usage_records = relationship("UsageTracking", backref="billing_period")
