#!/usr/bin/env python3
"""
Debug login issue
"""
import sys
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

from dotenv import load_dotenv
load_dotenv()

from app.database.connection import get_db_context
from app.models.user import User
from app.services.auth import AuthService
from app.types.schemas import LoginRequest

async def debug_login():
    print("🔍 Debugging login issue...")
    
    # Test user lookup
    with get_db_context() as db:
        user = db.query(User).filter(User.email == "user1@test.com").first()
        if user:
            print(f"✅ User found: {user.email}")
            print(f"   Role: {user.role}")
            print(f"   Password hash: {user.password_hash[:50]}...")
            
            # Test password verification
            is_valid = AuthService.verify_password("password123", user.password_hash)
            print(f"   Password verification: {is_valid}")
        else:
            print("❌ User not found")
            return
    
    # Test login service
    try:
        login_request = LoginRequest(email="user1@test.com", password="password123")
        result = await AuthService.login(login_request)
        print(f"✅ Login successful: {result['user'].email}")
    except Exception as e:
        print(f"❌ Login failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import asyncio
    asyncio.run(debug_login())
