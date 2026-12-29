import sqlite3
import os
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager
from pathlib import Path

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ai_meeting_manager.db")

# Create engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create base class for models
Base = declarative_base()

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Context manager for database operations
@contextmanager
def get_db_context():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def init_db():
    """Initialize database tables"""
    # Import all models to ensure they are registered
    from ..models import (
        user,
        client,
        meeting,
        participant,
        recording,
        transcript,
        summary,
        tag,
        invoice,
        audit_log,
        notification,
        department,
        usage_tracking,
        job,
        zoom_token,
    )
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Insert default data
    await insert_default_data()

async def insert_default_data():
    """Insert default admin user and sample client"""
    with get_db_context() as db:
        # Check if admin user exists
        from ..models.user import User
        from ..models.client import Client
        from ..services.auth import AuthService
        
        admin_user = db.query(User).filter(User.email == "admin@example.com").first()
        if not admin_user:
            # Create admin user
            admin_user = User(
                name="Admin User",
                email="admin@example.com",
                password_hash=AuthService.hash_password("admin123"),
                role="admin"
            )
            db.add(admin_user)
            db.commit()
            db.refresh(admin_user)
        
        # Check if sample client exists
        sample_client = db.query(Client).filter(Client.contact_email == "client@example.com").first()
        if not sample_client:
            # Create sample client
            sample_client = Client(
                name="Sample Client",
                contact_email="client@example.com",
                billing_info='{"address": "123 Main St", "city": "New York", "state": "NY", "zip": "10001"}'
            )
            db.add(sample_client)
            db.commit()
            db.refresh(sample_client)
