from sqlalchemy import Column, String, DateTime, Text, Integer
from sqlalchemy.dialects.sqlite import CHAR
from sqlalchemy.orm import relationship
from ..database.connection import Base
import uuid
from datetime import datetime
from enum import Enum

class NotificationStatus(Enum):
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"

class NotificationPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class NotificationChannel(Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"
    WEBHOOK = "webhook"

class Notification(Base):
    __tablename__ = "notifications"
    
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    recipient_id = Column(CHAR(36), nullable=False)  # User ID
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    channels = Column(Text)  # JSON array of channels
    channel_statuses = Column(Text)  # JSON object with channel-specific statuses
    priority = Column(String(20), nullable=False, default="medium")
    status = Column(String(20), nullable=False, default="pending")
    metadata_json = Column(Text)  # JSON object with additional data
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    sent_at = Column(DateTime)
    read_at = Column(DateTime)
    
    # Indexes for better query performance
    __table_args__ = (
        # Add indexes
        # Index('idx_notifications_recipient', 'recipient_id'),
        # Index('idx_notifications_status', 'status'),
        # Index('idx_notifications_created_at', 'created_at'),
    )
