"""
Unit tests for AI services
"""

import pytest
from unittest.mock import patch, Mock, mock_open, AsyncMock
from app.services.ai_services import AIServices
from tests.factories import TestDataFactory

class TestAIServices:
    """Test AI services functionality"""
    
    @pytest.fixture
    def ai_services(self):
        """Create AI services instance"""
        return AIServices()
    
    @pytest.mark.asyncio
    async def test_transcribe_audio(self, ai_services, db_session):
        """Test transcribing audio"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Mock OpenAI client and file opening
        with patch.object(ai_services, 'openai_client') as mock_client, \
             patch('builtins.open', mock_open(read_data=b"fake audio data")):
            mock_response = Mock()
            mock_response.segments = [
                {
                    'start': 0.0,
                    'end': 5.0,
                    'text': 'Hello world',
                    'speaker': 'Speaker_1',
                    'avg_logprob': -0.5
                },
                {
                    'start': 5.0,
                    'end': 10.0,
                    'text': 'How are you?',
                    'speaker': 'Speaker_2',
                    'avg_logprob': -0.3
                }
            ]
            mock_client.audio.transcriptions.create.return_value = mock_response
            
            # Test transcription
            result = await ai_services.transcribe_audio(
                file_path="/test/audio.mp3",
                meeting_id=meeting.id
            )
            
            assert result["success"] == True
            assert result["meeting_id"] == meeting.id
            assert result["total_segments"] == 2
            
            # Check that transcripts were saved to database
            from app.models.transcript import Transcript
            transcripts = db_session.query(Transcript).filter(
                Transcript.meeting_id == meeting.id
            ).all()
            assert len(transcripts) == 2
            assert transcripts[0].text == "Hello world"
            assert transcripts[1].text == "How are you?"
    
    @pytest.mark.asyncio
    async def test_generate_summary(self, ai_services, db_session):
        """Test generating meeting summary"""
        # Create test meeting with transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="First transcript segment")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="Second transcript segment")
        
        # Mock OpenAI client
        with patch.object(ai_services, 'openai_client') as mock_client:
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = "This is a test summary of the meeting."
            mock_client.chat.completions.create.return_value = mock_response
            
            # Test summary generation
            result = await ai_services.generate_summary(meeting.id, "short")
            
            assert result["success"] == True
            assert "summary" in result
            assert result["summary"] == "This is a test summary of the meeting."
            
            # Check that summary was saved to database
            from app.models.summary import Summary
            summary = db_session.query(Summary).filter(
                Summary.meeting_id == meeting.id
            ).first()
            assert summary is not None
            assert summary.summary_text == "This is a test summary of the meeting."
            assert summary.summary_type == "short"
    
    @pytest.mark.asyncio
    async def test_extract_action_items(self, ai_services, db_session):
        """Test extracting action items"""
        # Create test meeting with transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="We need to complete the project by Friday")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="ACTION: Review the code changes")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="ACTION: Update the documentation")
        
        # Mock OpenAI client
        with patch.object(ai_services, 'openai_client') as mock_client:
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = "ACTION: Review the code changes\nACTION: Update the documentation"
            mock_client.chat.completions.create.return_value = mock_response
            
            # Test action item extraction
            result = await ai_services.extract_action_items(meeting.id)
            
            assert result["success"] == True
            assert "action_items" in result
            assert "total_items" in result
            assert len(result["action_items"]) == 2
            assert "Review the code changes" in result["action_items"]
            assert "Update the documentation" in result["action_items"]
    
    @pytest.mark.asyncio
    async def test_generate_automatic_tags(self, ai_services, db_session):
        """Test generating automatic tags"""
        # Create test meeting with transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="We discussed the quarterly budget and marketing strategy")
        
        # Mock OpenAI client
        with patch.object(ai_services, 'openai_client') as mock_client:
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = "budget, marketing, quarterly, strategy, planning"
            mock_client.chat.completions.create.return_value = mock_response
            
            # Test tag generation
            result = await ai_services.generate_automatic_tags(meeting.id)
            
            assert result["success"] == True
            assert "tags" in result
            assert "total_tags" in result
            assert len(result["tags"]) == 5
            assert "budget" in result["tags"]
            assert "marketing" in result["tags"]
            
            # Check that tags were saved to database
            from app.models.tag import Tag
            tags = db_session.query(Tag).filter(
                Tag.meeting_id == meeting.id
            ).all()
            assert len(tags) == 5
            assert all(tag.is_ai_generated for tag in tags)
    
    @pytest.mark.asyncio
    async def test_semantic_search(self, ai_services, db_session):
        """Test semantic search"""
        # Create test user and meetings
        user = TestDataFactory.create_user(db_session)
        meeting1 = TestDataFactory.create_meeting(db_session, title="Budget Planning Meeting", client_id=user.client_id)
        meeting2 = TestDataFactory.create_meeting(db_session, title="Marketing Strategy Discussion", client_id=user.client_id)
        
        # Test semantic search
        result = await ai_services.semantic_search(
            query="budget planning",
            user_id=user.id,
            filters={"date_from": "2024-01-01", "date_to": "2024-12-31"}
        )
        
        assert result["success"] == True
        assert "query" in result
        assert "results" in result
        assert "total_results" in result
        assert result["query"] == "budget planning"
        assert len(result["results"]) >= 1
        
        # Check that results contain relevant meetings
        meeting_titles = [r["title"] for r in result["results"]]
        assert "Budget Planning Meeting" in meeting_titles
    
    @pytest.mark.asyncio
    async def test_generate_embedding(self, ai_services):
        """Test generating text embedding"""
        # Test embedding generation
        result = await ai_services.generate_embedding("This is a test text for embedding")
        
        assert result["success"] == True
        assert "embedding" in result
        assert "dimension" in result
        assert len(result["embedding"]) == 1536  # OpenAI ada-002 dimension
        assert result["dimension"] == 1536
    
    @pytest.mark.asyncio
    async def test_generate_text_completion(self, ai_services):
        """Test generating text completion"""
        # Test text completion
        result = await ai_services.generate_text_completion("Complete this sentence: The meeting was")
        
        assert result["success"] == True
        assert "text" in result
        assert isinstance(result["text"], str)
        assert len(result["text"]) > 0
    
    @pytest.mark.asyncio
    async def test_transcribe_audio_no_file(self, ai_services, db_session):
        """Test transcribing audio with non-existent file"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Test with non-existent file
        result = await ai_services.transcribe_audio(
            file_path="/non/existent/file.mp3",
            meeting_id=meeting.id
        )
        
        assert result["success"] == False
        assert "error" in result
    
    @pytest.mark.asyncio
    async def test_generate_summary_no_transcripts(self, ai_services, db_session):
        """Test generating summary with no transcripts"""
        # Create test meeting without transcripts
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Test summary generation
        result = await ai_services.generate_summary(meeting.id, "short")
        
        assert result["success"] == False
        assert "error" in result
        assert "No transcripts found" in result["error"]
    
    @pytest.mark.asyncio
    async def test_semantic_search_no_meetings(self, ai_services, db_session):
        """Test semantic search with no meetings"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Test semantic search
        result = await ai_services.semantic_search(
            query="non-existent topic",
            user_id=user.id
        )
        
        assert result["success"] == True
        assert result["total_results"] == 0
        assert result["results"] == []
    
    @pytest.mark.asyncio
    async def test_openai_api_error_handling(self, ai_services, db_session):
        """Test OpenAI API error handling"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Mock OpenAI client to raise an error
        with patch.object(ai_services, 'openai_client') as mock_client:
            mock_client.audio.transcriptions.create.side_effect = Exception("OpenAI API Error")
            
            # Test transcription with API error
            result = await ai_services.transcribe_audio(
                file_path="/test/audio.mp3",
                meeting_id=meeting.id
            )
            
            assert result["success"] == False
            assert "error" in result
            assert "OpenAI API Error" in result["error"]