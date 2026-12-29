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
    def data_processing_service(self):
        """Create data processing service instance"""
        return DataProcessingService()
    
    @pytest.mark.asyncio
    async def test_clean_transcript(self, data_processing_service):
        """Test cleaning transcript text"""
        # Test with messy transcript
        messy_transcript = "  Hello,   world!  \n\n  This is a test.  \n\n  "
        
        result = await data_processing_service.clean_transcript(messy_transcript)
        
        assert result["success"] == True
        assert "cleaned_text" in result
        assert result["cleaned_text"] == "Hello, world! This is a test."
    
    @pytest.mark.asyncio
    async def test_identify_speakers(self, data_processing_service, db_session):
        """Test identifying speakers in transcript"""
        # Create test meeting with transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="John: Hello, this is John speaking")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="Sarah: Hi John, this is Sarah")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="John: Thanks Sarah, let's continue")
        
        # Test speaker identification
        result = await data_processing_service.identify_speakers(meeting.id)
        
        assert result["success"] == True
        assert "speakers" in result
        assert "speaker_mapping" in result
        assert len(result["speakers"]) >= 2
        assert "John" in result["speakers"]
        assert "Sarah" in result["speakers"]
    
    @pytest.mark.asyncio
    async def test_extract_meeting_metadata(self, data_processing_service, db_session):
        """Test extracting meeting metadata"""
        # Create test meeting with transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="We discussed the quarterly budget and marketing strategy")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="The meeting started at 10 AM and ended at 11 AM")
        
        # Test metadata extraction
        result = await data_processing_service.extract_meeting_metadata(meeting.id)
        
        assert result["success"] == True
        assert "metadata" in result
        assert "topics" in result["metadata"]
        assert "keywords" in result["metadata"]
        assert "duration" in result["metadata"]
        assert "budget" in result["metadata"]["topics"]
        assert "marketing" in result["metadata"]["topics"]
    
    @pytest.mark.asyncio
    async def test_process_meeting_data(self, data_processing_service, db_session):
        """Test processing complete meeting data"""
        # Create test meeting with transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="Hello everyone, welcome to our meeting")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="Today we'll discuss the project timeline")
        
        # Test complete processing
        result = await data_processing_service.process_meeting_data(meeting.id)
        
        assert result["success"] == True
        assert "cleaned_transcripts" in result
        assert "speakers" in result
        assert "metadata" in result
        assert "processing_time" in result
    
    @pytest.mark.asyncio
    async def test_validate_data_quality(self, data_processing_service, db_session):
        """Test validating data quality"""
        # Create test meeting with transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="Clear and well-formed transcript")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="Another clear segment")
        
        # Test data quality validation
        result = await data_processing_service.validate_data_quality(meeting.id)
        
        assert result["success"] == True
        assert "quality_score" in result
        assert "issues" in result
        assert "recommendations" in result
        assert result["quality_score"] >= 0.0
        assert result["quality_score"] <= 1.0
    
    @pytest.mark.asyncio
    async def test_clean_transcript_empty_text(self, data_processing_service):
        """Test cleaning empty transcript"""
        # Test with empty text
        result = await data_processing_service.clean_transcript("")
        
        assert result["success"] == True
        assert result["cleaned_text"] == ""
    
    @pytest.mark.asyncio
    async def test_clean_transcript_whitespace_only(self, data_processing_service):
        """Test cleaning whitespace-only transcript"""
        # Test with whitespace only
        result = await data_processing_service.clean_transcript("   \n\n   \t   ")
        
        assert result["success"] == True
        assert result["cleaned_text"] == ""
    
    @pytest.mark.asyncio
    async def test_identify_speakers_no_transcripts(self, data_processing_service, db_session):
        """Test identifying speakers with no transcripts"""
        # Create test meeting without transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Test speaker identification
        result = await data_processing_service.identify_speakers(meeting.id)
        
        assert result["success"] == False
        assert "error" in result
        assert "No transcripts found" in result["error"]
    
    @pytest.mark.asyncio
    async def test_extract_metadata_no_transcripts(self, data_processing_service, db_session):
        """Test extracting metadata with no transcripts"""
        # Create test meeting without transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Test metadata extraction
        result = await data_processing_service.extract_meeting_metadata(meeting.id)
        
        assert result["success"] == False
        assert "error" in result
        assert "No transcripts found" in result["error"]
    
    @pytest.mark.asyncio
    async def test_validate_data_quality_no_transcripts(self, data_processing_service, db_session):
        """Test validating data quality with no transcripts"""
        # Create test meeting without transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Test data quality validation
        result = await data_processing_service.validate_data_quality(meeting.id)
        
        assert result["success"] == False
        assert "error" in result
        assert "No transcripts found" in result["error"]
    
    @pytest.mark.asyncio
    async def test_process_meeting_data_no_transcripts(self, data_processing_service, db_session):
        """Test processing meeting data with no transcripts"""
        # Create test meeting without transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Test complete processing
        result = await data_processing_service.process_meeting_data(meeting.id)
        
        assert result["success"] == False
        assert "error" in result
        assert "No transcripts found" in result["error"]
    
    @pytest.mark.asyncio
    async def test_clean_transcript_special_characters(self, data_processing_service):
        """Test cleaning transcript with special characters"""
        # Test with special characters
        messy_transcript = "Hello! @#$%^&*()_+ world...  \n\n  This is a test!!!  "
        
        result = await data_processing_service.clean_transcript(messy_transcript)
        
        assert result["success"] == True
        assert "cleaned_text" in result
        # Should preserve meaningful punctuation but clean up excessive whitespace
        assert "Hello!" in result["cleaned_text"]
        assert "world." in result["cleaned_text"]  # Multiple dots get normalized to single dot
        assert "test!!!" in result["cleaned_text"]
    
    @pytest.mark.asyncio
    async def test_identify_speakers_multiple_mentions(self, data_processing_service, db_session):
        """Test identifying speakers with multiple mentions"""
        # Create test meeting with transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="John: Hello everyone")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="Sarah: Hi John, how are you?")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="John: I'm doing well, thanks")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="Sarah: Great to hear")
        
        # Test speaker identification
        result = await data_processing_service.identify_speakers(meeting.id)
        
        assert result["success"] == True
        assert "speakers" in result
        assert "speaker_mapping" in result
        assert len(result["speakers"]) >= 2
        assert "John" in result["speakers"]
        assert "Sarah" in result["speakers"]
    
    @pytest.mark.asyncio
    async def test_extract_metadata_complex_content(self, data_processing_service, db_session):
        """Test extracting metadata from complex content"""
        # Create test meeting with transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="We discussed the Q1 2024 budget allocation of $500,000 for marketing initiatives")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="The meeting started at 9:00 AM and we covered topics like ROI, KPIs, and customer acquisition")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="Next steps include finalizing the proposal by Friday and presenting to the board next week")
        
        # Test metadata extraction
        result = await data_processing_service.extract_meeting_metadata(meeting.id)
        
        assert result["success"] == True
        assert "metadata" in result
        assert "topics" in result["metadata"]
        assert "keywords" in result["metadata"]
        assert "duration" in result["metadata"]
        assert "budget" in result["metadata"]["topics"]
        assert "marketing" in result["metadata"]["topics"]
        assert "ROI" in result["metadata"]["keywords"]
        assert "KPIs" in result["metadata"]["keywords"]