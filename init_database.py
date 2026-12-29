#!/usr/bin/env python3
"""
Script to initialize the database
"""
import os
import sys
import asyncio
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

# Set environment variables
os.environ.setdefault("DATABASE_URL", "sqlite:///./ai_meeting_manager.db")
os.environ.setdefault("JWT_SECRET", "your-super-secret-jwt-key-change-this-in-production")
os.environ.setdefault("FRONTEND_URL", "http://localhost:3000")
os.environ.setdefault("ENVIRONMENT", "development")

async def init_database():
    """Initialize the database"""
    from app.database.connection import init_db
    
    print("Initializing database...")
    await init_db()
    print("✅ Database initialized successfully!")

if __name__ == "__main__":
    asyncio.run(init_database())
