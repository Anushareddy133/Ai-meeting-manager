#!/usr/bin/env python3
"""
Create dummy data via API calls to ensure consistent password hashing
"""
import requests
import json
import time
import random
from datetime import datetime, timedelta

# API base URL
BASE_URL = "http://localhost:8000"

def wait_for_api():
    """Wait for API to be ready"""
    print("⏳ Waiting for API to be ready...")
    max_retries = 30
    for i in range(max_retries):
        try:
            response = requests.get(f"{BASE_URL}/health", timeout=5)
            if response.status_code == 200:
                print("✅ API is ready!")
                return True
        except:
            pass
        time.sleep(1)
        print(f"   Attempt {i+1}/{max_retries}...")
    return False

def register_user(name, email, password, role, client_id=None):
    """Register a user via API"""
    try:
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "name": name,
            "email": email,
            "password": password,
            "role": role,
            "client_id": client_id
        })
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Failed to register {email}: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error registering {email}: {e}")
        return None

def login_user(email, password):
    """Login user via API"""
    try:
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": password
        })
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Failed to login {email}: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error logging in {email}: {e}")
        return None

def create_dummy_data_via_api():
    """Create dummy data using API calls"""
    print("🚀 Creating dummy data via API calls...")
    
    # Wait for API to be ready
    if not wait_for_api():
        print("❌ API is not ready. Please start the backend server.")
        return
    
    dummy_data = {
        "test_credentials": {},
        "accounts": [],
        "meetings": [],
        "files": []
    }
    
    # Test credentials
    test_users = [
        {"name": "Admin User", "email": "admin@example.com", "password": "admin123", "role": "admin"},
        {"name": "Test User 1", "email": "image.png", "password": "password123", "role": "customer"},
        {"name": "Test User 2", "email": "user2@test.com", "password": "password123", "role": "organizer"},
        {"name": "Test User 3", "email": "user3@test.com", "password": "password123", "role": "admin"},
        {"name": "Test User 4", "email": "user4@test.com", "password": "password123", "role": "customer"},
        {"name": "Test User 5", "email": "user5@test.com", "password": "password123", "role": "organizer"},
    ]
    
    print("👥 Creating test users...")
    created_users = []
    
    for i, user_data in enumerate(test_users):
        print(f"   Creating user {i+1}/{len(test_users)}: {user_data['email']}")
        result = register_user(
            name=user_data["name"],
            email=user_data["email"],
            password=user_data["password"],
            role=user_data["role"]
        )
        
        if result:
            created_users.append({
                "id": result["user"]["id"],
                "name": result["user"]["name"],
                "email": result["user"]["email"],
                "role": result["user"]["role"],
                "token": result["token"]
            })
            
            # Store test credentials
            dummy_data["test_credentials"][f"user{i+1}"] = {
                "email": user_data["email"],
                "password": user_data["password"],
                "role": user_data["role"],
                "name": user_data["name"]
            }
            
            dummy_data["accounts"].append({
                "id": result["user"]["id"],
                "name": result["user"]["name"],
                "email": result["user"]["email"],
                "role": result["user"]["role"]
            })
            print(f"   ✅ Created: {user_data['email']}")
        else:
            print(f"   ❌ Failed: {user_data['email']}")
    
    print(f"\n✅ Created {len(created_users)} users successfully!")
    
    # Test login for each user
    print("\n🔐 Testing login for all users...")
    for user_data in test_users:
        result = login_user(user_data["email"], user_data["password"])
        if result:
            print(f"   ✅ Login successful: {user_data['email']}")
        else:
            print(f"   ❌ Login failed: {user_data['email']}")
    
    # Save dummy data to file
    with open("dummy_data.json", "w") as f:
        json.dump(dummy_data, f, indent=2, default=str)
    
    print(f"\n🎉 Dummy data creation complete!")
    print(f"📊 Summary:")
    print(f"   - {len(created_users)} accounts created")
    print(f"   - Data saved to: dummy_data.json")
    print(f"\n🔑 Test Credentials:")
    for username, creds in dummy_data["test_credentials"].items():
        print(f"   {username}: {creds['email']} / {creds['password']} ({creds['role']})")
    
    return dummy_data

if __name__ == "__main__":
    create_dummy_data_via_api()
