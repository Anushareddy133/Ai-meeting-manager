from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from typing import Optional
from datetime import datetime
import os
from ..middleware.auth import get_current_user, JWTPayload
from ..middleware.rbac import require_permission, Permission
from ..services.file_upload import file_upload_service
from ..services.media_utils import get_media_duration
from ..database.connection import get_db_context
from ..models.recording import Recording
from ..models.meeting import Meeting
from ..services.security import log_audit_event
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/upload/{meeting_id}")
async def upload_meeting_file(
    meeting_id: str,
    file: UploadFile = File(...),
    file_type: str = Form(...),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Upload file for a meeting"""
    try:
        # Check if meeting exists and user has access
        with get_db_context() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
            if not meeting:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Meeting not found"
                )
            
            # Check access permissions
            if current_user.role != "admin" and current_user.client_id != meeting.client_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this meeting"
                )
        
        # Upload file
        file_metadata = await file_upload_service.save_file(file, file_type, meeting_id)
        
        # Calculate duration for audio/video files
        duration_seconds = None
        if file_type in ["audio", "video"]:
            try:
                duration_seconds = get_media_duration(file_metadata["file_path"], file_type)
                if duration_seconds:
                    logger.info(f"Calculated duration for {file_metadata['file_path']}: {duration_seconds} seconds")
                else:
                    logger.warning(f"Could not calculate duration for {file_metadata['file_path']}")
            except Exception as e:
                logger.error(f"Error calculating duration: {str(e)}")
                # Continue without duration - it's not critical
        
        # Save recording record to database
        with get_db_context() as db:
            recording = Recording(
                meeting_id=meeting_id,
                local_path=file_metadata["file_path"],
                duration_seconds=duration_seconds,
                file_size_bytes=file_metadata["file_size"],
                uploaded_at=datetime.utcnow()
            )
            db.add(recording)
            db.commit()
            db.refresh(recording)
            
            file_metadata["recording_id"] = recording.id
            file_metadata["duration_seconds"] = duration_seconds
        
        # Log audit event
        await log_audit_event(
            user_id=current_user.user_id,
            action="upload_file",
            resource_type="file",
            resource_id=recording.id,
            details={"file_type": file_type, "file_size": file_metadata.get("file_size"), "meeting_id": meeting_id},
            success=True
        )
        
        return {
            "success": True,
            "message": "File uploaded successfully",
            "file_metadata": file_metadata
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}")
        await log_audit_event(
            user_id=current_user.user_id,
            action="upload_file_error",
            resource_type="file",
            details={"meeting_id": meeting_id, "file_type": file_type, "error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload file: {str(e)}"
        )

@router.get("/files/{meeting_id}")
async def get_meeting_files(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get all files for a meeting"""
    try:
        # Check if meeting exists and user has access
        with get_db_context() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
            if not meeting:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Meeting not found"
                )
            
            # Check access permissions
            if current_user.role != "admin" and current_user.client_id != meeting.client_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this meeting"
                )
            
            # Get recordings
            recordings = db.query(Recording).filter(Recording.meeting_id == meeting_id).all()
            
            files = []
            for recording in recordings:
                file_info = await file_upload_service.get_file_info(recording.local_path)
                if file_info:
                    files.append({
                        "recording_id": recording.id,
                        "file_path": recording.local_path,
                        "file_size": recording.file_size_bytes,
                        "uploaded_at": recording.uploaded_at.isoformat(),
                        "file_url": file_upload_service.get_file_url(recording.local_path),
                        "file_info": file_info
                    })
        
        return {
            "meeting_id": meeting_id,
            "files": files,
            "total_files": len(files)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting meeting files: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get meeting files: {str(e)}"
        )

@router.get("/download/{recording_id}")
async def download_meeting_file(
    recording_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Download a meeting file"""
    try:
        with get_db_context() as db:
            recording = db.query(Recording).filter(Recording.id == recording_id).first()
            if not recording:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Recording not found"
                )
            
            # Check access permissions
            meeting = db.query(Meeting).filter(Meeting.id == recording.meeting_id).first()
            if current_user.role != "admin" and current_user.client_id != meeting.client_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this recording"
                )
            
            # Check if file exists
            if not recording.local_path or not os.path.exists(recording.local_path):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="File not found on disk"
                )
            
            # Return file
            from fastapi.responses import FileResponse
            return FileResponse(
                path=recording.local_path,
                filename=os.path.basename(recording.local_path),
                media_type='application/octet-stream'
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading file: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to download file: {str(e)}"
        )

@router.delete("/delete/{recording_id}")
async def delete_meeting_file(
    recording_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Delete a meeting file"""
    try:
        with get_db_context() as db:
            recording = db.query(Recording).filter(Recording.id == recording_id).first()
            if not recording:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Recording not found"
                )
            
            # Check access permissions
            meeting = db.query(Meeting).filter(Meeting.id == recording.meeting_id).first()
            if current_user.role != "admin" and current_user.client_id != meeting.client_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this recording"
                )
            
            # Delete file from disk
            file_deleted = await file_upload_service.delete_file(recording.local_path)
            
            # Delete recording record
            db.delete(recording)
            db.commit()
        
        # Log audit event
        await log_audit_event(
            user_id=current_user.user_id,
            action="delete_file",
            resource_type="file",
            resource_id=recording_id,
            details={"meeting_id": recording.meeting_id, "file_deleted": file_deleted},
            success=True
        )
        
        return {
            "success": True,
            "message": "File deleted successfully",
            "file_deleted": file_deleted
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting file: {str(e)}")
        await log_audit_event(
            user_id=current_user.user_id,
            action="delete_file_error",
            resource_type="file",
            resource_id=recording_id,
            details={"error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete file: {str(e)}"
        )

@router.get("/upload/info")
async def get_upload_info():
    """Get upload configuration information"""
    return {
        "allowed_types": file_upload_service.allowed_types,
        "upload_directories": {
            "audio": file_upload_service.get_upload_directory("audio"),
            "video": file_upload_service.get_upload_directory("video"),
            "document": file_upload_service.get_upload_directory("document")
        }
    }
