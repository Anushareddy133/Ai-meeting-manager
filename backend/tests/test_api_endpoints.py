"""
Integration tests for API endpoints
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
import json

from app.main import app
from tests.factories import TestDataFactory

client = TestClient(app)

class TestAuthEndpoints:
    """Test authentication endpoints"""
    
    def test_register_user_success(self, db_session):
        """Test successful user registration"""
        user_data = {
            "name": "Test User",
            "email": "test@example.com",
            "password": "testpassword123",
            "role": "customer"
        }
        
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None  # User doesn't exist
            
            response = client.post("/api/auth/register", json=user_data)
            
            assert response.status_code == 201
            data = response.json()
            assert data["success"] == True
            assert data["user"]["email"] == user_data["email"]
            assert data["user"]["role"] == user_data["role"]
    
    def test_register_user_existing_email(self, db_session):
        """Test registration with existing email"""
        # Create existing user
        existing_user = TestDataFactory.create_user(db_session, email="existing@example.com")
        
        user_data = {
            "name": "Another User",
            "email": "existing@example.com",
            "password": "testpassword123",
            "role": "customer"
        }
        
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = existing_user
            
            response = client.post("/api/auth/register", json=user_data)
            
            assert response.status_code == 400
            data = response.json()
            assert data["detail"] == "Email already registered"
    
    def test_login_success(self, db_session):
        """Test successful user login"""
        # Create user
        test_user = TestDataFactory.create_user(
            db_session, 
            email="login@example.com",
            password="testpassword123"
        )
        
        login_data = {
            "email": "login@example.com",
            "password": "testpassword123"
        }
        
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = test_user
            
            response = client.post("/api/auth/login", json=login_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] == True
            assert "access_token" in data
            assert data["token_type"] == "bearer"
    
    def test_login_invalid_credentials(self, db_session):
        """Test login with invalid credentials"""
        login_data = {
            "email": "nonexistent@example.com",
            "password": "wrongpassword"
        }
        
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            
            response = client.post("/api/auth/login", json=login_data)
            
            assert response.status_code == 401
            data = response.json()
            assert data["detail"] == "Invalid credentials"

class TestMeetingEndpoints:
    """Test meeting endpoints"""
    
    def test_create_meeting_success(self, db_session):
        """Test successful meeting creation"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_department = TestDataFactory.create_department(db_session)
        test_organizer = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            department_id=test_department.id,
            role="organizer"
        )
        
        # Create auth token
        from app.services.auth import AuthService
        token = AuthService.create_access_token({
            "user_id": test_organizer.id,
            "email": test_organizer.email,
            "role": test_organizer.role,
            "client_id": test_organizer.client_id
        })
        
        meeting_data = {
            "title": "Test Meeting",
            "description": "A test meeting",
            "organizer_id": test_organizer.id,
            "client_id": test_client.id,
            "department_id": test_department.id,
            "start_time": "2024-01-01T10:00:00Z",
            "end_time": "2024-01-01T11:00:00Z",
            "platform_link": "https://meet.example.com/test"
        }
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.post("/api/meetings/", json=meeting_data, headers=headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["success"] == True
        assert data["meeting"]["title"] == meeting_data["title"]
        assert data["meeting"]["organizer_id"] == test_organizer.id
    
    def test_get_meetings(self, db_session):
        """Test getting meetings"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_organizer = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        # Create meetings
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_organizer.id,
            client_id=test_client.id
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_organizer.id,
            client_id=test_client.id
        )
        
        # Create auth token
        from app.services.auth import AuthService
        token = AuthService.create_access_token({
            "user_id": test_organizer.id,
            "email": test_organizer.email,
            "role": test_organizer.role,
            "client_id": test_organizer.client_id
        })
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/meetings/", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert len(data["meetings"]) >= 2
    
    def test_get_meeting_by_id(self, db_session):
        """Test getting a specific meeting"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_organizer = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        test_meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_organizer.id,
            client_id=test_client.id
        )
        
        # Create auth token
        from app.services.auth import AuthService
        token = AuthService.create_access_token({
            "user_id": test_organizer.id,
            "email": test_organizer.email,
            "role": test_organizer.role,
            "client_id": test_organizer.client_id
        })
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get(f"/api/meetings/{test_meeting.id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert data["meeting"]["id"] == test_meeting.id
        assert data["meeting"]["title"] == test_meeting.title

class TestAIEndpoints:
    """Test AI service endpoints"""
    
    def test_transcribe_meeting(self, db_session):
        """Test meeting transcription"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_organizer = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        test_meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_organizer.id,
            client_id=test_client.id
        )
        test_recording = TestDataFactory.create_recording(
            db_session,
            meeting_id=test_meeting.id
        )
        
        # Create auth token
        from app.services.auth import AuthService
        token = AuthService.create_access_token({
            "user_id": test_organizer.id,
            "email": test_organizer.email,
            "role": test_organizer.role,
            "client_id": test_organizer.client_id
        })
        
        headers = {"Authorization": f"Bearer {token}"}
        
        with patch('app.services.ai_services.ai_services.transcribe_audio') as mock_transcribe:
            mock_transcribe.return_value = {
                "success": True,
                "meeting_id": test_meeting.id,
                "total_segments": 10
            }
            
            response = client.post(f"/api/ai/transcribe/{test_meeting.id}", headers=headers)
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] == True
            assert data["meeting_id"] == test_meeting.id
    
    def test_summarize_meeting(self, db_session):
        """Test meeting summarization"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_organizer = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        test_meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_organizer.id,
            client_id=test_client.id
        )
        
        # Create auth token
        from app.services.auth import AuthService
        token = AuthService.create_access_token({
            "user_id": test_organizer.id,
            "email": test_organizer.email,
            "role": test_organizer.role,
            "client_id": test_organizer.client_id
        })
        
        headers = {"Authorization": f"Bearer {token}"}
        
        with patch('app.services.ai_services.ai_services.generate_summary') as mock_summarize:
            mock_summarize.return_value = {
                "success": True,
                "summary": "This is a test summary of the meeting."
            }
            
            response = client.post(f"/api/ai/summarize/{test_meeting.id}?style=short", headers=headers)
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] == True
            assert "summary" in data

class TestTagEndpoints:
    """Test tag management endpoints"""
    
    def test_get_tags(self, db_session):
        """Test getting tags"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_organizer = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        test_meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_organizer.id,
            client_id=test_client.id
        )
        
        # Create tags
        tag1 = TestDataFactory.create_tag(db_session, meeting_id=test_meeting.id)
        tag2 = TestDataFactory.create_tag(db_session, meeting_id=test_meeting.id)
        
        # Create auth token
        from app.services.auth import AuthService
        token = AuthService.create_access_token({
            "user_id": test_organizer.id,
            "email": test_organizer.email,
            "role": test_organizer.role,
            "client_id": test_organizer.client_id
        })
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/tags", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "tags" in data
        assert len(data["tags"]) >= 2
    
    def test_create_tag(self, db_session):
        """Test creating a tag"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_organizer = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        test_meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_organizer.id,
            client_id=test_client.id
        )
        
        # Create auth token
        from app.services.auth import AuthService
        token = AuthService.create_access_token({
            "user_id": test_organizer.id,
            "email": test_organizer.email,
            "role": test_organizer.role,
            "client_id": test_organizer.client_id
        })
        
        tag_data = {
            "name": "Test Tag",
            "category": "general",
            "meeting_id": test_meeting.id,
            "is_ai_generated": False
        }
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.post("/api/tags", json=tag_data, headers=headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["success"] == True
        assert data["tag"]["name"] == tag_data["name"]

class TestBillingEndpoints:
    """Test billing endpoints"""
    
    def test_get_usage_stats(self, db_session):
        """Test getting usage statistics"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="customer"
        )
        
        # Create auth token
        from app.services.auth import AuthService
        token = AuthService.create_access_token({
            "user_id": test_user.id,
            "email": test_user.email,
            "role": test_user.role,
            "client_id": test_user.client_id
        })
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/billing/usage", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "total_cost" in data
        assert "usage_by_type" in data
    
    def test_get_invoices(self, db_session):
        """Test getting invoices"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="customer"
        )
        
        # Create auth token
        from app.services.auth import AuthService
        token = AuthService.create_access_token({
            "user_id": test_user.id,
            "email": test_user.email,
            "role": test_user.role,
            "client_id": test_user.client_id
        })
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/billing/invoices", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "invoices" in data
        assert "total" in data

class TestSecurityEndpoints:
    """Test security endpoints"""
    
    def test_rate_limiting(self, db_session):
        """Test rate limiting functionality"""
        # Make multiple requests quickly to test rate limiting
        responses = []
        for i in range(105):  # More than the 100 requests per minute limit
            response = client.get("/api/meetings/")
            responses.append(response.status_code)
        
        # Check if rate limiting kicked in
        assert 429 in responses  # Rate limit exceeded status code
    
    def test_security_headers(self, db_session):
        """Test security headers are present"""
        response = client.get("/api/meetings/")
        
        # Check for security headers
        assert "X-Content-Type-Options" in response.headers
        assert "X-Frame-Options" in response.headers
        assert "Strict-Transport-Security" in response.headers
        assert "Content-Security-Policy" in response.headers