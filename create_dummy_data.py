#!/usr/bin/env python3
"""
Script to create dummy data for AI Meeting Manager
This script creates test accounts, meetings, and associated data
"""
import os
import sys
import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

# Set environment variables
os.environ.setdefault("DATABASE_URL", "sqlite:///./ai_meeting_manager.db")
os.environ.setdefault("JWT_SECRET", "your-super-secret-jwt-key-change-this-in-production")
os.environ.setdefault("FRONTEND_URL", "http://localhost:3000")
os.environ.setdefault("ENVIRONMENT", "development")

def create_dummy_data():
    """Create comprehensive dummy data for testing"""
    
    # Import after setting up environment
    from app.database.connection import get_db_context
    from app.models.user import User
    from app.models.client import Client
    from app.models.department import Department
    from app.models.meeting import Meeting
    from app.models.participant import Participant
    from app.models.transcript import Transcript
    from app.models.summary import Summary
    from app.models.tag import Tag
    from app.models.recording import Recording
    from app.models.notification import Notification
    from app.models.usage_tracking import UsageTracking
    from app.models.invoice import Invoice
    from app.models.audit_log import AuditLog
    import random
    import hashlib
    import secrets
    
    def simple_hash_password(password: str) -> str:
        """Simple password hashing using SHA256 with salt"""
        salt = secrets.token_hex(16)
        return f"{salt}:{hashlib.sha256((password + salt).encode()).hexdigest()}"
    
    dummy_data = {
        "accounts": [],
        "meetings": [],
        "files": [],
        "test_credentials": {}
    }
    
    with get_db_context() as db:
        print("Creating dummy data...")
        
        # Get existing clients or create new ones
        clients = db.query(Client).all()
        if not clients:
            for i in range(3):
                client = Client(
                    id=str(uuid.uuid4()),
                    name=f"Test Company {i+1}",
                    contact_email=f"contact{i+1}@testcompany{i+1}.com",
                    billing_info=f"Billing info for Test Company {i+1}",
                    created_at=datetime.now() - timedelta(days=30)
                )
                db.add(client)
                clients.append(client)
            
            db.commit()
            print(f"Created {len(clients)} clients")
        else:
            print(f"Found {len(clients)} existing clients")
        
        # Get existing departments or create new ones
        departments = db.query(Department).all()
        if not departments:
            for i in range(5):
                dept = Department(
                    id=str(uuid.uuid4()),
                    name=f"Department {i+1}",
                    description=f"Description for Department {i+1}",
                    created_at=datetime.now() - timedelta(days=25)
                )
                db.add(dept)
                departments.append(dept)
            
            db.commit()
            print(f"Created {len(departments)} departments")
        else:
            print(f"Found {len(departments)} existing departments")
        
        # Get existing users or create new ones
        users = db.query(User).all()
        if not users:
            roles = ["customer", "organizer", "admin"]
            
            for i in range(10):
                role = roles[i % len(roles)]
                user = User(
                    id=str(uuid.uuid4()),
                    name=f"Test User {i+1}",
                    email=f"user{i+1}@test.com",
                    password_hash=simple_hash_password("password123"),
                    role=role,
                    client_id=clients[i % len(clients)].id if role != "admin" else None,
                    department_id=departments[i % len(departments)].id if role != "admin" else None,
                    phone=f"+123456789{i:02d}",
                    is_active=True,
                    created_at=datetime.now() - timedelta(days=20)
                )
                db.add(user)
                users.append(user)
                
                # Store test credentials
                dummy_data["test_credentials"][f"user{i+1}"] = {
                    "email": f"user{i+1}@test.com",
                    "password": "password123",
                    "role": role,
                    "name": f"Test User {i+1}"
                }
            
            db.commit()
            print(f"Created {len(users)} users")
        else:
            print(f"Found {len(users)} existing users")
            # Add test credentials for existing users
            for i, user in enumerate(users[:10]):
                dummy_data["test_credentials"][f"user{i+1}"] = {
                    "email": user.email,
                    "password": "password123",  # This might not work for existing users
                    "role": user.role,
                    "name": user.name
                }
        
        # Create meetings
        meetings = []
        for i in range(15):
            start_time = datetime.now() + timedelta(days=random.randint(-10, 10), hours=random.randint(9, 17))
            end_time = start_time + timedelta(hours=random.randint(1, 3))
            
            meeting = Meeting(
                id=str(uuid.uuid4()),
                title=f"Meeting {i+1}: {random.choice(['Project Discussion', 'Team Standup', 'Client Review', 'Strategy Planning', 'Technical Review'])}",
                description=f"This is a test meeting description for meeting {i+1}. We will discuss various topics and make important decisions.",
                start_time=start_time,
                end_time=end_time,
                organizer_id=users[i % len(users)].id,
                client_id=clients[i % len(clients)].id,
                platform_link=f"https://zoom.us/j/{random.randint(100000000, 999999999)}",
                status=random.choice(["scheduled", "completed", "in_progress"]),
                created_at=datetime.now() - timedelta(days=random.randint(1, 15))
            )
            db.add(meeting)
            meetings.append(meeting)
            
            # Store meeting info
            dummy_data["meetings"].append({
                "id": meeting.id,
                "title": meeting.title,
                "start_time": meeting.start_time.isoformat(),
                "end_time": meeting.end_time.isoformat(),
                "organizer": users[i % len(users)].name,
                "client": clients[i % len(clients)].name
            })
        
        db.commit()
        print(f"Created {len(meetings)} meetings")
        
        # Create participants
        for meeting in meetings:
            num_participants = random.randint(2, 8)
            for j in range(num_participants):
                participant = Participant(
                    id=str(uuid.uuid4()),
                    meeting_id=meeting.id,
                    name=f"Participant {j+1}",
                    email=f"participant{j+1}@meeting{meeting.id[:8]}.com",
                    is_speaker=random.choice([True, False]),
                    duration_seconds=random.randint(300, 3600)
                )
                db.add(participant)
        
        db.commit()
        print("Created participants for all meetings")
        
        # Create transcripts for some meetings
        for i, meeting in enumerate(meetings[:8]):  # Only for first 8 meetings
            num_segments = random.randint(5, 15)
            for j in range(num_segments):
                transcript = Transcript(
                    id=str(uuid.uuid4()),
                    meeting_id=meeting.id,
                    speaker_label=f"Speaker_{j % 3 + 1}",
                    start_time=j * 30.0,
                    end_time=(j + 1) * 30.0,
                    text=f"This is transcript segment {j+1} for meeting {i+1}. We discussed important topics and made key decisions.",
                    confidence=random.uniform(0.7, 0.95),
                    chunk_index=j
                )
                db.add(transcript)
        
        db.commit()
        print("Created transcripts for meetings")
        
        # Create summaries
        for i, meeting in enumerate(meetings[:6]):  # Only for first 6 meetings
            summary = Summary(
                id=str(uuid.uuid4()),
                meeting_id=meeting.id,
                model_version="gpt-4",
                summary_short=f"Short summary for meeting {i+1}: Key decisions were made regarding project direction and next steps.",
                summary_long=f"Detailed summary for meeting {i+1}: This comprehensive meeting covered multiple important topics including project status updates, resource allocation, timeline adjustments, and strategic planning for upcoming quarters.",
                created_at=datetime.now() - timedelta(days=random.randint(1, 10))
            )
            db.add(summary)
        
        db.commit()
        print("Created summaries for meetings")
        
        # Create tags
        tag_names = ["project", "technology", "business", "strategy", "technical", "meeting", "discussion", "planning", "review", "decision"]
        for i, meeting in enumerate(meetings[:10]):  # Only for first 10 meetings
            num_tags = random.randint(2, 5)
            for j in range(num_tags):
                tag = Tag(
                    id=str(uuid.uuid4()),
                    meeting_id=meeting.id,
                    tag_name=random.choice(tag_names),
                    score=random.uniform(0.6, 0.95),
                    source=random.choice(["manual", "auto"]),
                    created_by=users[i % len(users)].id
                )
                db.add(tag)
        
        db.commit()
        print("Created tags for meetings")
        
        # Create recordings
        for i, meeting in enumerate(meetings[:5]):  # Only for first 5 meetings
            recording = Recording(
                id=str(uuid.uuid4()),
                meeting_id=meeting.id,
                local_path=f"uploads/video/meeting_{i+1}_recording.mp4",
                duration_seconds=random.randint(1800, 7200),  # 30 min to 2 hours
                file_size_bytes=random.randint(1000000, 50000000),  # 1MB to 50MB
                uploaded_at=datetime.now() - timedelta(days=random.randint(1, 8))
            )
            db.add(recording)
            
            # Store file info
            dummy_data["files"].append({
                "meeting_id": meeting.id,
                "file_path": recording.local_path,
                "file_type": "video",
                "size": recording.file_size_bytes
            })
        
        db.commit()
        print("Created recordings for meetings")
        
        # Create notifications
        for i in range(20):
            notification = Notification(
                id=str(uuid.uuid4()),
                recipient_id=users[i % len(users)].id,
                title=f"Notification {i+1}",
                message=f"This is notification {i+1} for testing purposes.",
                channels=json.dumps([random.choice(["email", "sms", "push"])]),
                priority=random.choice(["low", "medium", "high"]),
                status=random.choice(["pending", "sent", "delivered", "read"]),
                created_at=datetime.now() - timedelta(days=random.randint(1, 15))
            )
            db.add(notification)
        
        db.commit()
        print("Created notifications")
        
        # Create usage tracking
        for i in range(30):
            cost_per_unit = random.uniform(0.1, 1.0)
            quantity = random.randint(1, 10)
            usage = UsageTracking(
                id=str(uuid.uuid4()),
                user_id=users[i % len(users)].id,
                client_id=clients[i % len(clients)].id,
                usage_type=random.choice(["transcription", "summary", "report", "tag_generation"]),
                quantity=quantity,
                cost_per_unit=cost_per_unit,
                total_cost=cost_per_unit * quantity,
                created_at=datetime.now() - timedelta(days=random.randint(1, 20))
            )
            db.add(usage)
        
        db.commit()
        print("Created usage tracking records")
        
        # Create invoices
        for i, client in enumerate(clients):
            invoice = Invoice(
                id=str(uuid.uuid4()),
                client_id=client.id,
                amount=random.uniform(100.0, 1000.0),
                status=random.choice(["pending", "paid", "overdue"]),
                period_start=datetime.now() - timedelta(days=30),
                period_end=datetime.now(),
                created_at=datetime.now() - timedelta(days=random.randint(1, 10))
            )
            db.add(invoice)
        
        db.commit()
        print("Created invoices")
        
        # Create audit logs
        for i in range(50):
            audit = AuditLog(
                id=str(uuid.uuid4()),
                user_id=users[i % len(users)].id,
                action=random.choice(["login", "create_meeting", "update_meeting", "delete_meeting", "view_transcript"]),
                resource_type=random.choice(["meeting", "user", "transcript", "summary"]),
                resource_id=str(uuid.uuid4()),
                metadata_json=json.dumps({"test": True, "dummy_data": True}),
                timestamp=datetime.now() - timedelta(days=random.randint(1, 25))
            )
            db.add(audit)
        
        db.commit()
        print("Created audit logs")
        
        # Store account details
        for user in users:
            dummy_data["accounts"].append({
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "role": user.role,
                "client": clients[users.index(user) % len(clients)].name if user.client_id else None,
                "department": departments[users.index(user) % len(departments)].name if user.department_id else None
            })
    
    # Save dummy data to file
    with open("dummy_data.json", "w") as f:
        json.dump(dummy_data, f, indent=2, default=str)
    
    print(f"\n✅ Dummy data created successfully!")
    print(f"📊 Summary:")
    print(f"   - {len(dummy_data['accounts'])} accounts created")
    print(f"   - {len(dummy_data['meetings'])} meetings created")
    print(f"   - {len(dummy_data['files'])} files linked")
    print(f"   - Data saved to: dummy_data.json")
    print(f"\n🔑 Test Credentials:")
    for username, creds in dummy_data["test_credentials"].items():
        print(f"   {username}: {creds['email']} / {creds['password']} ({creds['role']})")
    
    return dummy_data

if __name__ == "__main__":
    create_dummy_data()
