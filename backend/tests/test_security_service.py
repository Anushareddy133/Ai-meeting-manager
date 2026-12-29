"""
Unit tests for security service
"""

import pytest
from unittest.mock import patch, Mock, AsyncMock
from app.services.security import SecurityService
from tests.factories import TestDataFactory

class TestSecurityService:
    """Test security service functionality"""
    
    @pytest.fixture
    def security_service(self):
        """Create security service instance"""
        return SecurityService()
    
    @pytest.mark.asyncio
    async def test_validate_file_upload(self, security_service):
        """Test file upload validation"""
        # Test valid file
        valid_file_data = b"Valid file content"
        valid_filename = "test_document.pdf"
        valid_content_type = "application/pdf"
        
        result = await security_service.validate_file_upload(
            valid_file_data,
            valid_filename,
            valid_content_type
        )
        
        assert result["success"] == True
        assert "file_type" in result
        assert "file_size" in result
        assert "is_safe" in result
        assert result["is_safe"] == True
    
    @pytest.mark.asyncio
    async def test_validate_file_upload_invalid_type(self, security_service):
        """Test file upload validation with invalid file type"""
        # Test invalid file type
        invalid_file_data = b"Invalid file content"
        invalid_filename = "malicious.exe"
        invalid_content_type = "application/x-executable"
        
        result = await security_service.validate_file_upload(
            invalid_file_data,
            invalid_filename,
            invalid_content_type
        )
        
        assert result["success"] == False
        assert "error" in result
        assert "Invalid file type" in result["error"]
    
    @pytest.mark.asyncio
    async def test_validate_input_data(self, security_service):
        """Test input data validation"""
        # Test valid input
        valid_data = {
            "name": "John Doe",
            "email": "john@example.com",
            "age": 30
        }
        
        result = await security_service.validate_input_data(valid_data)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert "sanitized_data" in result
        assert result["is_valid"] == True
    
    @pytest.mark.asyncio
    async def test_validate_input_data_sql_injection(self, security_service):
        """Test input data validation with SQL injection"""
        # Test SQL injection
        malicious_data = {
            "name": "John'; DROP TABLE users; --",
            "email": "john@example.com",
            "age": 30
        }
        
        result = await security_service.validate_input_data(malicious_data)
        
        assert result["success"] == False
        assert "error" in result
        assert "SQL injection detected" in result["error"]
    
    @pytest.mark.asyncio
    async def test_sanitize_input(self, security_service):
        """Test input sanitization"""
        # Test sanitization
        dirty_input = "Hello <script>alert('xss')</script> World"
        
        result = await security_service.sanitize_input(dirty_input)
        
        assert result["success"] == True
        assert "sanitized_input" in result
        assert "<script>" not in result["sanitized_input"]
        assert "alert" not in result["sanitized_input"]
        assert "Hello" in result["sanitized_input"]
        assert "World" in result["sanitized_input"]
    
    @pytest.mark.asyncio
    async def test_encrypt_sensitive_data(self, security_service):
        """Test sensitive data encryption"""
        # Test encryption
        sensitive_data = "This is sensitive information"
        
        result = await security_service.encrypt_sensitive_data(sensitive_data)
        
        assert result["success"] == True
        assert "encrypted_data" in result
        assert "encryption_key" in result
        assert result["encrypted_data"] != sensitive_data
        assert len(result["encrypted_data"]) > 0
        assert len(result["encryption_key"]) > 0
    
    @pytest.mark.asyncio
    async def test_decrypt_sensitive_data(self, security_service):
        """Test sensitive data decryption"""
        # Test encryption and decryption
        original_data = "This is sensitive information"
        
        # Encrypt
        encrypt_result = await security_service.encrypt_sensitive_data(original_data)
        assert encrypt_result["success"] == True
        
        # Decrypt
        decrypt_result = await security_service.decrypt_sensitive_data(
            encrypt_result["encrypted_data"],
            encrypt_result["encryption_key"]
        )
        
        assert decrypt_result["success"] == True
        assert "decrypted_data" in result
        assert decrypt_result["decrypted_data"] == original_data
    
    @pytest.mark.asyncio
    async def test_generate_secure_token(self, security_service):
        """Test secure token generation"""
        # Test token generation
        result = await security_service.generate_secure_token()
        
        assert result["success"] == True
        assert "token" in result
        assert "expires_at" in result
        assert len(result["token"]) > 0
        assert result["expires_at"] is not None
    
    @pytest.mark.asyncio
    async def test_validate_secure_token(self, security_service):
        """Test secure token validation"""
        # Test token generation and validation
        generate_result = await security_service.generate_secure_token()
        assert generate_result["success"] == True
        
        token = generate_result["token"]
        
        # Validate token
        validate_result = await security_service.validate_secure_token(token)
        
        assert validate_result["success"] == True
        assert "is_valid" in result
        assert "expires_at" in result
        assert validate_result["is_valid"] == True
    
    @pytest.mark.asyncio
    async def test_audit_security_event(self, security_service, db_session):
        """Test security event auditing"""
        # Create test user
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        # Test security event
        event_data = {
            "event_type": "file_upload",
            "user_id": test_user.id,
            "details": "User uploaded a file",
            "severity": "medium"
        }
        
        result = await security_service.audit_security_event(event_data)
        
        assert result["success"] == True
        assert "event_id" in result
        assert "timestamp" in result
        assert result["event_id"] is not None
    
    @pytest.mark.asyncio
    async def test_get_security_events(self, security_service, db_session):
        """Test getting security events"""
        # Create test user
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        # Create some security events
        event1_data = {
            "event_type": "file_upload",
            "user_id": test_user.id,
            "details": "User uploaded a file",
            "severity": "medium"
        }
        event2_data = {
            "event_type": "login",
            "user_id": test_user.id,
            "details": "User logged in",
            "severity": "low"
        }
        
        await security_service.audit_security_event(event1_data)
        await security_service.audit_security_event(event2_data)
        
        # Get security events
        result = await security_service.get_security_events(
            user_id=test_user.id,
            limit=10
        )
        
        assert result["success"] == True
        assert "events" in result
        assert "total" in result
        assert len(result["events"]) >= 2