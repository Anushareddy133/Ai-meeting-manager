import os
import uuid
import magic
import hashlib
from pathlib import Path
from typing import Optional, Dict, Any
from fastapi import UploadFile, HTTPException, status
from datetime import datetime
import aiofiles
import logging

logger = logging.getLogger(__name__)

class FileUploadService:
    def __init__(self):
        self.upload_dir = Path("uploads")
        self.upload_dir.mkdir(exist_ok=True)
        
        # Create subdirectories
        (self.upload_dir / "audio").mkdir(exist_ok=True)
        (self.upload_dir / "video").mkdir(exist_ok=True)
        (self.upload_dir / "document").mkdir(exist_ok=True)
        
        # Allowed file types and their MIME types
        self.allowed_types = {
            "audio": {
                "mime_types": ["audio/mpeg", "audio/wav", "audio/mp4", "audio/ogg", "audio/webm", "audio/x-m4a", "video/mp4"],
                "extensions": [".mp3", ".wav", ".m4a", ".ogg", ".webm", ".mp4"],
                "max_size": 200 * 1024 * 1024  # 200MB
            },
            "video": {
                "mime_types": ["video/mp4", "video/avi", "video/mov", "video/webm", "video/quicktime"],
                "extensions": [".mp4", ".avi", ".mov", ".webm"],
                "max_size": 1000 * 1024 * 1024  # 1GB
            },
            "document": {
                "mime_types": ["application/pdf", "text/plain", "application/msword"],
                "extensions": [".pdf", ".txt", ".doc", ".docx"],
                "max_size": 100 * 1024 * 1024  # 100MB
            }
        }
    
    async def validate_file(self, file: UploadFile, file_type: str) -> Dict[str, Any]:
        """Validate uploaded file"""
        if file_type not in self.allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file type: {file_type}"
            )
        
        # Check file size
        file_content = await file.read()
        file_size = len(file_content)
        
        if file_size > self.allowed_types[file_type]["max_size"]:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File too large. Max size: {self.allowed_types[file_type]['max_size']} bytes"
            )
        
        # Reset file pointer
        await file.seek(0)
        
        # Detect MIME type
        mime_type = magic.from_buffer(file_content, mime=True)
        
        if mime_type not in self.allowed_types[file_type]["mime_types"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file format. Expected: {self.allowed_types[file_type]['mime_types']}"
            )
        
        # Generate file hash for deduplication
        file_hash = hashlib.md5(file_content).hexdigest()
        
        return {
            "file_size": file_size,
            "mime_type": mime_type,
            "file_hash": file_hash,
            "is_valid": True
        }
    
    async def save_file(self, file: UploadFile, file_type: str, meeting_id: str) -> Dict[str, Any]:
        """Save uploaded file to disk"""
        try:
            # Validate file
            validation_result = await self.validate_file(file, file_type)
            
            # Generate unique filename
            file_id = str(uuid.uuid4())
            file_extension = Path(file.filename).suffix.lower()
            
            if file_extension not in self.allowed_types[file_type]["extensions"]:
                file_extension = self.allowed_types[file_type]["extensions"][0]
            
            filename = f"{file_id}{file_extension}"
            file_path = self.upload_dir / file_type / filename
            
            # Reset file pointer after validation
            await file.seek(0)
            
            # Save file
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)
            
            # Generate file metadata
            file_metadata = {
                "file_id": file_id,
                "original_filename": file.filename,
                "stored_filename": filename,
                "file_path": str(file_path),
                "file_size": validation_result["file_size"],
                "mime_type": validation_result["mime_type"],
                "file_hash": validation_result["file_hash"],
                "file_type": file_type,
                "meeting_id": meeting_id,
                "uploaded_at": datetime.utcnow().isoformat()
            }
            
            logger.info(f"File uploaded successfully: {filename}")
            return file_metadata
            
        except Exception as e:
            logger.error(f"Error saving file: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save file: {str(e)}"
            )
    
    async def delete_file(self, file_path: str) -> bool:
        """Delete file from disk"""
        try:
            file_obj = Path(file_path)
            if file_obj.exists():
                file_obj.unlink()
                logger.info(f"File deleted: {file_path}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error deleting file: {str(e)}")
            return False
    
    async def get_file_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Get file information"""
        try:
            file_obj = Path(file_path)
            if not file_obj.exists():
                return None
            
            stat = file_obj.stat()
            return {
                "file_path": str(file_obj),
                "file_size": stat.st_size,
                "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "exists": True
            }
        except Exception as e:
            logger.error(f"Error getting file info: {str(e)}")
            return None
    
    def get_upload_directory(self, file_type: str) -> str:
        """Get upload directory for file type"""
        return str(self.upload_dir / file_type)
    
    def get_file_url(self, file_path: str) -> str:
        """Generate file URL for serving"""
        relative_path = Path(file_path).relative_to(self.upload_dir)
        return f"/uploads/{relative_path}"

# Global instance
file_upload_service = FileUploadService()
