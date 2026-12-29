from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Optional, Dict, Any
from pydantic import BaseModel
from ..middleware.auth import get_current_user, JWTPayload
from ..middleware.rbac import require_admin
from ..services.job_queue import job_queue_service, JobType, JobStatus
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

class JobRequest(BaseModel):
    job_type: str
    payload: Dict[str, Any]
    priority: int = 0
    delay_seconds: int = 0

@router.post("/jobs")
async def create_job(
    job_request: JobRequest,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Create a new background job"""
    try:
        # Validate job type
        try:
            job_type = JobType(job_request.job_type)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid job type: {job_request.job_type}"
            )
        
        # Add user context to payload
        job_request.payload["user_id"] = current_user.user_id
        job_request.payload["client_id"] = current_user.client_id
        
        # Create job
        result = await job_queue_service.create_job(
            job_type=job_type,
            payload=job_request.payload,
            priority=job_request.priority
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
        
        job_id = result["job_id"]
        
        return {
            "success": True,
            "message": "Job created successfully",
            "job_id": job_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating job: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create job: {str(e)}"
        )

@router.get("/jobs/{job_id}")
async def get_job_status(
    job_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get job status"""
    try:
        result = await job_queue_service.get_job_status(job_id)
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result["error"]
            )
        
        job = result["job"]
        
        # Check if user has access to this job
        import json
        payload = json.loads(job["payload"]) if job["payload"] else {}
        if payload.get("user_id") != current_user.user_id and current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this job"
            )
        
        return {
            "job_id": job["id"],
            "type": job["type"],
            "status": job["status"],
            "created_at": job["created_at"],
            "started_at": job["started_at"],
            "completed_at": job["completed_at"],
            "error": job["error"],
            "retry_count": job["retry_count"],
            "max_retries": job["max_retries"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting job status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get job status: {str(e)}"
        )

@router.delete("/jobs/{job_id}")
async def cancel_job(
    job_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Cancel a pending job"""
    try:
        result = await job_queue_service.get_job_status(job_id)
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result["error"]
            )
        
        job = result["job"]
        
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found"
            )
        
        # Check if user has access to this job
        import json
        payload = json.loads(job["payload"]) if job["payload"] else {}
        if payload.get("user_id") != current_user.user_id and current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this job"
            )
        
        # Check if job can be cancelled
        if job["status"] not in [JobStatus.PENDING.value, JobStatus.RUNNING.value]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Job cannot be cancelled in current status"
            )
        
        result = await job_queue_service.cancel_job(job_id)
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
        
        success = True
        
        if success:
            return {
                "success": True,
                "message": "Job cancelled successfully"
            }
        else:
            return {
                "success": False,
                "message": "Failed to cancel job"
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling job: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel job: {str(e)}"
        )

@router.get("/jobs")
async def list_jobs(
    status: Optional[str] = Query(None, description="Filter by job status"),
    job_type: Optional[str] = Query(None, description="Filter by job type"),
    limit: int = Query(50, description="Maximum number of jobs to return"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """List jobs for the current user"""
    try:
        # Parse filters
        status_filter = None
        if status:
            try:
                status_filter = JobStatus(status)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid status: {status}"
                )
        
        type_filter = None
        if job_type:
            try:
                type_filter = JobType(job_type)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid job type: {job_type}"
                )
        
        # Get jobs from service
        result = await job_queue_service.get_jobs(
            status=status_filter,
            job_type=type_filter,
            page=1,
            limit=limit
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
        
        # Filter by user access
        user_jobs = []
        for job in result["jobs"]:
            # Check if user has access to this job
            if current_user.role == "admin":
                user_jobs.append(job)
            else:
                # For non-admin users, check if they created the job
                import json
                payload = json.loads(job["payload"]) if job["payload"] else {}
                if payload.get("user_id") == current_user.user_id:
                    user_jobs.append(job)
        
        return {
            "jobs": user_jobs,
            "total": len(user_jobs),
            "filters": {
                "status": status,
                "job_type": job_type,
                "limit": limit
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing jobs: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list jobs: {str(e)}"
        )

@router.get("/jobs/queue/status")
async def get_queue_status(current_user: JWTPayload = Depends(require_admin)):
    """Get job queue status (admin only)"""
    try:
        # Mock queue status for now
        status = {
            "queue_size": 0,
            "running_jobs": 0,
            "completed_jobs": 0,
            "failed_jobs": 0
        }
        return status
        
    except Exception as e:
        logger.error(f"Error getting queue status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get queue status: {str(e)}"
        )

@router.post("/jobs/process-meeting")
async def process_meeting_job(
    meeting_id: str,
    file_path: Optional[str] = None,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Create a complete meeting processing job"""
    try:
        payload = {
            "meeting_id": meeting_id,
            "file_path": file_path
        }
        
        result = await job_queue_service.create_job(
            job_type=JobType.TRANSCRIPTION,  # Use existing job type
            payload=payload,
            priority=1  # High priority for meeting processing
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
        
        job_id = result["job_id"]
        
        return {
            "success": True,
            "message": "Meeting processing job created successfully",
            "job_id": job_id
        }
        
    except Exception as e:
        logger.error(f"Error creating meeting processing job: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create meeting processing job: {str(e)}"
        )

@router.post("/jobs/transcribe")
async def transcribe_audio_job(
    meeting_id: str,
    file_path: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Create an audio transcription job"""
    try:
        payload = {
            "meeting_id": meeting_id,
            "file_path": file_path
        }
        
        result = await job_queue_service.create_job(
            job_type=JobType.TRANSCRIPTION,
            payload=payload,
            priority=2
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
        
        job_id = result["job_id"]
        
        return {
            "success": True,
            "message": "Transcription job created successfully",
            "job_id": job_id
        }
        
    except Exception as e:
        logger.error(f"Error creating transcription job: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create transcription job: {str(e)}"
        )

@router.post("/jobs/summarize")
async def summarize_meeting_job(
    meeting_id: str,
    style: str = "short",
    current_user: JWTPayload = Depends(get_current_user)
):
    """Create a meeting summarization job"""
    try:
        payload = {
            "meeting_id": meeting_id,
            "style": style
        }
        
        result = await job_queue_service.create_job(
            job_type=JobType.SUMMARIZATION,
            payload=payload,
            priority=3
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
        
        job_id = result["job_id"]
        
        return {
            "success": True,
            "message": "Summarization job created successfully",
            "job_id": job_id
        }
        
    except Exception as e:
        logger.error(f"Error creating summarization job: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create summarization job: {str(e)}"
        )
