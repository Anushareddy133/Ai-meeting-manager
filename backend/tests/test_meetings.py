"""
Unit tests for meeting service
"""

import pytest
from datetime import datetime, timedelta
from app.services.meeting import MeetingService
from app.models.meeting import Meeting
from app.models.user import User
from app.models.client import Client
from app.models.department import Department
from app.types.schemas import MeetingCreate, MeetingUpdate
from tests.factories import TestDataFactory

class TestMeetingService:
    """Test meeting service functionality"""
    
    @pytest.mark.asyncio
    async def test_create_meeting(self, db_session):
        """Test creating a meeting"""
        client = TestDataFactory.create_client(db_session)
        department = TestDataFactory.create_department(db_session)
        organizer = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            department_id=department.id,
            role="organizer"
        )

        meeting_data = MeetingCreate(
            title="Test Meeting",
            description="A meeting for testing purposes",
            organizer_id=organizer.id,
            client_id=client.id,
            department_id=department.id,
            start_time=datetime.utcnow(),
            end_time=datetime.utcnow() + timedelta(hours=1),
            platform_link="http://test.meeting.link"
        )
        
        meeting = await MeetingService.create_meeting(db_session, meeting_data)
        
        assert meeting is not None
        assert meeting.title == "Test Meeting"
        assert meeting.organizer_id == organizer.id
        assert meeting.client_id == client.id
        assert meeting.department_id == department.id
        assert meeting.status == "scheduled"
    
    @pytest.mark.asyncio
    async def test_get_meetings_with_filters(self, db_session):
        """Test getting meetings with filters"""
        client1 = TestDataFactory.create_client(db_session)
        client2 = TestDataFactory.create_client(db_session)
        
        organizer1 = TestDataFactory.create_user(
            db_session, 
            client_id=client1.id,
            role="organizer"
        )
        organizer2 = TestDataFactory.create_user(
            db_session, 
            client_id=client2.id,
            role="organizer"
        )

        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer1.id,
            client_id=client1.id,
            title="Meeting 1"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer1.id,
            client_id=client1.id,
            title="Meeting 2"
        )
        meeting3 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer2.id,
            client_id=client2.id,
            title="Meeting 3"
        )

        # Test filter by client_id
        meetings_client1 = await MeetingService.get_meetings(db_session, client_id=client1.id)
        assert len(meetings_client1) == 2
        assert all(m.client_id == client1.id for m in meetings_client1)

        # Test filter by organizer_id
        meetings_organizer2 = await MeetingService.get_meetings(db_session, organizer_id=organizer2.id)
        assert len(meetings_organizer2) == 1
        assert all(m.organizer_id == organizer2.id for m in meetings_organizer2)
    
    @pytest.mark.asyncio
    async def test_get_meeting_by_id(self, db_session):
        """Test getting a meeting by ID"""
        client = TestDataFactory.create_client(db_session)
        organizer = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            role="organizer"
        )
        
        meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Test Meeting"
        )
        
        retrieved_meeting = await MeetingService.get_meeting_by_id(db_session, meeting.id)
        
        assert retrieved_meeting is not None
        assert retrieved_meeting.id == meeting.id
        assert retrieved_meeting.title == "Test Meeting"
    
    @pytest.mark.asyncio
    async def test_get_meeting_by_id_not_found(self, db_session):
        """Test getting a non-existent meeting by ID"""
        retrieved_meeting = await MeetingService.get_meeting_by_id(db_session, "non-existent-id")
        
        assert retrieved_meeting is None
    
    @pytest.mark.asyncio
    async def test_update_meeting(self, db_session):
        """Test updating a meeting"""
        client = TestDataFactory.create_client(db_session)
        organizer = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            role="organizer"
        )
        
        meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Original Title"
        )
        
        update_data = MeetingUpdate(
            title="Updated Title",
            description="Updated description"
        )
        
        updated_meeting = await MeetingService.update_meeting(db_session, meeting.id, update_data)
        
        assert updated_meeting is not None
        assert updated_meeting.title == "Updated Title"
        assert updated_meeting.description == "Updated description"
        assert updated_meeting.id == meeting.id
    
    @pytest.mark.asyncio
    async def test_update_meeting_not_found(self, db_session):
        """Test updating a non-existent meeting"""
        update_data = MeetingUpdate(title="Updated Title")
        
        updated_meeting = await MeetingService.update_meeting(db_session, "non-existent-id", update_data)
        
        assert updated_meeting is None
    
    @pytest.mark.asyncio
    async def test_delete_meeting(self, db_session):
        """Test deleting a meeting"""
        client = TestDataFactory.create_client(db_session)
        organizer = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            role="organizer"
        )
        
        meeting = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Meeting to Delete"
        )
        
        result = await MeetingService.delete_meeting(db_session, meeting.id)
        
        assert result == True
        
        # Verify meeting is deleted
        deleted_meeting = await MeetingService.get_meeting_by_id(db_session, meeting.id)
        assert deleted_meeting is None
    
    @pytest.mark.asyncio
    async def test_delete_meeting_not_found(self, db_session):
        """Test deleting a non-existent meeting"""
        result = await MeetingService.delete_meeting(db_session, "non-existent-id")
        
        assert result == False
    
    @pytest.mark.asyncio
    async def test_get_meetings_by_date_range(self, db_session):
        """Test getting meetings by date range"""
        client = TestDataFactory.create_client(db_session)
        organizer = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            role="organizer"
        )
        
        # Create meetings with different dates
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Meeting 1",
            start_time=datetime(2024, 1, 15, 10, 0),
            end_time=datetime(2024, 1, 15, 11, 0)
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Meeting 2",
            start_time=datetime(2024, 2, 15, 10, 0),
            end_time=datetime(2024, 2, 15, 11, 0)
        )
        meeting3 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Meeting 3",
            start_time=datetime(2024, 3, 15, 10, 0),
            end_time=datetime(2024, 3, 15, 11, 0)
        )
        
        # Test date range filter
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 2, 28)
        
        meetings_in_range = await MeetingService.get_meetings(
            db_session, 
            client_id=client.id,
            start_date=start_date,
            end_date=end_date
        )
        
        assert len(meetings_in_range) == 2
        assert all(start_date <= m.start_time <= end_date for m in meetings_in_range)
    
    @pytest.mark.asyncio
    async def test_get_meetings_by_status(self, db_session):
        """Test getting meetings by status"""
        client = TestDataFactory.create_client(db_session)
        organizer = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            role="organizer"
        )
        
        # Create meetings with different statuses
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Scheduled Meeting",
            status="scheduled"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Completed Meeting",
            status="completed"
        )
        meeting3 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Cancelled Meeting",
            status="cancelled"
        )
        
        # Test status filter
        scheduled_meetings = await MeetingService.get_meetings(
            db_session, 
            client_id=client.id,
            status="scheduled"
        )
        
        assert len(scheduled_meetings) == 1
        assert all(m.status == "scheduled" for m in scheduled_meetings)
    
    @pytest.mark.asyncio
    async def test_get_meetings_with_pagination(self, db_session):
        """Test getting meetings with pagination"""
        client = TestDataFactory.create_client(db_session)
        organizer = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            role="organizer"
        )
        
        # Create multiple meetings
        for i in range(10):
            TestDataFactory.create_meeting(
                db_session,
                organizer_id=organizer.id,
                client_id=client.id,
                title=f"Meeting {i+1}"
            )
        
        # Test pagination
        page1 = await MeetingService.get_meetings(
            db_session, 
            client_id=client.id,
            limit=5,
            offset=0
        )
        
        page2 = await MeetingService.get_meetings(
            db_session, 
            client_id=client.id,
            limit=5,
            offset=5
        )
        
        assert len(page1) == 5
        assert len(page2) == 5
        assert page1[0].id != page2[0].id  # Different meetings
    
    @pytest.mark.asyncio
    async def test_get_meetings_count(self, db_session):
        """Test getting meetings count"""
        client = TestDataFactory.create_client(db_session)
        organizer = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            role="organizer"
        )
        
        # Create meetings
        for i in range(5):
            TestDataFactory.create_meeting(
                db_session,
                organizer_id=organizer.id,
                client_id=client.id,
                title=f"Meeting {i+1}"
            )
        
        # Test count
        count = await MeetingService.get_meetings_count(db_session, client_id=client.id)
        
        assert count == 5
    
    @pytest.mark.asyncio
    async def test_get_meetings_count_with_filters(self, db_session):
        """Test getting meetings count with filters"""
        client = TestDataFactory.create_client(db_session)
        organizer = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            role="organizer"
        )
        
        # Create meetings with different statuses
        for i in range(3):
            TestDataFactory.create_meeting(
                db_session,
                organizer_id=organizer.id,
                client_id=client.id,
                title=f"Scheduled Meeting {i+1}",
                status="scheduled"
            )
        
        for i in range(2):
            TestDataFactory.create_meeting(
                db_session,
                organizer_id=organizer.id,
                client_id=client.id,
                title=f"Completed Meeting {i+1}",
                status="completed"
            )
        
        # Test count with status filter
        scheduled_count = await MeetingService.get_meetings_count(
            db_session, 
            client_id=client.id,
            status="scheduled"
        )
        
        completed_count = await MeetingService.get_meetings_count(
            db_session, 
            client_id=client.id,
            status="completed"
        )
        
        assert scheduled_count == 3
        assert completed_count == 2
    
    @pytest.mark.asyncio
    async def test_get_meetings_by_department(self, db_session):
        """Test getting meetings by department"""
        client = TestDataFactory.create_client(db_session)
        department1 = TestDataFactory.create_department(db_session)
        department2 = TestDataFactory.create_department(db_session)
        
        organizer1 = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            department_id=department1.id,
            role="organizer"
        )
        organizer2 = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            department_id=department2.id,
            role="organizer"
        )
        
        # Create meetings for different departments
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer1.id,
            client_id=client.id,
            department_id=department1.id,
            title="Department 1 Meeting"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer2.id,
            client_id=client.id,
            department_id=department2.id,
            title="Department 2 Meeting"
        )
        
        # Test department filter
        dept1_meetings = await MeetingService.get_meetings(
            db_session, 
            client_id=client.id,
            department_id=department1.id
        )
        
        assert len(dept1_meetings) == 1
        assert all(m.department_id == department1.id for m in dept1_meetings)
    
    @pytest.mark.asyncio
    async def test_get_meetings_with_search(self, db_session):
        """Test getting meetings with search query"""
        client = TestDataFactory.create_client(db_session)
        organizer = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            role="organizer"
        )
        
        # Create meetings with different titles
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Project Planning Meeting"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Budget Review Session"
        )
        meeting3 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Team Standup"
        )
        
        # Test search
        search_results = await MeetingService.get_meetings(
            db_session, 
            client_id=client.id,
            search="project"
        )
        
        assert len(search_results) == 1
        assert "project" in search_results[0].title.lower()
    
    @pytest.mark.asyncio
    async def test_get_meetings_with_sorting(self, db_session):
        """Test getting meetings with sorting"""
        client = TestDataFactory.create_client(db_session)
        organizer = TestDataFactory.create_user(
            db_session, 
            client_id=client.id,
            role="organizer"
        )
        
        # Create meetings with different titles
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Alpha Meeting"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Beta Meeting"
        )
        meeting3 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=organizer.id,
            client_id=client.id,
            title="Gamma Meeting"
        )
        
        # Test sorting by title ascending
        sorted_meetings = await MeetingService.get_meetings(
            db_session, 
            client_id=client.id,
            sort_by="title",
            sort_order="asc"
        )
        
        assert len(sorted_meetings) == 3
        assert sorted_meetings[0].title == "Alpha Meeting"
        assert sorted_meetings[1].title == "Beta Meeting"
        assert sorted_meetings[2].title == "Gamma Meeting"
        
        # Test sorting by title descending
        sorted_meetings_desc = await MeetingService.get_meetings(
            db_session, 
            client_id=client.id,
            sort_by="title",
            sort_order="desc"
        )
        
        assert len(sorted_meetings_desc) == 3
        assert sorted_meetings_desc[0].title == "Gamma Meeting"
        assert sorted_meetings_desc[1].title == "Beta Meeting"
        assert sorted_meetings_desc[2].title == "Alpha Meeting"