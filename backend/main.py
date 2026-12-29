#!/usr/bin/env python3
"""
Main entry point for the AI Meeting Manager backend
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add the current directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set default environment variables if not set
os.environ.setdefault("DATABASE_URL", "sqlite:///./ai_meeting_manager.db")
os.environ.setdefault("JWT_SECRET", "your-super-secret-jwt-key-change-this-in-production")
os.environ.setdefault("FRONTEND_URL", "http://localhost:3000")
os.environ.setdefault("ENVIRONMENT", "development")

# Import the FastAPI app from the app module
from app.main import app

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
