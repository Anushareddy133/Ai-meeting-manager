"""
Unit tests for job queue functionality
"""

import pytest
from unittest.mock import patch, Mock, AsyncMock
from app.services.job_queue import JobQueueService
from app.models.job import JobStatus, JobType
from tests.factories import TestDataFactory

class TestJobQueueService:
    """Test job queue functionality"""
    
    @pytest.fixture
    def job_queue(self):
        """Create job queue instance"""
        return JobQueueService()
    
    @pytest.mark.asyncio
    async def test_add_job(self, job_queue):
        """Test adding a job to the queue"""
        job_data = {
            "job_type": "test_job",
            "payload": {"test": "data"},
            "priority": JobPriority.HIGH
        }
        
        result = await job_queue.add_job(**job_data)
        
        assert result["success"] == True
        assert "job_id" in result
        assert result["job_id"] is not None
    
    @pytest.mark.asyncio
    async def test_get_job_status(self, job_queue):
        """Test getting job status"""
        # Add a job
        job_data = {
            "job_type": "test_job",
            "payload": {"test": "data"},
            "priority": JobPriority.MEDIUM
        }
        
        add_result = await job_queue.add_job(**job_data)
        job_id = add_result["job_id"]
        
        # Get job status
        status_result = await job_queue.get_job_status(job_id)
        
        assert status_result["success"] == True
        assert "job_id" in status_result
        assert "status" in status_result
        assert "created_at" in status_result
        assert status_result["job_id"] == job_id
    
    @pytest.mark.asyncio
    async def test_update_job_status(self, job_queue):
        """Test updating job status"""
        # Add a job
        job_data = {
            "job_type": "test_job",
            "payload": {"test": "data"},
            "priority": JobPriority.LOW
        }
        
        add_result = await job_queue.add_job(**job_data)
        job_id = add_result["job_id"]
        
        # Update job status
        update_result = await job_queue.update_job_status(
            job_id, 
            JobStatus.IN_PROGRESS,
            progress=50
        )
        
        assert update_result["success"] == True
        assert "job_id" in update_result
        assert "status" in update_result
        assert "progress" in update_result
        assert update_result["status"] == JobStatus.IN_PROGRESS
        assert update_result["progress"] == 50
    
    @pytest.mark.asyncio
    async def test_get_jobs_by_status(self, job_queue):
        """Test getting jobs by status"""
        # Add multiple jobs
        job1_data = {
            "job_type": "test_job_1",
            "payload": {"test": "data1"},
            "priority": JobPriority.HIGH
        }
        job2_data = {
            "job_type": "test_job_2",
            "payload": {"test": "data2"},
            "priority": JobPriority.MEDIUM
        }
        
        await job_queue.add_job(**job1_data)
        await job_queue.add_job(**job2_data)
        
        # Get jobs by status
        result = await job_queue.get_jobs_by_status(JobStatus.PENDING)
        
        assert result["success"] == True
        assert "jobs" in result
        assert len(result["jobs"]) >= 2
        
        # Check that all jobs have the correct status
        for job in result["jobs"]:
            assert job["status"] == JobStatus.PENDING
    
    @pytest.mark.asyncio
    async def test_get_jobs_by_type(self, job_queue):
        """Test getting jobs by type"""
        # Add jobs of different types
        job1_data = {
            "job_type": "transcription",
            "payload": {"file_path": "/test/audio.mp3"},
            "priority": JobPriority.HIGH
        }
        job2_data = {
            "job_type": "summarization",
            "payload": {"meeting_id": "test-meeting-id"},
            "priority": JobPriority.MEDIUM
        }
        job3_data = {
            "job_type": "transcription",
            "payload": {"file_path": "/test/audio2.mp3"},
            "priority": JobPriority.LOW
        }
        
        await job_queue.add_job(**job1_data)
        await job_queue.add_job(**job2_data)
        await job_queue.add_job(**job3_data)
        
        # Get jobs by type
        result = await job_queue.get_jobs_by_type("transcription")
        
        assert result["success"] == True
        assert "jobs" in result
        assert len(result["jobs"]) >= 2
        
        # Check that all jobs have the correct type
        for job in result["jobs"]:
            assert job["job_type"] == "transcription"
    
    @pytest.mark.asyncio
    async def test_get_queue_stats(self, job_queue):
        """Test getting job queue statistics"""
        # Add jobs with different statuses
        job1_data = {
            "job_type": "test_job_1",
            "payload": {"test": "data1"},
            "priority": JobPriority.HIGH
        }
        job2_data = {
            "job_type": "test_job_2",
            "payload": {"test": "data2"},
            "priority": JobPriority.MEDIUM
        }
        
        await job_queue.add_job(**job1_data)
        await job_queue.add_job(**job2_data)
        
        # Get queue stats
        result = await job_queue.get_queue_stats()
        
        assert result["success"] == True
        assert "total_jobs" in result
        assert "jobs_by_status" in result
        assert "jobs_by_priority" in result
        assert "jobs_by_type" in result
        assert result["total_jobs"] >= 2
    
    @pytest.mark.asyncio
    async def test_retry_failed_job(self, job_queue):
        """Test retrying a failed job"""
        # Add a job
        job_data = {
            "job_type": "test_job",
            "payload": {"test": "data"},
            "priority": JobPriority.MEDIUM
        }
        
        add_result = await job_queue.add_job(**job_data)
        job_id = add_result["job_id"]
        
        # Mark job as failed
        await job_queue.update_job_status(job_id, JobStatus.FAILED)
        
        # Retry the job
        retry_result = await job_queue.retry_failed_job(job_id)
        
        assert retry_result["success"] == True
        assert "job_id" in retry_result
        assert "status" in retry_result
        assert retry_result["status"] == JobStatus.PENDING
    
    @pytest.mark.asyncio
    async def test_cancel_job(self, job_queue):
        """Test cancelling a job"""
        # Add a job
        job_data = {
            "job_type": "test_job",
            "payload": {"test": "data"},
            "priority": JobPriority.MEDIUM
        }
        
        add_result = await job_queue.add_job(**job_data)
        job_id = add_result["job_id"]
        
        # Cancel the job
        cancel_result = await job_queue.cancel_job(job_id)
        
        assert cancel_result["success"] == True
        assert "job_id" in cancel_result
        assert "status" in cancel_result
        assert cancel_result["status"] == JobStatus.CANCELLED
    
    @pytest.mark.asyncio
    async def test_cleanup_old_jobs(self, job_queue):
        """Test cleaning up old jobs"""
        # Add a job
        job_data = {
            "job_type": "test_job",
            "payload": {"test": "data"},
            "priority": JobPriority.MEDIUM
        }
        
        add_result = await job_queue.add_job(**job_data)
        job_id = add_result["job_id"]
        
        # Mark job as completed
        await job_queue.update_job_status(job_id, JobStatus.COMPLETED)
        
        # Cleanup old jobs
        cleanup_result = await job_queue.cleanup_old_jobs(days=0)  # Clean up all jobs
        
        assert cleanup_result["success"] == True
        assert "cleaned_jobs" in cleanup_result
        assert cleanup_result["cleaned_jobs"] >= 1
    
    @pytest.mark.asyncio
    async def test_get_job_history(self, job_queue):
        """Test getting job history"""
        # Add a job
        job_data = {
            "job_type": "test_job",
            "payload": {"test": "data"},
            "priority": JobPriority.MEDIUM
        }
        
        add_result = await job_queue.add_job(**job_data)
        job_id = add_result["job_id"]
        
        # Update job status multiple times
        await job_queue.update_job_status(job_id, JobStatus.IN_PROGRESS)
        await job_queue.update_job_status(job_id, JobStatus.COMPLETED)
        
        # Get job history
        history_result = await job_queue.get_job_history(job_id)
        
        assert history_result["success"] == True
        assert "history" in history_result
        assert len(history_result["history"]) >= 3  # Created, In Progress, Completed