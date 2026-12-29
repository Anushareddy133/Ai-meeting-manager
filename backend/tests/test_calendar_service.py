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
    async def test_sync_google_calendar(self, calendar_service, db_session):
        """Test syncing with Google Calendar"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        # Mock Google Calendar API
        with patch('app.services.calendar.build') as mock_build:
            mock_service = Mock()
            mock_build.return_value = mock_service
            
            # Mock calendar list
            mock_service.calendarList().list().execute.return_value = {
                'items': [
                    {
                        'id': 'primary',
                        'summary': 'Primary Calendar',
                        'accessRole': 'owner'
                    }
                ]
            }
            
            # Mock events list
            mock_service.events().list().execute.return_value = {
                'items': [
                    {
                        'id': 'event1',
                        'summary': 'Google Calendar Event 1',
                        'start': {'dateTime': '2024-01-01T10:00:00Z'},
                        'end': {'dateTime': '2024-01-01T11:00:00Z'},
                        'description': 'Event from Google Calendar'
                    }
                ]
            }
            
            result = await calendar_service.sync_google_calendar(test_user.id)
            
            assert result["success"] == True
            assert "synced_events" in result
            assert "calendars" in result
            assert result["synced_events"] >= 1
    
    @pytest.mark.asyncio
    async def test_sync_outlook_calendar(self, calendar_service, db_session):
        """Test syncing with Outlook Calendar"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        # Mock Outlook Calendar API
        with patch('app.services.calendar.requests.get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = {
                'value': [
                    {
                        'id': 'event1',
                        'subject': 'Outlook Calendar Event 1',
                        'start': {'dateTime': '2024-01-01T10:00:00Z'},
                        'end': {'dateTime': '2024-01-01T11:00:00Z'},
                        'body': {'content': 'Event from Outlook Calendar'}
                    }
                ]
            }
            mock_response.status_code = 200
            mock_get.return_value = mock_response
            
            result = await calendar_service.sync_outlook_calendar(test_user.id)
            
            assert result["success"] == True
            assert "synced_events" in result
            assert "calendars" in result
            assert result["synced_events"] >= 1
    
    @pytest.mark.asyncio
    async def test_create_meeting_event(self, calendar_service, db_session):
        """Test creating a meeting event in external calendar"""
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
            title="Test Meeting Event"
        )
        
        # Mock Google Calendar API
        with patch('app.services.calendar.build') as mock_build:
            mock_service = Mock()
            mock_build.return_value = mock_service
            
            # Mock event creation
            mock_service.events().insert().execute.return_value = {
                'id': 'created_event_id',
                'htmlLink': 'https://calendar.google.com/event/created_event_id'
            }
            
            result = await calendar_service.create_meeting_event(
                meeting.id,
                "google",
                test_user.id
            )
            
            assert result["success"] == True
            assert "event_id" in result
            assert "calendar_link" in result
            assert result["event_id"] == "created_event_id"
    
    @pytest.mark.asyncio
    async def test_create_meeting_event_outlook(self, calendar_service, db_session):
        """Test creating a meeting event in Outlook calendar"""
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
            title="Test Outlook Meeting Event"
        )
        
        # Mock Outlook Calendar API
        with patch('app.services.calendar.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.json.return_value = {
                'id': 'outlook_event_id',
                'webLink': 'https://outlook.live.com/calendar/event/outlook_event_id'
            }
            mock_response.status_code = 201
            mock_post.return_value = mock_response
            
            result = await calendar_service.create_meeting_event(
                meeting.id,
                "outlook",
                test_user.id
            )
            
            assert result["success"] == True
            assert "event_id" in result
            assert "calendar_link" in result
            assert result["event_id"] == "outlook_event_id"
    
    @pytest.mark.asyncio
    async def test_update_meeting_event(self, calendar_service, db_session):
        """Test updating a meeting event in external calendar"""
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
            title="Updated Meeting Event"
        )
        
        # Mock Google Calendar API
        with patch('app.services.calendar.build') as mock_build:
            mock_service = Mock()
            mock_build.return_value = mock_service
            
            # Mock event update
            mock_service.events().update().execute.return_value = {
                'id': 'updated_event_id',
                'htmlLink': 'https://calendar.google.com/event/updated_event_id'
            }
            
            result = await calendar_service.update_meeting_event(
                meeting.id,
                "google",
                test_user.id,
                external_event_id="existing_event_id"
            )
            
            assert result["success"] == True
            assert "event_id" in result
            assert "calendar_link" in result
            assert result["event_id"] == "updated_event_id"
    
    @pytest.mark.asyncio
    async def test_delete_meeting_event(self, calendar_service, db_session):
        """Test deleting a meeting event from external calendar"""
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
            title="Deleted Meeting Event"
        )
        
        # Mock Google Calendar API
        with patch('app.services.calendar.build') as mock_build:
            mock_service = Mock()
            mock_build.return_value = mock_service
            
            # Mock event deletion
            mock_service.events().delete().execute.return_value = None
            
            result = await calendar_service.delete_meeting_event(
                meeting.id,
                "google",
                test_user.id,
                external_event_id="existing_event_id"
            )
            
            assert result["success"] == True
            assert "message" in result
            assert "deleted" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_send_meeting_reminder(self, calendar_service, db_session):
        """Test sending meeting reminder"""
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
            title="Meeting with Reminder"
        )
        
        # Mock notification service
        with patch('app.services.calendar.notification_service.send_notification') as mock_send:
            mock_send.return_value = {"success": True}
            
            result = await calendar_service.send_meeting_reminder(
                meeting.id,
                test_user.id,
                reminder_type="email"
            )
            
            assert result["success"] == True
            assert "message" in result
            assert "reminder" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_get_calendar_events(self, calendar_service, db_session):
        """Test getting calendar events"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        # Create meetings
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Calendar Event 1"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Calendar Event 2"
        )
        
        result = await calendar_service.get_calendar_events(
            test_user.id,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "events" in result
        assert len(result["events"]) >= 2
    
    @pytest.mark.asyncio
    async def test_get_calendar_availability(self, calendar_service, db_session):
        """Test getting calendar availability"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        # Create meetings
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Existing Meeting"
        )
        
        result = await calendar_service.get_calendar_availability(
            test_user.id,
            start_date="2024-01-01",
            end_date="2024-01-31"
        )
        
        assert result["success"] == True
        assert "availability" in result
        assert "busy_times" in result
        assert "free_times" in result
    
    @pytest.mark.asyncio
    async def test_suggest_meeting_times(self, calendar_service, db_session):
        """Test suggesting meeting times"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        result = await calendar_service.suggest_meeting_times(
            test_user.id,
            duration_minutes=60,
            start_date="2024-01-01",
            end_date="2024-01-07"
        )
        
        assert result["success"] == True
        assert "suggested_times" in result
        assert isinstance(result["suggested_times"], list)
        assert len(result["suggested_times"]) > 0
    
    @pytest.mark.asyncio
    async def test_get_calendar_integrations(self, calendar_service, db_session):
        """Test getting calendar integrations"""
        # Create test user
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        result = await calendar_service.get_calendar_integrations(test_user.id)
        
        assert result["success"] == True
        assert "integrations" in result
        assert isinstance(result["integrations"], list)
        assert len(result["integrations"]) >= 2  # Google and Outlook
    
    @pytest.mark.asyncio
    async def test_connect_calendar_provider(self, calendar_service, db_session):
        """Test connecting calendar provider"""
        # Create test user
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        result = await calendar_service.connect_calendar_provider(
            test_user.id,
            "google",
            {"access_token": "test_token", "refresh_token": "test_refresh"}
        )
        
        assert result["success"] == True
        assert "message" in result
        assert "connected" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_disconnect_calendar_provider(self, calendar_service, db_session):
        """Test disconnecting calendar provider"""
        # Create test user
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        result = await calendar_service.disconnect_calendar_provider(
            test_user.id,
            "google"
        )
        
        assert result["success"] == True
        assert "message" in result
        assert "disconnected" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_sync_all_calendars(self, calendar_service, db_session):
        """Test syncing all connected calendars"""
        # Create test user
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        # Mock both Google and Outlook sync
        with patch.object(calendar_service, 'sync_google_calendar') as mock_google:
            with patch.object(calendar_service, 'sync_outlook_calendar') as mock_outlook:
                mock_google.return_value = {"success": True, "synced_events": 2}
                mock_outlook.return_value = {"success": True, "synced_events": 1}
                
                result = await calendar_service.sync_all_calendars(test_user.id)
                
                assert result["success"] == True
                assert "total_synced_events" in result
                assert "sync_results" in result
                assert result["total_synced_events"] >= 3
    
    @pytest.mark.asyncio
    async def test_get_calendar_analytics(self, calendar_service, db_session):
        """Test getting calendar analytics"""
        # Create test user
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        # Create meetings
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Analytics Meeting 1"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Analytics Meeting 2"
        )
        
        result = await calendar_service.get_calendar_analytics(
            test_user.id,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "analytics" in result
        assert "total_meetings" in result["analytics"]
        assert "meetings_by_status" in result["analytics"]
        assert "meetings_by_month" in result["analytics"]
        assert result["analytics"]["total_meetings"] >= 2