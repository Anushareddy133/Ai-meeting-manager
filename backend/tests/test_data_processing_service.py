"""
Unit tests for data processing service
"""

import pytest
from unittest.mock import patch, Mock, AsyncMock
from app.services.data_processing import DataProcessingService
from tests.factories import TestDataFactory

class TestDataProcessingService:
    """Test data processing service functionality"""
    
    @pytest.fixture
    def processing_service(self):
        """Create data processing service instance"""
        return DataProcessingService()
    
    @pytest.mark.asyncio
    async def test_clean_transcript(self, processing_service):
        """Test transcript cleaning"""
        raw_transcript = """
        [00:00:15] Speaker 1: Um, so, like, you know, we need to, uh, discuss the project.
        [00:00:25] Speaker 2: Yeah, absolutely. I think, um, we should, like, focus on the timeline.
        [00:00:35] Speaker 1: Right, right. So, uh, what do you think about, um, the budget?
        """
        
        result = await processing_service.clean_transcript(raw_transcript)
        
        assert result["success"] == True
        assert "cleaned_transcript" in result
        cleaned = result["cleaned_transcript"]
        
        # Check that filler words are removed
        assert "um" not in cleaned.lower()
        assert "uh" not in cleaned.lower()
        assert "like" not in cleaned.lower()
        assert "you know" not in cleaned.lower()
        
        # Check that content is preserved
        assert "discuss the project" in cleaned
        assert "focus on the timeline" in cleaned
        assert "what do you think about the budget" in cleaned
    
    @pytest.mark.asyncio
    async def test_clean_transcript_empty(self, processing_service):
        """Test cleaning empty transcript"""
        result = await processing_service.clean_transcript("")
        
        assert result["success"] == True
        assert "cleaned_transcript" in result
        assert result["cleaned_transcript"] == ""
    
    @pytest.mark.asyncio
    async def test_identify_speakers(self, processing_service, db_session):
        """Test speaker identification"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Speaker Identification Meeting"
        )
        
        # Create participants
        participant1 = TestDataFactory.create_participant(
            db_session,
            meeting_id=meeting.id,
            name="John Doe",
            email="john@example.com"
        )
        participant2 = TestDataFactory.create_participant(
            db_session,
            meeting_id=meeting.id,
            name="Jane Smith",
            email="jane@example.com"
        )
        
        # Create transcripts with speaker labels
        transcript1 = TestDataFactory.create_transcript(
            db_session,
            meeting_id=meeting.id,
            speaker_label="Speaker 1",
            text="Hello everyone, let's start the meeting"
        )
        transcript2 = TestDataFactory.create_transcript(
            db_session,
            meeting_id=meeting.id,
            speaker_label="Speaker 2",
            text="Thanks John, I agree with your points"
        )
        
        result = await processing_service.identify_speakers(meeting.id)
        
        assert result["success"] == True
        assert "speaker_mapping" in result
        assert "identified_speakers" in result
        assert len(result["identified_speakers"]) >= 2
    
    @pytest.mark.asyncio
    async def test_extract_meeting_metadata(self, processing_service, db_session):
        """Test meeting metadata extraction"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Metadata Extraction Meeting"
        )
        
        # Create transcripts
        transcript1 = TestDataFactory.create_transcript(
            db_session,
            meeting_id=meeting.id,
            text="Today we're discussing the Q1 budget and project timeline"
        )
        transcript2 = TestDataFactory.create_transcript(
            db_session,
            meeting_id=meeting.id,
            text="The deadline is March 31st and we need to allocate $50,000"
        )
        
        result = await processing_service.extract_meeting_metadata(meeting.id)
        
        assert result["success"] == True
        assert "metadata" in result
        assert "keywords" in result["metadata"]
        assert "topics" in result["metadata"]
        assert "sentiment" in result["metadata"]
        assert "duration" in result["metadata"]
        assert "word_count" in result["metadata"]
    
    @pytest.mark.asyncio
    async def test_validate_data_quality(self, processing_service, db_session):
        """Test data quality validation"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Data Quality Meeting"
        )
        
        # Create transcripts with varying quality
        transcript1 = TestDataFactory.create_transcript(
            db_session,
            meeting_id=meeting.id,
            text="This is a high-quality transcript with clear content",
            confidence=0.95
        )
        transcript2 = TestDataFactory.create_transcript(
            db_session,
            meeting_id=meeting.id,
            text="This is a low-quality transcript with unclear content",
            confidence=0.45
        )
        
        result = await processing_service.validate_data_quality(meeting.id)
        
        assert result["success"] == True
        assert "quality_score" in result
        assert "issues" in result
        assert "recommendations" in result
        assert "overall_quality" in result
        assert 0 <= result["quality_score"] <= 100
    
    @pytest.mark.asyncio
    async def test_process_meeting_data(self, processing_service, db_session):
        """Test complete meeting data processing"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Complete Processing Meeting"
        )
        
        # Create participants
        participant1 = TestDataFactory.create_participant(
            db_session,
            meeting_id=meeting.id,
            name="John Doe",
            email="john@example.com"
        )
        participant2 = TestDataFactory.create_participant(
            db_session,
            meeting_id=meeting.id,
            name="Jane Smith",
            email="jane@example.com"
        )
        
        # Create transcripts
        transcript1 = TestDataFactory.create_transcript(
            db_session,
            meeting_id=meeting.id,
            text="Today we're discussing the Q1 budget and project timeline",
            speaker_label="Speaker 1"
        )
        transcript2 = TestDataFactory.create_transcript(
            db_session,
            meeting_id=meeting.id,
            text="The deadline is March 31st and we need to allocate $50,000",
            speaker_label="Speaker 2"
        )
        
        result = await processing_service.process_meeting_data(meeting.id)
        
        assert result["success"] == True
        assert "processing_steps" in result
        assert "cleaned_transcript" in result
        assert "speaker_mapping" in result
        assert "metadata" in result
        assert "quality_score" in result
        assert len(result["processing_steps"]) >= 4  # Clean, identify, extract, validate
    
    @pytest.mark.asyncio
    async def test_clean_transcript_with_special_characters(self, processing_service):
        """Test transcript cleaning with special characters"""
        raw_transcript = """
        [00:00:15] Speaker 1: So, um, we need to discuss the project... (pause) ...and the budget.
        [00:00:25] Speaker 2: Yeah, absolutely! I think we should focus on the timeline.
        [00:00:35] Speaker 1: Right, right. So, uh, what do you think about the budget? (laughs)
        """
        
        result = await processing_service.clean_transcript(raw_transcript)
        
        assert result["success"] == True
        assert "cleaned_transcript" in result
        cleaned = result["cleaned_transcript"]
        
        # Check that special characters are handled
        assert "(pause)" not in cleaned
        assert "(laughs)" not in cleaned
        assert "..." not in cleaned
        
        # Check that content is preserved
        assert "discuss the project" in cleaned
        assert "focus on the timeline" in cleaned
        assert "what do you think about the budget" in cleaned
    
    @pytest.mark.asyncio
    async def test_get_processing_status(self, processing_service, db_session):
        """Test getting processing status"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Processing Status Meeting"
        )
        
        result = await processing_service.get_processing_status(meeting.id)
        
        assert result["success"] == True
        assert "status" in result
        assert "progress" in result
        assert "completed_steps" in result
        assert "total_steps" in result
        assert 0 <= result["progress"] <= 100
    
    @pytest.mark.asyncio
    async def test_retry_processing_step(self, processing_service, db_session):
        """Test retrying a processing step"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Retry Processing Meeting"
        )
        
        result = await processing_service.retry_processing_step(
            meeting.id,
            "clean_transcript"
        )
        
        assert result["success"] == True
        assert "step" in result
        assert "status" in result
        assert result["step"] == "clean_transcript"