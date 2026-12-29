"""
Unit tests for file upload service
"""

import pytest
import os
import tempfile
from unittest.mock import patch, Mock, AsyncMock
from app.services.file_upload import FileUploadService
from tests.factories import TestDataFactory

class TestFileUploadService:
    """Test file upload service functionality"""
    
    @pytest.fixture
    def file_upload_service(self):
        """Create file upload service instance"""
        return FileUploadService()
    
    @pytest.fixture
    def temp_file(self):
        """Create temporary file for testing"""
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as f:
            f.write(b"fake audio content")
            temp_path = f.name
        yield temp_path
        os.unlink(temp_path)
    
    @pytest.mark.asyncio
    async def test_upload_file_local_storage(self, file_upload_service, temp_file):
        """Test uploading file to local storage"""
        # Read file content
        with open(temp_file, 'rb') as f:
            file_data = f.read()
        
        # Test upload
        result = await file_upload_service.upload_file(
            file_data=file_data,
            filename="test_audio.mp3",
            content_type="audio/mpeg"
        )
        
        assert result["success"] == True
        assert "local_path" in result
        assert "filename" in result
        assert result["filename"].endswith(".mp3")
        assert os.path.exists(result["local_path"])
        
        # Clean up
        if result["local_path"]:
            os.unlink(result["local_path"])
    
    @pytest.mark.asyncio
    async def test_upload_file_s3_storage(self, file_upload_service, temp_file):
        """Test uploading file to S3 storage"""
        # Mock S3 client
        with patch.object(file_upload_service, 's3_client') as mock_s3:
            file_upload_service.use_s3 = True
            file_upload_service.s3_bucket_name = "test-bucket"
            file_upload_service.s3_region = "us-east-1"
            
            # Read file content
            with open(temp_file, 'rb') as f:
                file_data = f.read()
            
            # Test upload
            result = await file_upload_service.upload_file(
                file_data=file_data,
                filename="test_audio.mp3",
                content_type="audio/mpeg"
            )
            
            assert result["success"] == True
            assert "s3_url" in result
            assert "filename" in result
            assert result["filename"].endswith(".mp3")
            assert "test-bucket" in result["s3_url"]
    
    @pytest.mark.asyncio
    async def test_validate_file_type_valid(self, file_upload_service, temp_file):
        """Test validating valid file type"""
        # Read file content
        with open(temp_file, 'rb') as f:
            file_data = f.read()
        
        # Test validation
        allowed_types = ["audio/mpeg", "audio/wav", "audio/mp3"]
        result = file_upload_service.validate_file_type(file_data, allowed_types)
        
        assert result == True
    
    @pytest.mark.asyncio
    async def test_validate_file_type_invalid(self, file_upload_service, temp_file):
        """Test validating invalid file type"""
        # Read file content
        with open(temp_file, 'rb') as f:
            file_data = f.read()
        
        # Test validation with wrong type
        allowed_types = ["video/mp4", "video/avi"]
        result = file_upload_service.validate_file_type(file_data, allowed_types)
        
        assert result == False
    
    @pytest.mark.asyncio
    async def test_upload_file_s3_error(self, file_upload_service, temp_file):
        """Test S3 upload error handling"""
        # Mock S3 client to raise error
        with patch.object(file_upload_service, 's3_client') as mock_s3:
            file_upload_service.use_s3 = True
            file_upload_service.s3_bucket_name = "test-bucket"
            file_upload_service.s3_region = "us-east-1"
            
            # Mock S3 error
            from botocore.exceptions import ClientError
            mock_s3.put_object.side_effect = ClientError(
                error_response={'Error': {'Code': 'NoSuchBucket'}},
                operation_name='PutObject'
            )
            
            # Read file content
            with open(temp_file, 'rb') as f:
                file_data = f.read()
            
            # Test upload
            result = await file_upload_service.upload_file(
                file_data=file_data,
                filename="test_audio.mp3",
                content_type="audio/mpeg"
            )
            
            assert result["success"] == False
            assert "error" in result
            assert "S3 upload failed" in result["error"]
    
    @pytest.mark.asyncio
    async def test_upload_file_creates_directory(self, file_upload_service, temp_file):
        """Test that upload creates directory if it doesn't exist"""
        # Set upload directory to non-existent path
        original_upload_dir = file_upload_service.upload_dir
        file_upload_service.upload_dir = "/tmp/non_existent_upload_dir"
        
        try:
            # Read file content
            with open(temp_file, 'rb') as f:
                file_data = f.read()
            
            # Test upload
            result = await file_upload_service.upload_file(
                file_data=file_data,
                filename="test_audio.mp3",
                content_type="audio/mpeg"
            )
            
            assert result["success"] == True
            assert os.path.exists(file_upload_service.upload_dir)
            
            # Clean up
            if result["local_path"]:
                os.unlink(result["local_path"])
            os.rmdir(file_upload_service.upload_dir)
            
        finally:
            file_upload_service.upload_dir = original_upload_dir
    
    @pytest.mark.asyncio
    async def test_upload_file_generates_unique_filename(self, file_upload_service, temp_file):
        """Test that upload generates unique filename"""
        # Read file content
        with open(temp_file, 'rb') as f:
            file_data = f.read()
        
        # Upload same file twice
        result1 = await file_upload_service.upload_file(
            file_data=file_data,
            filename="test_audio.mp3",
            content_type="audio/mpeg"
        )
        
        result2 = await file_upload_service.upload_file(
            file_data=file_data,
            filename="test_audio.mp3",
            content_type="audio/mpeg"
        )
        
        assert result1["success"] == True
        assert result2["success"] == True
        assert result1["filename"] != result2["filename"]
        assert result1["filename"] != "test_audio.mp3"
        assert result2["filename"] != "test_audio.mp3"
        
        # Clean up
        if result1["local_path"]:
            os.unlink(result1["local_path"])
        if result2["local_path"]:
            os.unlink(result2["local_path"])
    
    @pytest.mark.asyncio
    async def test_upload_file_preserves_extension(self, file_upload_service, temp_file):
        """Test that upload preserves file extension"""
        # Read file content
        with open(temp_file, 'rb') as f:
            file_data = f.read()
        
        # Test different file extensions
        test_cases = [
            ("test_audio.mp3", "audio/mpeg"),
            ("test_video.mp4", "video/mp4"),
            ("test_document.pdf", "application/pdf")
        ]
        
        for filename, content_type in test_cases:
            result = await file_upload_service.upload_file(
                file_data=file_data,
                filename=filename,
                content_type=content_type
            )
            
            assert result["success"] == True
            assert result["filename"].endswith(os.path.splitext(filename)[1])
            
            # Clean up
            if result["local_path"]:
                os.unlink(result["local_path"])
    
    @pytest.mark.asyncio
    async def test_upload_file_empty_data(self, file_upload_service):
        """Test uploading empty file data"""
        # Test with empty data
        result = await file_upload_service.upload_file(
            file_data=b"",
            filename="empty_file.txt",
            content_type="text/plain"
        )
        
        assert result["success"] == True
        assert "filename" in result
        assert result["filename"].endswith(".txt")
        
        # Clean up
        if result["local_path"]:
            os.unlink(result["local_path"])
    
    @pytest.mark.asyncio
    async def test_upload_file_large_file(self, file_upload_service):
        """Test uploading large file"""
        # Create large file data (1MB)
        large_data = b"x" * (1024 * 1024)
        
        # Test upload
        result = await file_upload_service.upload_file(
            file_data=large_data,
            filename="large_file.bin",
            content_type="application/octet-stream"
        )
        
        assert result["success"] == True
        assert "filename" in result
        assert result["filename"].endswith(".bin")
        
        # Verify file size
        if result["local_path"]:
            file_size = os.path.getsize(result["local_path"])
            assert file_size == len(large_data)
            
            # Clean up
            os.unlink(result["local_path"])
    
    @pytest.mark.asyncio
    async def test_upload_file_s3_configuration(self, file_upload_service):
        """Test S3 configuration detection"""
        # Test with S3 configured
        file_upload_service.s3_bucket_name = "test-bucket"
        file_upload_service.s3_region = "us-east-1"
        file_upload_service.s3_access_key = "test-key"
        file_upload_service.s3_secret_key = "test-secret"
        
        # Reinitialize to check S3 configuration
        service = FileUploadService()
        assert service.use_s3 == True
        
        # Test without S3 configured
        file_upload_service.s3_bucket_name = None
        file_upload_service.s3_region = None
        file_upload_service.s3_access_key = None
        file_upload_service.s3_secret_key = None
        
        service = FileUploadService()
        assert service.use_s3 == False
