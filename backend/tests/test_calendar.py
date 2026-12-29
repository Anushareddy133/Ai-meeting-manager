"""
Unit tests for calendar service
"""

import pytest
from unittest.mock import patch, Mock, AsyncMock
from app.services.calendar import CalendarService
from tests.factories import TestDataFactory

class TestCalendarService:
    """Test calendar service functionality"""
    
    @pytest.fixture
    def calendar_service(self):
        """Create calendar service instance"""
        return CalendarService()
    
    @pytest.mark.asyncio
    async def test_create_google_calendar_event(self, calendar_service, db_session):
        """Test creating Google Calendar event"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Mock Google Calendar API
        with patch('app.services.calendar.build') as mock_build:
            mock_service = Mock()
            mock_build.return_value = mock_service
            
            # Mock event creation
            mock_event = {
                'id': 'google-event-id',
                'htmlLink': 'https://calendar.google.com/event/test',
                'status': 'confirmed'
            }
            mock_service.events.return_value.insert.return_value.execute.return_value = mock_event
            
            # Test event creation
            result = await calendar_service.create_google_calendar_event(
                meeting_id=meeting.id,
                access_token="test-access-token"
            )
            
            assert result["success"] == True
            assert "event_id" in result
            assert "event_url" in result
            assert result["event_id"] == "google-event-id"
            assert result["event_url"] == "https://calendar.google.com/event/test"
    
    @pytest.mark.asyncio
    async def test_create_outlook_calendar_event(self, calendar_service, db_session):
        """Test creating Outlook Calendar event"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Mock Outlook Calendar API
        with patch('app.services.calendar.aiohttp.ClientSession.post') as mock_post:
            mock_response = Mock()
            mock_response.status = 201
            mock_response.json = AsyncMock(return_value={
                'id': 'outlook-event-id',
                'webLink': 'https://outlook.live.com/calendar/test'
            })
            mock_post.return_value.__aenter__.return_value = mock_response
            
            # Test event creation
            result = await calendar_service.create_outlook_calendar_event(
                meeting_id=meeting.id,
                access_token="test-access-token"
            )
            
            assert result["success"] == True
            assert "event_id" in result
            assert "event_url" in result
            assert result["event_id"] == "outlook-event-id"
            assert result["event_url"] == "https://outlook.live.com/calendar/test"
    
    @pytest.mark.asyncio
    async def test_update_google_calendar_event(self, calendar_service, db_session):
        """Test updating Google Calendar event"""
        # Create test meeting with Google event ID
        meeting = TestDataFactory.create_meeting(db_session)
        meeting.google_event_id = "google-event-id"
        db_session.commit()
        
        # Mock Google Calendar API
        with patch('app.services.calendar.build') as mock_build:
            mock_service = Mock()
            mock_build.return_value = mock_service
            
            # Mock event update
            mock_event = {
                'id': 'google-event-id',
                'htmlLink': 'https://calendar.google.com/event/updated',
                'status': 'confirmed'
            }
            mock_service.events.return_value.update.return_value.execute.return_value = mock_event
            
            # Test event update
            result = await calendar_service.update_google_calendar_event(
                meeting_id=meeting.id,
                access_token="test-access-token"
            )
            
            assert result["success"] == True
            assert "event_id" in result
            assert result["event_id"] == "google-event-id"
    
    @pytest.mark.asyncio
    async def test_update_outlook_calendar_event(self, calendar_service, db_session):
        """Test updating Outlook Calendar event"""
        # Create test meeting with Outlook event ID
        meeting = TestDataFactory.create_meeting(db_session)
        meeting.outlook_event_id = "outlook-event-id"
        db_session.commit()
        
        # Mock Outlook Calendar API
        with patch('app.services.calendar.aiohttp.ClientSession.patch') as mock_patch:
            mock_response = Mock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={
                'id': 'outlook-event-id',
                'webLink': 'https://outlook.live.com/calendar/updated'
            })
            mock_patch.return_value.__aenter__.return_value = mock_response
            
            # Test event update
            result = await calendar_service.update_outlook_calendar_event(
                meeting_id=meeting.id,
                access_token="test-access-token"
            )
            
            assert result["success"] == True
            assert "event_id" in result
            assert result["event_id"] == "outlook-event-id"
    
    @pytest.mark.asyncio
    async def test_delete_google_calendar_event(self, calendar_service, db_session):
        """Test deleting Google Calendar event"""
        # Create test meeting with Google event ID
        meeting = TestDataFactory.create_meeting(db_session)
        meeting.google_event_id = "google-event-id"
        db_session.commit()
        
        # Mock Google Calendar API
        with patch('app.services.calendar.build') as mock_build:
            mock_service = Mock()
            mock_build.return_value = mock_service
            
            # Mock event deletion
            mock_service.events.return_value.delete.return_value.execute.return_value = {}
            
            # Test event deletion
            result = await calendar_service.delete_google_calendar_event(
                meeting_id=meeting.id,
                access_token="test-access-token"
            )
            
            assert result["success"] == True
            assert "deleted" in result
            assert result["deleted"] == True
    
    @pytest.mark.asyncio
    async def test_delete_outlook_calendar_event(self, calendar_service, db_session):
        """Test deleting Outlook Calendar event"""
        # Create test meeting with Outlook event ID
        meeting = TestDataFactory.create_meeting(db_session)
        meeting.outlook_event_id = "outlook-event-id"
        db_session.commit()
        
        # Mock Outlook Calendar API
        with patch('app.services.calendar.aiohttp.ClientSession.delete') as mock_delete:
            mock_response = Mock()
            mock_response.status = 204
            mock_delete.return_value.__aenter__.return_value = mock_response
            
            # Test event deletion
            result = await calendar_service.delete_outlook_calendar_event(
                meeting_id=meeting.id,
                access_token="test-access-token"
            )
            
            assert result["success"] == True
            assert "deleted" in result
            assert result["deleted"] == True
    
    @pytest.mark.asyncio
    async def test_sync_meeting_to_calendar(self, calendar_service, db_session):
        """Test syncing meeting to calendar"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Mock calendar creation
        with patch.object(calendar_service, 'create_google_calendar_event') as mock_create:
            mock_create.return_value = {
                "success": True,
                "event_id": "google-event-id",
                "event_url": "https://calendar.google.com/event/test"
            }
            
            # Test sync
            result = await calendar_service.sync_meeting_to_calendar(
                meeting_id=meeting.id,
                calendar_type="google",
                access_token="test-access-token"
            )
            
            assert result["success"] == True
            assert "event_id" in result
            assert "event_url" in result
            mock_create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_calendar_events(self, calendar_service, db_session):
        """Test getting calendar events"""
        # Create test meeting with Google event ID
        meeting = TestDataFactory.create_meeting(db_session)
        meeting.google_event_id = "google-event-id"
        db_session.commit()
        
        # Mock Google Calendar API
        with patch('app.services.calendar.build') as mock_build:
            mock_service = Mock()
            mock_build.return_value = mock_service
            
            # Mock events list
            mock_events = {
                'items': [
                    {
                        'id': 'google-event-id',
                        'summary': 'Test Meeting',
                        'start': {'dateTime': '2024-01-01T10:00:00Z'},
                        'end': {'dateTime': '2024-01-01T11:00:00Z'}
                    }
                ]
            }
            mock_service.events.return_value.list.return_value.execute.return_value = mock_events
            
            # Test getting events
            result = await calendar_service.get_calendar_events(
                calendar_type="google",
                access_token="test-access-token",
                start_date="2024-01-01",
                end_date="2024-01-02"
            )
            
            assert result["success"] == True
            assert "events" in result
            assert len(result["events"]) == 1
            assert result["events"][0]["id"] == "google-event-id"
    
    @pytest.mark.asyncio
    async def test_handle_calendar_webhook(self, calendar_service, db_session):
        """Test handling calendar webhook"""
        # Create test meeting with Google event ID
        meeting = TestDataFactory.create_meeting(db_session)
        meeting.google_event_id = "google-event-id"
        db_session.commit()
        
        # Mock webhook data
        webhook_data = {
            "id": "google-event-id",
            "status": "cancelled",
            "start": {"dateTime": "2024-01-01T10:00:00Z"},
            "end": {"dateTime": "2024-01-01T11:00:00Z"}
        }
        
        # Test webhook handling
        result = await calendar_service.handle_calendar_webhook(
            calendar_type="google",
            webhook_data=webhook_data
        )
        
        assert result["success"] == True
        assert "meeting_id" in result
        assert result["meeting_id"] == meeting.id
    
    @pytest.mark.asyncio
    async def test_create_calendar_event_no_meeting(self, calendar_service, db_session):
        """Test creating calendar event for non-existent meeting"""
        # Test with non-existent meeting
        result = await calendar_service.create_google_calendar_event(
            meeting_id="non-existent-id",
            access_token="test-access-token"
        )
        
        assert result["success"] == False
        assert "error" in result
        assert "Meeting not found" in result["error"]
    
    @pytest.mark.asyncio
    async def test_calendar_api_error_handling(self, calendar_service, db_session):
        """Test calendar API error handling"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Mock Google Calendar API to raise error
        with patch('app.services.calendar.build') as mock_build:
            mock_service = Mock()
            mock_build.return_value = mock_service
            mock_service.events.return_value.insert.return_value.execute.side_effect = Exception("API Error")
            
            # Test event creation with error
            result = await calendar_service.create_google_calendar_event(
                meeting_id=meeting.id,
                access_token="test-access-token"
            )
            
            assert result["success"] == False
            assert "error" in result
            assert "API Error" in result["error"]
    
    @pytest.mark.asyncio
    async def test_unsupported_calendar_type(self, calendar_service, db_session):
        """Test unsupported calendar type"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session)
        
        # Test unsupported calendar type
        result = await calendar_service.sync_meeting_to_calendar(
            meeting_id=meeting.id,
            calendar_type="unsupported",
            access_token="test-access-token"
        )
        
        assert result["success"] == False
        assert "error" in result
        assert "Unsupported calendar type" in result["error"]
