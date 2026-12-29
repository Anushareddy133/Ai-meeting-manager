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
    async def test_encrypt_sensitive_data(self, security_service):
        """Test encrypting sensitive data"""
        # Test data
        sensitive_data = "This is sensitive information"
        
        # Test encryption
        result = await security_service.encrypt_sensitive_data(sensitive_data, "test-user-id")
        
        assert result["success"] == True
        assert "encrypted_data" in result
        assert result["encrypted_data"] != sensitive_data
        assert len(result["encrypted_data"]) > 0
    
    @pytest.mark.asyncio
    async def test_decrypt_sensitive_data(self, security_service):
        """Test decrypting sensitive data"""
        # Test data
        original_data = "This is sensitive information"
        
        # Encrypt first
        encrypt_result = await security_service.encrypt_sensitive_data(original_data, "test-user-id")
        encrypted_data = encrypt_result["encrypted_data"]
        
        # Test decryption
        result = await security_service.decrypt_sensitive_data(encrypted_data)
        
        assert result["success"] == True
        assert "decrypted_data" in result
        assert result["decrypted_data"] == original_data
    
    @pytest.mark.asyncio
    async def test_validate_file_upload(self, security_service):
        """Test validating file upload"""
        # Test valid file
        valid_file_data = b"Valid file content"
        valid_filename = "test.txt"
        valid_content_type = "text/plain"
        
        result = await security_service.validate_file_upload(
            file_data=valid_file_data,
            filename=valid_filename,
            content_type=valid_content_type,
            user_id="test-user-id"
        )
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == True
    
    @pytest.mark.asyncio
    async def test_validate_file_upload_malicious(self, security_service):
        """Test validating malicious file upload"""
        # Test malicious file
        malicious_file_data = b"<script>alert('xss')</script>"
        malicious_filename = "malicious.html"
        malicious_content_type = "text/html"
        
        result = await security_service.validate_file_upload(
            file_data=malicious_file_data,
            filename=malicious_filename,
            content_type=malicious_content_type
        )
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == False
        assert "threats" in result
        assert len(result["threats"]) > 0
    
    @pytest.mark.asyncio
    async def test_validate_file_upload_large_file(self, security_service):
        """Test validating large file upload"""
        # Test large file (10MB)
        large_file_data = b"x" * (10 * 1024 * 1024)
        large_filename = "large_file.bin"
        large_content_type = "application/octet-stream"
        
        result = await security_service.validate_file_upload(
            file_data=large_file_data,
            filename=large_filename,
            content_type=large_content_type
        )
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == False
        assert "threats" in result
        assert "File too large" in result["threats"]
    
    @pytest.mark.asyncio
    async def test_validate_file_upload_wrong_extension(self, security_service):
        """Test validating file with wrong extension"""
        # Test file with wrong extension
        file_data = b"Executable content"
        wrong_filename = "malicious.exe"
        wrong_content_type = "application/octet-stream"
        
        result = await security_service.validate_file_upload(
            file_data=file_data,
            filename=wrong_filename,
            content_type=wrong_content_type
        )
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == False
        assert "threats" in result
        assert "Executable file not allowed" in result["threats"]
    
    @pytest.mark.asyncio
    async def test_validate_input_data(self, security_service):
        """Test validating input data"""
        # Test valid input
        valid_input = {
            "name": "John Doe",
            "email": "john@example.com",
            "age": 30
        }
        
        result = await security_service.validate_input_data(valid_input)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == True
        assert "sanitized_data" in result
    
    @pytest.mark.asyncio
    async def test_validate_input_data_sql_injection(self, security_service):
        """Test validating input with SQL injection"""
        # Test SQL injection input
        malicious_input = {
            "name": "John'; DROP TABLE users; --",
            "email": "john@example.com",
            "age": 30
        }
        
        result = await security_service.validate_input_data(malicious_input)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == False
        assert "threats" in result
        assert "SQL injection detected" in result["threats"]
    
    @pytest.mark.asyncio
    async def test_validate_input_data_xss(self, security_service):
        """Test validating input with XSS"""
        # Test XSS input
        malicious_input = {
            "name": "<script>alert('xss')</script>",
            "email": "john@example.com",
            "age": 30
        }
        
        result = await security_service.validate_input_data(malicious_input)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == False
        assert "threats" in result
        assert "XSS detected" in result["threats"]
    
    @pytest.mark.asyncio
    async def test_validate_input_data_injection(self, security_service):
        """Test validating input with injection attacks"""
        # Test injection input
        malicious_input = {
            "name": "John",
            "email": "john@example.com",
            "age": "30; rm -rf /"
        }
        
        result = await security_service.validate_input_data(malicious_input)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == False
        assert "threats" in result
        assert "Command injection detected" in result["threats"]
    
    @pytest.mark.asyncio
    async def test_validate_input_data_path_traversal(self, security_service):
        """Test validating input with path traversal"""
        # Test path traversal input
        malicious_input = {
            "name": "John",
            "email": "john@example.com",
            "file_path": "../../../etc/passwd"
        }
        
        result = await security_service.validate_input_data(malicious_input)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == False
        assert "threats" in result
        assert "Path traversal detected" in result["threats"]
    
    @pytest.mark.asyncio
    async def test_validate_input_data_sanitization(self, security_service):
        """Test input data sanitization"""
        # Test input that needs sanitization
        input_data = {
            "name": "  John Doe  ",
            "email": "JOHN@EXAMPLE.COM",
            "description": "This is a <b>test</b> description"
        }
        
        result = await security_service.validate_input_data(input_data)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == True
        assert "sanitized_data" in result
        
        sanitized = result["sanitized_data"]
        assert sanitized["name"] == "John Doe"
        assert sanitized["email"] == "john@example.com"
        assert sanitized["description"] == "This is a test description"
    
    @pytest.mark.asyncio
    async def test_validate_input_data_empty_values(self, security_service):
        """Test validating input with empty values"""
        # Test input with empty values
        input_data = {
            "name": "",
            "email": "   ",
            "age": None
        }
        
        result = await security_service.validate_input_data(input_data)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == False
        assert "threats" in result
        assert "Empty values not allowed" in result["threats"]
    
    @pytest.mark.asyncio
    async def test_validate_input_data_invalid_email(self, security_service):
        """Test validating input with invalid email"""
        # Test input with invalid email
        input_data = {
            "name": "John Doe",
            "email": "invalid-email",
            "age": 30
        }
        
        result = await security_service.validate_input_data(input_data)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == False
        assert "threats" in result
        assert "Invalid email format" in result["threats"]
    
    @pytest.mark.asyncio
    async def test_validate_input_data_invalid_age(self, security_service):
        """Test validating input with invalid age"""
        # Test input with invalid age
        input_data = {
            "name": "John Doe",
            "email": "john@example.com",
            "age": -5
        }
        
        result = await security_service.validate_input_data(input_data)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == False
        assert "threats" in result
        assert "Invalid age value" in result["threats"]
    
    @pytest.mark.asyncio
    async def test_validate_input_data_too_long(self, security_service):
        """Test validating input with too long values"""
        # Test input with too long values
        input_data = {
            "name": "A" * 1000,  # Very long name
            "email": "john@example.com",
            "age": 30
        }
        
        result = await security_service.validate_input_data(input_data)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == False
        assert "threats" in result
        assert "Value too long" in result["threats"]
    
    @pytest.mark.asyncio
    async def test_validate_input_data_special_characters(self, security_service):
        """Test validating input with special characters"""
        # Test input with special characters
        input_data = {
            "name": "John O'Connor",
            "email": "john.o'connor@example.com",
            "age": 30
        }
        
        result = await security_service.validate_input_data(input_data)
        
        assert result["success"] == True
        assert "is_valid" in result
        assert result["is_valid"] == True
        assert "sanitized_data" in result
        
        sanitized = result["sanitized_data"]
        assert sanitized["name"] == "John O'Connor"
        assert sanitized["email"] == "john.o'connor@example.com"