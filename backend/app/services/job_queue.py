"""
Job queue service for background task processing
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from enum import Enum
from sqlalchemy.orm import Session
from ..database.connection import get_db_context
from ..models.job import Job, JobStatus, JobType

logger = logging.getLogger(__name__)

class JobQueueService:
    """Service for managing background jobs"""
    
    def __init__(self):
        self.job_queue = asyncio.Queue()
        self.running_jobs = {}
        self.max_concurrent_jobs = 5
    
    async def create_job(
        self,
        job_type: JobType,
        payload: Dict[str, Any],
        priority: int = 1,
        scheduled_for: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a new job"""
        try:
            with get_db_context() as db:
                job = Job(
                    job_type=job_type,
                    payload=payload,
                    priority=priority,
                    scheduled_for=scheduled_for or datetime.utcnow(),
                    status=JobStatus.PENDING
                )
                
                db.add(job)
                db.commit()
                db.refresh(job)
                
                # Add to queue if not scheduled for future
                if not scheduled_for or scheduled_for <= datetime.utcnow():
                    await self.job_queue.put(job)
                
                logger.info(f"Created job {job.id} of type {job_type}")
                return {
                    "success": True,
                    "job_id": job.id,
                    "status": job.status
                }
        except Exception as e:
            logger.error(f"Error creating job: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get job status"""
        try:
            with get_db_context() as db:
                job = db.query(Job).filter(Job.id == job_id).first()
                if not job:
                    return {"success": False, "error": "Job not found"}
                
                return {
                    "success": True,
                    "job": {
                        "id": job.id,
                        "job_type": job.job_type,
                        "status": job.status,
                        "progress": job.progress,
                        "result": job.result,
                        "error": job.error,
                        "created_at": job.created_at.isoformat(),
                        "started_at": job.started_at.isoformat() if job.started_at else None,
                        "completed_at": job.completed_at.isoformat() if job.completed_at else None
                    }
                }
        except Exception as e:
            logger.error(f"Error getting job status: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_jobs(
        self,
        status: Optional[JobStatus] = None,
        job_type: Optional[JobType] = None,
        page: int = 1,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Get jobs with filters and pagination"""
        try:
            with get_db_context() as db:
                offset = (page - 1) * limit
                
                query = db.query(Job)
                
                if status:
                    query = query.filter(Job.status == status)
                if job_type:
                    query = query.filter(Job.job_type == job_type)
                
                jobs = query.order_by(Job.created_at.desc()).offset(offset).limit(limit).all()
                total_jobs = query.count()
                
                job_data = []
                for job in jobs:
                    job_data.append({
                        "id": job.id,
                        "job_type": job.job_type,
                        "status": job.status,
                        "priority": job.priority,
                        "progress": job.progress,
                        "created_at": job.created_at.isoformat(),
                        "started_at": job.started_at.isoformat() if job.started_at else None,
                        "completed_at": job.completed_at.isoformat() if job.completed_at else None
                    })
                
                return {
                    "success": True,
                    "jobs": job_data,
                    "total_jobs": total_jobs,
                    "page": page,
                    "limit": limit,
                    "total_pages": (total_jobs + limit - 1) // limit
                }
        except Exception as e:
            logger.error(f"Error getting jobs: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def cancel_job(self, job_id: str) -> Dict[str, Any]:
        """Cancel a job"""
        try:
            with get_db_context() as db:
                job = db.query(Job).filter(Job.id == job_id).first()
                if not job:
                    return {"success": False, "error": "Job not found"}
                
                if job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
                    return {"success": False, "error": "Job cannot be cancelled"}
                
                job.status = JobStatus.CANCELLED
                job.completed_at = datetime.utcnow()
                db.commit()
                
                # Remove from running jobs if it's running
                if job_id in self.running_jobs:
                    del self.running_jobs[job_id]
                
                logger.info(f"Cancelled job {job_id}")
                return {"success": True, "message": "Job cancelled successfully"}
        except Exception as e:
            logger.error(f"Error cancelling job: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def retry_job(self, job_id: str) -> Dict[str, Any]:
        """Retry a failed job"""
        try:
            with get_db_context() as db:
                job = db.query(Job).filter(Job.id == job_id).first()
                if not job:
                    return {"success": False, "error": "Job not found"}
                
                if job.status != JobStatus.FAILED:
                    return {"success": False, "error": "Only failed jobs can be retried"}
                
                job.status = JobStatus.PENDING
                job.started_at = None
                job.completed_at = None
                job.error = None
                job.progress = 0
                db.commit()
                
                # Add back to queue
                await self.job_queue.put(job)
                
                logger.info(f"Retrying job {job_id}")
                return {"success": True, "message": "Job queued for retry"}
        except Exception as e:
            logger.error(f"Error retrying job: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def process_jobs(self):
        """Process jobs from the queue"""
        while True:
            try:
                # Wait for a job
                job = await self.job_queue.get()
                
                # Check if we have capacity
                if len(self.running_jobs) >= self.max_concurrent_jobs:
                    # Put job back and wait
                    await self.job_queue.put(job)
                    await asyncio.sleep(1)
                    continue
                
                # Start processing the job
                asyncio.create_task(self._process_single_job(job))
                
            except Exception as e:
                logger.error(f"Error processing job queue: {str(e)}")
                await asyncio.sleep(1)
    
    async def _process_single_job(self, job: Job):
        """Process a single job"""
        try:
            self.running_jobs[job.id] = job
            
            # Update job status
            with get_db_context() as db:
                job.status = JobStatus.RUNNING
                job.started_at = datetime.utcnow()
                db.commit()
            
            # Process based on job type
            if job.job_type == JobType.TRANSCRIPTION:
                await self._process_transcription_job(job)
            elif job.job_type == JobType.SUMMARIZATION:
                await self._process_summarization_job(job)
            elif job.job_type == JobType.TAG_GENERATION:
                await self._process_tag_generation_job(job)
            elif job.job_type == JobType.REPORT_GENERATION:
                await self._process_report_generation_job(job)
            else:
                raise ValueError(f"Unknown job type: {job.job_type}")
            
        except Exception as e:
            logger.error(f"Error processing job {job.id}: {str(e)}")
            await self._mark_job_failed(job, str(e))
        finally:
            # Remove from running jobs
            if job.id in self.running_jobs:
                del self.running_jobs[job.id]
    
    async def _process_transcription_job(self, job: Job):
        """Process transcription job"""
        # Mock implementation
        await asyncio.sleep(2)  # Simulate processing time
        await self._mark_job_completed(job, {"message": "Transcription completed"})
    
    async def _process_summarization_job(self, job: Job):
        """Process summarization job"""
        # Mock implementation
        await asyncio.sleep(1)  # Simulate processing time
        await self._mark_job_completed(job, {"message": "Summarization completed"})
    
    async def _process_tag_generation_job(self, job: Job):
        """Process tag generation job"""
        # Mock implementation
        await asyncio.sleep(1)  # Simulate processing time
        await self._mark_job_completed(job, {"message": "Tag generation completed"})
    
    async def _process_report_generation_job(self, job: Job):
        """Process report generation job"""
        # Mock implementation
        await asyncio.sleep(3)  # Simulate processing time
        await self._mark_job_completed(job, {"message": "Report generation completed"})
    
    async def _mark_job_completed(self, job: Job, result: Dict[str, Any]):
        """Mark job as completed"""
        with get_db_context() as db:
            job.status = JobStatus.COMPLETED
            job.result = result
            job.completed_at = datetime.utcnow()
            job.progress = 100
            db.commit()
    
    async def _mark_job_failed(self, job: Job, error: str):
        """Mark job as failed"""
        with get_db_context() as db:
            job.status = JobStatus.FAILED
            job.error = error
            job.completed_at = datetime.utcnow()
            db.commit()

# Global instance
job_queue_service = JobQueueService()