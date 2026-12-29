#!/usr/bin/env python3
"""
Test script to verify the auth system works properly
"""
import sys
import os
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

from dotenv import load_dotenv
load_dotenv()

from app.database.connection import init_db, get_db_context
from app.models.user import User
from app.services.auth import AuthService

async def test_auth_system():
    print("🔧 Testing Auth System...")
    
    # Step 1: Initialize database
    print("1. Initializing database...")
    await init_db()
    print("✅ Database initialized")
    
    # Step 2: Test password hashing
    print("2. Testing password hashing...")
    test_password = "admin123"
    hashed = AuthService.hash_password(test_password)
    print(f"✅ Password hashed: {hashed[:20]}...")
    
    # Step 3: Test password verification
    print("3. Testing password verification...")
    is_valid = AuthService.verify_password(test_password, hashed)
    print(f"✅ Password verification: {is_valid}")
    
    # Step 4: Check if admin user exists
    print("4. Checking admin user...")
    with get_db_context() as db:
        admin_user = db.query(User).filter(User.email == "admin@example.com").first()
        if admin_user:
            print(f"✅ Admin user found: {admin_user.email}")
            print(f"   Role: {admin_user.role}")
            print(f"   Password hash: {admin_user.password_hash[:20]}...")
        else:
            print("❌ Admin user not found")
            return False
    
    # Step 5: Test login
    print("5. Testing login...")
    try:
        from app.types.schemas import LoginRequest
        login_request = LoginRequest(email="admin@example.com", password="admin123")
        result = await AuthService.login(login_request)
        print(f"✅ Login successful!")
        print(f"   Token: {result['token'][:20]}...")
        print(f"   User: {result['user'].email}")
        return True
    except Exception as e:
        print(f"❌ Login failed: {e}")
        return False

if __name__ == "__main__":
    import asyncio
    success = asyncio.run(test_auth_system())
    if success:
        print("\n🎉 Auth system is working correctly!")
    else:
        print("\n💥 Auth system has issues!")
