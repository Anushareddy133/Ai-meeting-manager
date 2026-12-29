#!/usr/bin/env python3
"""
Simple startup script for the AI Meeting Manager backend
"""
import os
import sys
from pathlib import Path

# Add the app directory to Python path
app_dir = Path(__file__).parent / "app"
sys.path.insert(0, str(app_dir))

# Set default environment variables if not set
os.environ.setdefault("DATABASE_URL", "sqlite:///./ai_meeting_manager.db")
os.environ.setdefault("JWT_SECRET", "your-super-secret-jwt-key-change-this-in-production")
os.environ.setdefault("FRONTEND_URL", "http://localhost:3000")
os.environ.setdefault("ENVIRONMENT", "development")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
