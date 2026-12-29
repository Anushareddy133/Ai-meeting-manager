#!/usr/bin/env python3
"""
Script to create test audit log events using the API
This script makes HTTP requests to create audit logs via the /api/security/audit endpoint
"""
import requests
import json
import random
from datetime import datetime, timedelta

# API Configuration
API_BASE_URL = "http://localhost:8000/api"
BACKEND_URL = "http://localhost:8000"

def login_user(email, password):
    """Login and get JWT token"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/auth/login",
            json={"email": email, "password": password},
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            return data.get("token")
        else:
            print(f"Login failed: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Error logging in: {str(e)}")
        return None

def create_audit_log(token, action, resource_type, resource_id=None, details=None):
    """Create an audit log via API"""
    try:
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        payload = {
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "details": details or {}
        }
        response = requests.post(
            f"{API_BASE_URL}/security/audit",
            json=payload,
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Failed to create audit log: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Error creating audit log: {str(e)}")
        return None

def register_user(name, email, password, role="admin"):
    """Register a user via API"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/auth/register",
            json={"name": name, "email": email, "password": password, "role": role},
            timeout=10
        )
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 400 and "already exists" in response.text:
            print(f"   User {email} already exists, will try to login...")
            return None
        else:
            return None
    except Exception as e:
        return None

def create_test_audit_logs():
    """Create test audit log events"""
    
    print("Creating test audit log events via API...")
    print(f"API URL: {API_BASE_URL}")
    print()
    
    # Try to register a test admin user first
    test_email = "testadmin@example.com"
    test_password = "test123"
    
    print(f"Attempting to register/use test admin: {test_email}...")
    register_result = register_user("Test Admin", test_email, test_password, "admin")
    
    # Try to login
    token = None
    print(f"Attempting to login as {test_email}...")
    token = login_user(test_email, test_password)
    
    if not token:
        # Try other common credentials from dummy_data.json if it exists
        try:
            import json
            with open("dummy_data.json", "r") as f:
                dummy_data = json.load(f)
                for creds in dummy_data.get("test_credentials", {}).values():
                    print(f"Trying {creds['email']}...")
                    token = login_user(creds["email"], creds.get("password", "password123"))
                    if token:
                        break
        except:
            pass
    
    if not token:
        print("❌ Could not login. Creating a test user...")
        # Try to create admin user
        register_result = register_user("Test Admin User", "admin@test.com", "admin123", "admin")
        if register_result:
            token = register_result.get("token")
        else:
            print("❌ Could not create or login with any user.")
            print("\nTo use this script:")
            print("1. Make sure the backend server is running (python backend/run.py)")
            print("2. Create a user manually via the frontend or API")
            print("3. Update the email/password in this script")
            return
    
    print(f"✅ Authenticated successfully!")
    print()
    
    # Sample actions to create
    actions = [
        # Authentication events
        {"action": "login", "resource_type": "auth", "details": {"email": "test@example.com", "success": True}},
        {"action": "login_failed", "resource_type": "auth", "details": {"email": "hacker@example.com", "error": "Invalid credentials", "success": False}},
        {"action": "register", "resource_type": "auth", "details": {"email": "newuser@example.com", "role": "customer", "success": True}},
        {"action": "update_profile", "resource_type": "user", "details": {"updated_fields": ["name", "phone"], "success": True}},
        
        # Meeting events
        {"action": "create_meeting", "resource_type": "meeting", "details": {"title": "Q4 Planning Meeting", "client_id": "test-client", "success": True}},
        {"action": "update_meeting", "resource_type": "meeting", "details": {"updated_fields": ["title", "description"], "success": True}},
        {"action": "delete_meeting", "resource_type": "meeting", "details": {"title": "Old Meeting", "success": True}},
        {"action": "view_transcript", "resource_type": "transcript", "details": {"meeting_id": "test-meeting-id", "success": True}},
        
        # File events
        {"action": "upload_file", "resource_type": "file", "details": {"file_type": "audio", "file_size": 5242880, "meeting_id": "test-meeting-id", "success": True}},
        {"action": "upload_file", "resource_type": "file", "details": {"file_type": "video", "file_size": 104857600, "meeting_id": "test-meeting-id", "success": True}},
        {"action": "delete_file", "resource_type": "file", "details": {"meeting_id": "test-meeting-id", "success": True}},
        {"action": "upload_file_error", "resource_type": "file", "details": {"file_type": "document", "error": "File too large", "success": False}},
        
        # Admin events
        {"action": "create_user", "resource_type": "user", "details": {"email": "newuser@example.com", "role": "organizer", "success": True}},
        {"action": "activate_user", "resource_type": "user", "details": {"email": "user@example.com", "success": True}},
        {"action": "deactivate_user", "resource_type": "user", "details": {"email": "inactive@example.com", "success": True}},
        
        # Security events
        {"action": "api_request", "resource_type": "endpoint", "details": {"method": "GET", "url": "/api/meetings", "success": True}},
        {"action": "suspicious_activity", "resource_type": "security", "details": {"alerts": ["Rapid request pattern detected", "Unusual access hours"], "success": False}},
        {"action": "api_request", "resource_type": "endpoint", "details": {"method": "POST", "url": "/api/files/upload", "success": True}},
    ]
    
    # Create multiple audit logs
    created_count = 0
    failed_count = 0
    
    print(f"\nCreating {len(actions)} audit log events...")
    print("-" * 50)
    
    for i, action_data in enumerate(actions, 1):
        result = create_audit_log(
            token=token,
            action=action_data["action"],
            resource_type=action_data["resource_type"],
            resource_id=action_data.get("resource_id"),
            details=action_data.get("details", {})
        )
        
        if result:
            created_count += 1
            print(f"✅ [{i}/{len(actions)}] Created: {action_data['action']} ({action_data['resource_type']})")
        else:
            failed_count += 1
            print(f"❌ [{i}/{len(actions)}] Failed: {action_data['action']} ({action_data['resource_type']})")
    
    print("-" * 50)
    print(f"\n✅ Successfully created {created_count} audit log events")
    if failed_count > 0:
        print(f"❌ Failed to create {failed_count} audit log events")
    
    print("\n💡 Refresh the admin panel to see the audit logs!")
    print(f"   Admin URL: http://localhost:3000/admin")

if __name__ == "__main__":
    try:
        # Check if backend is running
        try:
            response = requests.get(f"{BACKEND_URL}/health", timeout=5)
            if response.status_code == 200:
                print("✅ Backend server is running")
            else:
                print("⚠️  Backend server responded but may have issues")
        except requests.exceptions.ConnectionError:
            print("❌ Backend server is not running!")
            print("   Please start it with: python backend/run.py")
            print("   Or: cd backend && python run.py")
            exit(1)
        
        print()
        create_test_audit_logs()
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        exit(1)
