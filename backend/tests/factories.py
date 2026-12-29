"""
Test data factories for generating test data
"""

import uuid
import json
from datetime import datetime, timedelta
from faker import Faker
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.client import Client
from app.models.department import Department
from app.models.meeting import Meeting
from app.models.participant import Participant
from app.models.recording import Recording
from app.models.transcript import Transcript
from app.models.summary import Summary
from app.models.tag import Tag
from app.models.invoice import Invoice
from app.models.audit_log import AuditLog
from app.models.notification import Notification, NotificationChannel, NotificationStatus, NotificationPriority
from app.models.usage_tracking import UsageTracking, BillingRule, BillingPeriod
from app.services.auth import AuthService

fake = Faker()

class TestDataFactory:
    """Factory for creating test data"""
    
    @staticmethod
    def create_client(db: Session, **kwargs) -> Client:
        """Create a test client"""
        client_data = {
            "name": fake.company(),
            "contact_email": fake.email(),
            "billing_info": json.dumps({
                "billing_address": fake.address(),
                "tax_id": fake.random_number(digits=9),
                "payment_method": "credit_card"
            }),
            "created_at": datetime.utcnow()
        }
        client_data.update(kwargs)
        
        client = Client(**client_data)
        db.add(client)
        db.commit()
        db.refresh(client)
        return client
    
    @staticmethod
    def create_department(db: Session, **kwargs) -> Department:
        """Create a test department"""
        dept_data = {
            "name": fake.word().title() + " Department",
            "description": fake.sentence(),
            "created_at": datetime.utcnow()
        }
        dept_data.update(kwargs)
        
        department = Department(**dept_data)
        db.add(department)
        db.commit()
        db.refresh(department)
        return department
    
    @staticmethod
    def create_user(db: Session, client_id: str = None, department_id: str = None, **kwargs) -> User:
        """Create a test user"""
        if not client_id:
            client = TestDataFactory.create_client(db)
            client_id = client.id
        
        if not department_id:
            department = TestDataFactory.create_department(db)
            department_id = department.id
        
        password = kwargs.pop("password", "testpassword123")
        hashed_password = AuthService.hash_password(password)
        
        user_data = {
            "name": fake.name(),
            "email": fake.email(),
            "password_hash": hashed_password,
            "role": fake.random_element(elements=("customer", "organizer", "admin")),
            "client_id": client_id,
            "department_id": department_id,
            "is_active": True,
            "phone": fake.phone_number(),
            "created_at": datetime.utcnow()
        }
        user_data.update(kwargs)
        
        user = User(**user_data)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    
    @staticmethod
    def create_meeting(db: Session, organizer_id: str = None, client_id: str = None, department_id: str = None, **kwargs) -> Meeting:
        """Create a test meeting"""
        if not organizer_id:
            user = TestDataFactory.create_user(db, client_id=client_id, department_id=department_id)
            organizer_id = user.id
            client_id = user.client_id
            department_id = user.department_id
        
        start_time = fake.date_time_between(start_date='-30d', end_date='+30d')
        end_time = start_time + timedelta(hours=fake.random_int(min=1, max=4))
        
        meeting_data = {
            "title": fake.sentence(nb_words=6),
            "description": fake.text(max_nb_chars=500),
            "organizer_id": organizer_id,
            "client_id": client_id,
            "department_id": department_id,
            "start_time": start_time,
            "end_time": end_time,
            "platform_link": fake.url(),
            "status": fake.random_element(elements=("scheduled", "in_progress", "completed", "cancelled")),
            "created_at": datetime.utcnow()
        }
        meeting_data.update(kwargs)
        
        meeting = Meeting(**meeting_data)
        db.add(meeting)
        db.commit()
        db.refresh(meeting)
        return meeting
    
    @staticmethod
    def create_transcript(db: Session, **kwargs) -> Transcript:
        """Create a test transcript"""
        # Extract speaker from text if it contains speaker identification
        text = kwargs.get("text", "Hello, this is a test transcript")
        speaker_label = kwargs.get("speaker_label", "Speaker_1")
        
        # Try to extract speaker from text patterns
        if ":" in text:
            potential_speaker = text.split(":")[0].strip()
            if potential_speaker and len(potential_speaker) < 20:  # Reasonable speaker name length
                speaker_label = potential_speaker
        
        transcript_data = {
            "meeting_id": str(uuid.uuid4()),
            "speaker_label": speaker_label,
            "start_time": 0.0,
            "end_time": 10.0,
            "text": text,
            "confidence": 0.9,
            "chunk_index": 0,
            "created_at": datetime.utcnow()
        }
        transcript_data.update(kwargs)
        
        transcript = Transcript(**transcript_data)
        db.add(transcript)
        db.commit()
        db.refresh(transcript)
        return transcript