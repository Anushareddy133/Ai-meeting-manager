"""
Unit tests for reporting service
"""

import pytest
from unittest.mock import patch, Mock, AsyncMock
from app.services.reporting import ReportingService
from tests.factories import TestDataFactory

class TestReportingService:
    """Test reporting service functionality"""
    
    @pytest.fixture
    def reporting_service(self):
        """Create reporting service instance"""
        return ReportingService()
    
    @pytest.mark.asyncio
    async def test_generate_customer_report(self, reporting_service, db_session):
        """Test customer report generation"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_customer = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="customer"
        )
        
        # Create meetings
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_customer.id,
            client_id=test_client.id,
            title="Customer Meeting 1"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_customer.id,
            client_id=test_client.id,
            title="Customer Meeting 2"
        )
        
        # Generate report
        result = await reporting_service.generate_customer_report(
            test_customer.id,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "report_data" in result
        assert "meetings" in result["report_data"]
        assert "summary" in result["report_data"]
        assert len(result["report_data"]["meetings"]) >= 2
    
    @pytest.mark.asyncio
    async def test_generate_organizer_report(self, reporting_service, db_session):
        """Test organizer report generation"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_organizer = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        # Create meetings
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_organizer.id,
            client_id=test_client.id,
            title="Organizer Meeting 1"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_organizer.id,
            client_id=test_client.id,
            title="Organizer Meeting 2"
        )
        
        # Generate report
        result = await reporting_service.generate_organizer_report(
            test_organizer.id,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "report_data" in result
        assert "meetings" in result["report_data"]
        assert "summary" in result["report_data"]
        assert len(result["report_data"]["meetings"]) >= 2
    
    @pytest.mark.asyncio
    async def test_generate_admin_report(self, reporting_service, db_session):
        """Test admin report generation"""
        # Create test data
        test_client1 = TestDataFactory.create_client(db_session)
        test_client2 = TestDataFactory.create_client(db_session)
        
        test_admin = TestDataFactory.create_user(
            db_session, 
            client_id=test_client1.id,
            role="admin"
        )
        
        # Create meetings for different clients
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_admin.id,
            client_id=test_client1.id,
            title="Client 1 Meeting"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_admin.id,
            client_id=test_client2.id,
            title="Client 2 Meeting"
        )
        
        # Generate report
        result = await reporting_service.generate_admin_report(
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "report_data" in result
        assert "meetings" in result["report_data"]
        assert "summary" in result["report_data"]
        assert "clients" in result["report_data"]
        assert len(result["report_data"]["meetings"]) >= 2
    
    @pytest.mark.asyncio
    async def test_generate_usage_report(self, reporting_service, db_session):
        """Test usage report generation"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="customer"
        )
        
        # Create usage tracking records
        from app.models.usage_tracking import UsageTracking, UsageType
        usage1 = TestDataFactory.create_usage_tracking(
            db_session,
            user_id=test_user.id,
            client_id=test_client.id,
            usage_type=UsageType.MEETING_ATTENDED
        )
        usage2 = TestDataFactory.create_usage_tracking(
            db_session,
            user_id=test_user.id,
            client_id=test_client.id,
            usage_type=UsageType.TRANSCRIPTION
        )
        
        # Generate report
        result = await reporting_service.generate_usage_report(
            test_user.id,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "report_data" in result
        assert "usage_by_type" in result["report_data"]
        assert "total_cost" in result["report_data"]
        assert "total_usage" in result["report_data"]
    
    @pytest.mark.asyncio
    async def test_generate_billing_report(self, reporting_service, db_session):
        """Test billing report generation"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="customer"
        )
        
        # Create billing period
        billing_period = TestDataFactory.create_billing_period(
            db_session,
            client_id=test_client.id
        )
        
        # Generate report
        result = await reporting_service.generate_billing_report(
            test_client.id,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "report_data" in result
        assert "billing_periods" in result["report_data"]
        assert "total_amount" in result["report_data"]
        assert "payment_status" in result["report_data"]
    
    @pytest.mark.asyncio
    async def test_generate_ai_usage_report(self, reporting_service, db_session):
        """Test AI usage report generation"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="customer"
        )
        
        # Create AI usage tracking records
        from app.models.usage_tracking import UsageTracking, UsageType
        ai_usage1 = TestDataFactory.create_usage_tracking(
            db_session,
            user_id=test_user.id,
            client_id=test_client.id,
            usage_type=UsageType.TRANSCRIPTION
        )
        ai_usage2 = TestDataFactory.create_usage_tracking(
            db_session,
            user_id=test_user.id,
            client_id=test_client.id,
            usage_type=UsageType.SUMMARY
        )
        
        # Generate report
        result = await reporting_service.generate_ai_usage_report(
            test_user.id,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "report_data" in result
        assert "ai_usage_by_type" in result["report_data"]
        assert "total_ai_cost" in result["report_data"]
        assert "ai_efficiency_metrics" in result["report_data"]
    
    @pytest.mark.asyncio
    async def test_generate_meeting_analytics_report(self, reporting_service, db_session):
        """Test meeting analytics report generation"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_organizer = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="organizer"
        )
        
        # Create meetings with different statuses
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_organizer.id,
            client_id=test_client.id,
            status="completed"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_organizer.id,
            client_id=test_client.id,
            status="cancelled"
        )
        
        # Generate report
        result = await reporting_service.generate_meeting_analytics_report(
            test_organizer.id,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "report_data" in result
        assert "meeting_stats" in result["report_data"]
        assert "attendance_rates" in result["report_data"]
        assert "meeting_duration_stats" in result["report_data"]
        assert "status_breakdown" in result["report_data"]
    
    @pytest.mark.asyncio
    async def test_generate_custom_report(self, reporting_service, db_session):
        """Test custom report generation"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="customer"
        )
        
        # Create meetings
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Custom Report Meeting 1"
        )
        
        # Define custom report parameters
        report_params = {
            "include_meetings": True,
            "include_usage": True,
            "include_billing": False,
            "date_range": {
                "start": "2024-01-01",
                "end": "2024-12-31"
            },
            "filters": {
                "meeting_status": ["completed"],
                "tags": ["important"]
            }
        }
        
        # Generate report
        result = await reporting_service.generate_custom_report(
            test_user.id,
            report_params
        )
        
        assert result["success"] == True
        assert "report_data" in result
        assert "meetings" in result["report_data"]
        assert "usage" in result["report_data"]
        assert "billing" not in result["report_data"]  # Should be excluded
    
    @pytest.mark.asyncio
    async def test_export_report_csv(self, reporting_service, db_session):
        """Test CSV export functionality"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="customer"
        )
        
        # Create meetings
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="Export Meeting 1"
        )
        
        # Generate report
        report_result = await reporting_service.generate_customer_report(
            test_user.id,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        # Export to CSV
        csv_result = await reporting_service.export_report_csv(
            report_result["report_data"],
            "test_report.csv"
        )
        
        assert csv_result["success"] == True
        assert "file_path" in csv_result
        assert csv_result["file_path"].endswith(".csv")
    
    @pytest.mark.asyncio
    async def test_export_report_pdf(self, reporting_service, db_session):
        """Test PDF export functionality"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="customer"
        )
        
        # Create meetings
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            title="PDF Export Meeting 1"
        )
        
        # Generate report
        report_result = await reporting_service.generate_customer_report(
            test_user.id,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        # Export to PDF
        pdf_result = await reporting_service.export_report_pdf(
            report_result["report_data"],
            "test_report.pdf"
        )
        
        assert pdf_result["success"] == True
        assert "file_path" in pdf_result
        assert pdf_result["file_path"].endswith(".pdf")
    
    @pytest.mark.asyncio
    async def test_generate_report_with_filters(self, reporting_service, db_session):
        """Test report generation with various filters"""
        # Create test data
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="customer"
        )
        
        # Create meetings with different statuses
        meeting1 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            status="completed"
        )
        meeting2 = TestDataFactory.create_meeting(
            db_session,
            organizer_id=test_user.id,
            client_id=test_client.id,
            status="cancelled"
        )
        
        # Generate report with status filter
        result = await reporting_service.generate_customer_report(
            test_user.id,
            start_date="2024-01-01",
            end_date="2024-12-31",
            filters={"status": ["completed"]}
        )
        
        assert result["success"] == True
        assert "report_data" in result
        assert "meetings" in result["report_data"]
        # Should only include completed meetings
        assert all(meeting["status"] == "completed" for meeting in result["report_data"]["meetings"])
    
    @pytest.mark.asyncio
    async def test_generate_report_error_handling(self, reporting_service, db_session):
        """Test report generation error handling"""
        # Test with non-existent user
        result = await reporting_service.generate_customer_report(
            "non-existent-user-id",
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == False
        assert "error" in result
        assert "User not found" in result["error"]
    
    @pytest.mark.asyncio
    async def test_generate_report_empty_data(self, reporting_service, db_session):
        """Test report generation with no data"""
        # Create test user with no meetings
        test_client = TestDataFactory.create_client(db_session)
        test_user = TestDataFactory.create_user(
            db_session, 
            client_id=test_client.id,
            role="customer"
        )
        
        # Generate report
        result = await reporting_service.generate_customer_report(
            test_user.id,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        
        assert result["success"] == True
        assert "report_data" in result
        assert "meetings" in result["report_data"]
        assert len(result["report_data"]["meetings"]) == 0
        assert "summary" in result["report_data"]