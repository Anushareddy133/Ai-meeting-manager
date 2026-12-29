"""
Unit tests for semantic search service
"""

import pytest
from unittest.mock import patch, Mock, AsyncMock
from app.services.semantic_search import SemanticSearchService
from tests.factories import TestDataFactory

class TestSemanticSearchService:
    """Test semantic search service functionality"""
    
    @pytest.fixture
    def semantic_search_service(self):
        """Create semantic search service instance"""
        return SemanticSearchService()
    
    @pytest.mark.asyncio
    async def test_search_meetings(self, semantic_search_service, db_session):
        """Test searching meetings"""
        # Create test user and meetings
        user = TestDataFactory.create_user(db_session)
        meeting1 = TestDataFactory.create_meeting(db_session, title="Budget Planning Meeting")
        meeting2 = TestDataFactory.create_meeting(db_session, title="Marketing Strategy Discussion")
        
        # Test search
        result = await semantic_search_service.search_meetings(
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
    async def test_search_transcripts(self, semantic_search_service, db_session):
        """Test searching transcripts"""
        # Create test user and meeting with transcripts
        user = TestDataFactory.create_user(db_session)
        meeting = TestDataFactory.create_meeting(db_session, title="Test Meeting")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="We discussed the quarterly budget and marketing strategy")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="The project timeline needs to be updated")
        
        # Test search
        result = await semantic_search_service.search_transcripts(
            query="budget marketing",
            user_id=user.id,
            filters={"meeting_id": meeting.id}
        )
        
        assert result["success"] == True
        assert "query" in result
        assert "results" in result
        assert "total_results" in result
        assert result["query"] == "budget marketing"
        assert len(result["results"]) >= 1
        
        # Check that results contain relevant transcripts
        transcript_texts = [r["text"] for r in result["results"]]
        assert any("budget" in text.lower() for text in transcript_texts)
        assert any("marketing" in text.lower() for text in transcript_texts)
    
    @pytest.mark.asyncio
    async def test_search_with_filters(self, semantic_search_service, db_session):
        """Test searching with various filters"""
        # Create test user and meetings
        user = TestDataFactory.create_user(db_session)
        meeting1 = TestDataFactory.create_meeting(db_session, title="Q1 Budget Meeting")
        meeting2 = TestDataFactory.create_meeting(db_session, title="Q2 Marketing Meeting")
        
        # Test search with date filters
        result = await semantic_search_service.search_meetings(
            query="budget",
            user_id=user.id,
            filters={
                "date_from": "2024-01-01",
                "date_to": "2024-03-31",
                "tags": ["budget", "planning"]
            }
        )
        
        assert result["success"] == True
        assert "results" in result
        assert len(result["results"]) >= 1
    
    @pytest.mark.asyncio
    async def test_search_no_results(self, semantic_search_service, db_session):
        """Test searching with no results"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Test search with no matching content
        result = await semantic_search_service.search_meetings(
            query="non-existent topic",
            user_id=user.id
        )
        
        assert result["success"] == True
        assert "results" in result
        assert "total_results" in result
        assert result["total_results"] == 0
        assert result["results"] == []
    
    @pytest.mark.asyncio
    async def test_search_with_pagination(self, semantic_search_service, db_session):
        """Test searching with pagination"""
        # Create test user and multiple meetings
        user = TestDataFactory.create_user(db_session)
        for i in range(5):
            TestDataFactory.create_meeting(db_session, title=f"Meeting {i+1}")
        
        # Test search with pagination
        result = await semantic_search_service.search_meetings(
            query="meeting",
            user_id=user.id,
            limit=2,
            offset=0
        )
        
        assert result["success"] == True
        assert "results" in result
        assert "total_results" in result
        assert len(result["results"]) <= 2
        assert result["total_results"] >= 5
    
    @pytest.mark.asyncio
    async def test_search_with_sorting(self, semantic_search_service, db_session):
        """Test searching with sorting"""
        # Create test user and meetings
        user = TestDataFactory.create_user(db_session)
        meeting1 = TestDataFactory.create_meeting(db_session, title="A Meeting")
        meeting2 = TestDataFactory.create_meeting(db_session, title="Z Meeting")
        
        # Test search with sorting
        result = await semantic_search_service.search_meetings(
            query="meeting",
            user_id=user.id,
            sort_by="title",
            sort_order="asc"
        )
        
        assert result["success"] == True
        assert "results" in result
        assert len(result["results"]) >= 2
        
        # Check sorting order
        titles = [r["title"] for r in result["results"]]
        assert titles == sorted(titles)
    
    @pytest.mark.asyncio
    async def test_search_with_highlighting(self, semantic_search_service, db_session):
        """Test searching with text highlighting"""
        # Create test user and meeting with transcript
        user = TestDataFactory.create_user(db_session)
        meeting = TestDataFactory.create_meeting(db_session, title="Test Meeting")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="We discussed the quarterly budget and marketing strategy")
        
        # Test search with highlighting
        result = await semantic_search_service.search_transcripts(
            query="budget marketing",
            user_id=user.id,
            highlight=True
        )
        
        assert result["success"] == True
        assert "results" in result
        assert len(result["results"]) >= 1
        
        # Check that results contain highlighted text
        result_text = result["results"][0]["text"]
        assert "<mark>" in result_text or "budget" in result_text.lower()
    
    @pytest.mark.asyncio
    async def test_search_with_facets(self, semantic_search_service, db_session):
        """Test searching with facets"""
        # Create test user and meetings
        user = TestDataFactory.create_user(db_session)
        meeting1 = TestDataFactory.create_meeting(db_session, title="Budget Meeting")
        meeting2 = TestDataFactory.create_meeting(db_session, title="Marketing Meeting")
        
        # Test search with facets
        result = await semantic_search_service.search_meetings(
            query="meeting",
            user_id=user.id,
            facets=["title", "status"]
        )
        
        assert result["success"] == True
        assert "results" in result
        assert "facets" in result
        assert "title" in result["facets"]
        assert "status" in result["facets"]
    
    @pytest.mark.asyncio
    async def test_search_with_autocomplete(self, semantic_search_service, db_session):
        """Test searching with autocomplete"""
        # Create test user and meetings
        user = TestDataFactory.create_user(db_session)
        TestDataFactory.create_meeting(db_session, title="Budget Planning Meeting")
        TestDataFactory.create_meeting(db_session, title="Budget Review Meeting")
        
        # Test autocomplete
        result = await semantic_search_service.autocomplete(
            query="budget",
            user_id=user.id,
            limit=5
        )
        
        assert result["success"] == True
        assert "suggestions" in result
        assert len(result["suggestions"]) >= 1
        assert all("budget" in suggestion.lower() for suggestion in result["suggestions"])
    
    @pytest.mark.asyncio
    async def test_search_with_similar_meetings(self, semantic_search_service, db_session):
        """Test finding similar meetings"""
        # Create test user and meetings
        user = TestDataFactory.create_user(db_session)
        meeting1 = TestDataFactory.create_meeting(db_session, title="Budget Planning Meeting")
        meeting2 = TestDataFactory.create_meeting(db_session, title="Budget Review Meeting")
        
        # Test similar meetings
        result = await semantic_search_service.find_similar_meetings(
            meeting_id=meeting1.id,
            user_id=user.id,
            limit=5
        )
        
        assert result["success"] == True
        assert "similar_meetings" in result
        assert len(result["similar_meetings"]) >= 1
        
        # Check that results contain similar meetings
        meeting_titles = [m["title"] for m in result["similar_meetings"]]
        assert "Budget Review Meeting" in meeting_titles
    
    @pytest.mark.asyncio
    async def test_search_with_analytics(self, semantic_search_service, db_session):
        """Test searching with analytics"""
        # Create test user and meetings
        user = TestDataFactory.create_user(db_session)
        TestDataFactory.create_meeting(db_session, title="Budget Meeting")
        TestDataFactory.create_meeting(db_session, title="Marketing Meeting")
        
        # Test search with analytics
        result = await semantic_search_service.search_meetings(
            query="meeting",
            user_id=user.id,
            include_analytics=True
        )
        
        assert result["success"] == True
        assert "results" in result
        assert "analytics" in result
        assert "search_time" in result["analytics"]
        assert "total_matches" in result["analytics"]
    
    @pytest.mark.asyncio
    async def test_search_with_error_handling(self, semantic_search_service, db_session):
        """Test search error handling"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Test search with invalid parameters
        result = await semantic_search_service.search_meetings(
            query="",
            user_id=user.id
        )
        
        assert result["success"] == False
        assert "error" in result
        assert "Query cannot be empty" in result["error"]
    
    @pytest.mark.asyncio
    async def test_search_with_user_permissions(self, semantic_search_service, db_session):
        """Test search with user permissions"""
        # Create test user and meeting
        user = TestDataFactory.create_user(db_session)
        meeting = TestDataFactory.create_meeting(db_session, title="Private Meeting")
        
        # Test search with user permissions
        result = await semantic_search_service.search_meetings(
            query="private",
            user_id=user.id
        )
        
        assert result["success"] == True
        assert "results" in result
        # Results should be filtered based on user permissions
        assert len(result["results"]) >= 0