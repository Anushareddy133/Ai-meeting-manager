#!/usr/bin/env python3
"""
Test API directly without going through HTTP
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

async def test_api_direct():
    print("🔍 Testing API logic directly...")
    
    # Simulate the exact same logic as the API
    credentials = LoginRequest(email="user1@test.com", password="password123")
    
    try:
        print(f"DEBUG: Login attempt for {credentials.email}")
        result = await AuthService.login(credentials)
        print(f"DEBUG: Login successful for {credentials.email}")
        print(f"Result: {result}")
        return result
    except ValueError as e:
        print(f"DEBUG: Login failed for {credentials.email}: {e}")
        return None
    except Exception as e:
        print(f"DEBUG: Login error for {credentials.email}: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    import asyncio
    result = asyncio.run(test_api_direct())
    if result:
        print("✅ API logic works correctly!")
    else:
        print("❌ API logic has issues!")
