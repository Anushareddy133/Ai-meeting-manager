"""
Unit tests for reports service
"""

import pytest
from unittest.mock import patch, Mock, AsyncMock
from app.services.reports import ReportsService
from tests.factories import TestDataFactory

class TestReportsService:
    """Test reports service functionality"""
    
    @pytest.fixture
    def reports_service(self):
        """Create reports service instance"""
        return ReportsService()
    
    @pytest.mark.asyncio
    async def test_generate_meeting_report(self, reports_service, db_session):
        """Test generating meeting report"""
        # Create test meeting with transcripts
        meeting = TestDataFactory.create_meeting(db_session, title="Test Meeting")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="We discussed the project timeline")
        TestDataFactory.create_transcript(db_session, meeting_id=meeting.id, text="The budget needs to be reviewed")
        
        # Test report generation
        result = await reports_service.generate_meeting_report(
            meeting_id=meeting.id,
            report_type="summary"
        )
        
        assert result["success"] == True
        assert "report_id" in result
        assert "report_type" in result
        assert "content" in result
        assert result["report_type"] == "summary"
    
    @pytest.mark.asyncio
    async def test_generate_user_report(self, reports_service, db_session):
        """Test generating user report"""
        # Create test user and meetings
        user = TestDataFactory.create_user(db_session)
        meeting1 = TestDataFactory.create_meeting(db_session, title="Meeting 1")
        meeting2 = TestDataFactory.create_meeting(db_session, title="Meeting 2")
        
        # Test report generation
        result = await reports_service.generate_user_report(
            user_id=user.id,
            report_type="activity",
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "report_id" in result
        assert "report_type" in result
        assert "content" in result
        assert result["report_type"] == "activity"
    
    @pytest.mark.asyncio
    async def test_generate_client_report(self, reports_service, db_session):
        """Test generating client report"""
        # Create test client and meetings
        client = TestDataFactory.create_client(db_session)
        meeting1 = TestDataFactory.create_meeting(db_session, title="Client Meeting 1")
        meeting2 = TestDataFactory.create_meeting(db_session, title="Client Meeting 2")
        
        # Test report generation
        result = await reports_service.generate_client_report(
            client_id=client.id,
            report_type="usage",
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "report_id" in result
        assert "report_type" in result
        assert "content" in result
        assert result["report_type"] == "usage"
    
    @pytest.mark.asyncio
    async def test_generate_admin_report(self, reports_service, db_session):
        """Test generating admin report"""
        # Create test data
        client1 = TestDataFactory.create_client(db_session)
        client2 = TestDataFactory.create_client(db_session)
        meeting1 = TestDataFactory.create_meeting(db_session, title="Meeting 1")
        meeting2 = TestDataFactory.create_meeting(db_session, title="Meeting 2")
        
        # Test report generation
        result = await reports_service.generate_admin_report(
            report_type="system",
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "report_id" in result
        assert "report_type" in result
        assert "content" in result
        assert result["report_type"] == "system"
    
    @pytest.mark.asyncio
    async def test_export_report_csv(self, reports_service, db_session):
        """Test exporting report to CSV"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session, title="Test Meeting")
        
        # Generate report first
        report_result = await reports_service.generate_meeting_report(
            meeting_id=meeting.id,
            report_type="summary"
        )
        
        # Test CSV export
        result = await reports_service.export_report(
            report_id=report_result["report_id"],
            format="csv"
        )
        
        assert result["success"] == True
        assert "file_path" in result
        assert "format" in result
        assert result["format"] == "csv"
    
    @pytest.mark.asyncio
    async def test_export_report_pdf(self, reports_service, db_session):
        """Test exporting report to PDF"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session, title="Test Meeting")
        
        # Generate report first
        report_result = await reports_service.generate_meeting_report(
            meeting_id=meeting.id,
            report_type="summary"
        )
        
        # Test PDF export
        result = await reports_service.export_report(
            report_id=report_result["report_id"],
            format="pdf"
        )
        
        assert result["success"] == True
        assert "file_path" in result
        assert "format" in result
        assert result["format"] == "pdf"
    
    @pytest.mark.asyncio
    async def test_export_report_excel(self, reports_service, db_session):
        """Test exporting report to Excel"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session, title="Test Meeting")
        
        # Generate report first
        report_result = await reports_service.generate_meeting_report(
            meeting_id=meeting.id,
            report_type="summary"
        )
        
        # Test Excel export
        result = await reports_service.export_report(
            report_id=report_result["report_id"],
            format="excel"
        )
        
        assert result["success"] == True
        assert "file_path" in result
        assert "format" in result
        assert result["format"] == "excel"
    
    @pytest.mark.asyncio
    async def test_get_report_templates(self, reports_service):
        """Test getting report templates"""
        # Test getting templates
        result = await reports_service.get_report_templates()
        
        assert result["success"] == True
        assert "templates" in result
        assert len(result["templates"]) > 0
        
        # Check template structure
        template = result["templates"][0]
        assert "id" in template
        assert "name" in template
        assert "description" in template
        assert "type" in template
    
    @pytest.mark.asyncio
    async def test_create_custom_report(self, reports_service, db_session):
        """Test creating custom report"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Test custom report creation
        result = await reports_service.create_custom_report(
            user_id=user.id,
            name="Custom Report",
            description="A custom report for testing",
            query="SELECT * FROM meetings WHERE status = 'completed'",
            parameters={"status": "completed"}
        )
        
        assert result["success"] == True
        assert "report_id" in result
        assert "name" in result
        assert result["name"] == "Custom Report"
    
    @pytest.mark.asyncio
    async def test_schedule_report(self, reports_service, db_session):
        """Test scheduling report"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Test report scheduling
        result = await reports_service.schedule_report(
            user_id=user.id,
            report_type="activity",
            schedule="daily",
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "schedule_id" in result
        assert "schedule" in result
        assert result["schedule"] == "daily"
    
    @pytest.mark.asyncio
    async def test_get_scheduled_reports(self, reports_service, db_session):
        """Test getting scheduled reports"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Schedule a report first
        await reports_service.schedule_report(
            user_id=user.id,
            report_type="activity",
            schedule="daily"
        )
        
        # Test getting scheduled reports
        result = await reports_service.get_scheduled_reports(user_id=user.id)
        
        assert result["success"] == True
        assert "scheduled_reports" in result
        assert len(result["scheduled_reports"]) >= 1
    
    @pytest.mark.asyncio
    async def test_cancel_scheduled_report(self, reports_service, db_session):
        """Test cancelling scheduled report"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Schedule a report first
        schedule_result = await reports_service.schedule_report(
            user_id=user.id,
            report_type="activity",
            schedule="daily"
        )
        
        # Test cancelling scheduled report
        result = await reports_service.cancel_scheduled_report(
            schedule_id=schedule_result["schedule_id"]
        )
        
        assert result["success"] == True
        assert "cancelled" in result
        assert result["cancelled"] == True
    
    @pytest.mark.asyncio
    async def test_get_report_history(self, reports_service, db_session):
        """Test getting report history"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Generate a report first
        await reports_service.generate_user_report(
            user_id=user.id,
            report_type="activity"
        )
        
        # Test getting report history
        result = await reports_service.get_report_history(user_id=user.id)
        
        assert result["success"] == True
        assert "reports" in result
        assert len(result["reports"]) >= 1
    
    @pytest.mark.asyncio
    async def test_get_report_analytics(self, reports_service, db_session):
        """Test getting report analytics"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Generate multiple reports
        await reports_service.generate_user_report(
            user_id=user.id,
            report_type="activity"
        )
        await reports_service.generate_user_report(
            user_id=user.id,
            report_type="usage"
        )
        
        # Test getting analytics
        result = await reports_service.get_report_analytics(user_id=user.id)
        
        assert result["success"] == True
        assert "total_reports" in result
        assert "reports_by_type" in result
        assert "reports_by_date" in result
        assert result["total_reports"] >= 2
    
    @pytest.mark.asyncio
    async def test_generate_report_no_data(self, reports_service, db_session):
        """Test generating report with no data"""
        # Create test user without meetings
        user = TestDataFactory.create_user(db_session)
        
        # Test report generation
        result = await reports_service.generate_user_report(
            user_id=user.id,
            report_type="activity"
        )
        
        assert result["success"] == True
        assert "report_id" in result
        assert "content" in result
        assert "No data available" in result["content"]
    
    @pytest.mark.asyncio
    async def test_export_report_invalid_format(self, reports_service, db_session):
        """Test exporting report with invalid format"""
        # Create test meeting
        meeting = TestDataFactory.create_meeting(db_session, title="Test Meeting")
        
        # Generate report first
        report_result = await reports_service.generate_meeting_report(
            meeting_id=meeting.id,
            report_type="summary"
        )
        
        # Test invalid format export
        result = await reports_service.export_report(
            report_id=report_result["report_id"],
            format="invalid"
        )
        
        assert result["success"] == False
        assert "error" in result
        assert "Unsupported format" in result["error"]
    
    @pytest.mark.asyncio
    async def test_create_custom_report_invalid_query(self, reports_service, db_session):
        """Test creating custom report with invalid query"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Test custom report with invalid query
        result = await reports_service.create_custom_report(
            user_id=user.id,
            name="Invalid Report",
            description="A report with invalid query",
            query="INVALID SQL QUERY",
            parameters={}
        )
        
        assert result["success"] == False
        assert "error" in result
        assert "Invalid query" in result["error"]