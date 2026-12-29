"""
Unit tests for admin service
"""

import pytest
from unittest.mock import patch, Mock, AsyncMock
from app.services.admin import AdminService
from tests.factories import TestDataFactory

class TestAdminService:
    """Test admin service functionality"""
    
    @pytest.fixture
    def admin_service(self):
        """Create admin service instance"""
        return AdminService()
    
    @pytest.mark.asyncio
    async def test_get_system_stats(self, admin_service, db_session):
        """Test getting system statistics"""
        # Create test data
        client1 = TestDataFactory.create_client(db_session)
        client2 = TestDataFactory.create_client(db_session)
        user1 = TestDataFactory.create_user(db_session, client_id=client1.id)
        user2 = TestDataFactory.create_user(db_session, client_id=client2.id)
        meeting1 = TestDataFactory.create_meeting(db_session, client_id=client1.id)
        meeting2 = TestDataFactory.create_meeting(db_session, client_id=client2.id)
        
        # Test getting system stats
        result = await admin_service.get_system_stats()
        
        assert result["success"] == True
        assert "total_clients" in result
        assert "total_users" in result
        assert "total_meetings" in result
        assert "active_meetings" in result
        assert "completed_meetings" in result
        assert result["total_clients"] >= 2
        assert result["total_users"] >= 2
        assert result["total_meetings"] >= 2
    
    @pytest.mark.asyncio
    async def test_get_user_management_data(self, admin_service, db_session):
        """Test getting user management data"""
        # Create test users
        client = TestDataFactory.create_client(db_session)
        user1 = TestDataFactory.create_user(db_session, client_id=client.id, role="customer")
        user2 = TestDataFactory.create_user(db_session, client_id=client.id, role="organizer")
        
        # Test getting user management data
        result = await admin_service.get_user_management_data()
        
        assert result["success"] == True
        assert "users" in result
        assert "total_users" in result
        assert "users_by_role" in result
        assert "users_by_client" in result
        assert len(result["users"]) >= 2
        assert result["total_users"] >= 2
    
    @pytest.mark.asyncio
    async def test_get_client_management_data(self, admin_service, db_session):
        """Test getting client management data"""
        # Create test clients
        client1 = TestDataFactory.create_client(db_session, name="Client A")
        client2 = TestDataFactory.create_client(db_session, name="Client B")
        
        # Test getting client management data
        result = await admin_service.get_client_management_data()
        
        assert result["success"] == True
        assert "clients" in result
        assert "total_clients" in result
        assert "clients_by_status" in result
        assert len(result["clients"]) >= 2
        assert result["total_clients"] >= 2
    
    @pytest.mark.asyncio
    async def test_get_meeting_management_data(self, admin_service, db_session):
        """Test getting meeting management data"""
        # Create test meetings
        client = TestDataFactory.create_client(db_session)
        meeting1 = TestDataFactory.create_meeting(db_session, client_id=client.id, status="scheduled")
        meeting2 = TestDataFactory.create_meeting(db_session, client_id=client.id, status="completed")
        
        # Test getting meeting management data
        result = await admin_service.get_meeting_management_data()
        
        assert result["success"] == True
        assert "meetings" in result
        assert "total_meetings" in result
        assert "meetings_by_status" in result
        assert "meetings_by_client" in result
        assert len(result["meetings"]) >= 2
        assert result["total_meetings"] >= 2
    
    @pytest.mark.asyncio
    async def test_get_billing_management_data(self, admin_service, db_session):
        """Test getting billing management data"""
        # Create test billing data
        client = TestDataFactory.create_client(db_session)
        from app.models.usage_tracking import BillingPeriod, BillingStatus
        from decimal import Decimal
        billing_period = BillingPeriod(
            client_id=client.id,
            period_start="2024-01-01",
            period_end="2024-01-31",
            total_amount=Decimal('1000.00'),
            status=BillingStatus.GENERATED
        )
        db_session.add(billing_period)
        db_session.commit()
        
        # Test getting billing management data
        result = await admin_service.get_billing_management_data()
        
        assert result["success"] == True
        assert "billing_periods" in result
        assert "total_revenue" in result
        assert "revenue_by_client" in result
        assert "revenue_by_period" in result
        assert len(result["billing_periods"]) >= 1
    
    @pytest.mark.asyncio
    async def test_get_system_health(self, admin_service, db_session):
        """Test getting system health"""
        # Test getting system health
        result = await admin_service.get_system_health()
        
        assert result["success"] == True
        assert "status" in result
        assert "database_status" in result
        assert "api_status" in result
        assert "storage_status" in result
        assert "queue_status" in result
        assert result["status"] in ["healthy", "warning", "critical"]
    
    @pytest.mark.asyncio
    async def test_get_audit_logs(self, admin_service, db_session):
        """Test getting audit logs"""
        # Create test audit logs
        user = TestDataFactory.create_user(db_session)
        from app.models.audit_log import AuditLog
        audit_log1 = AuditLog(
            user_id=user.id,
            action="CREATE_MEETING",
            resource_type="meeting",
            resource_id="test-meeting-id"
        )
        audit_log2 = AuditLog(
            user_id=user.id,
            action="UPDATE_MEETING",
            resource_type="meeting",
            resource_id="test-meeting-id"
        )
        db_session.add_all([audit_log1, audit_log2])
        db_session.commit()
        
        # Test getting audit logs
        result = await admin_service.get_audit_logs()
        
        assert result["success"] == True
        assert "audit_logs" in result
        assert "total_logs" in result
        assert "logs_by_action" in result
        assert "logs_by_user" in result
        assert len(result["audit_logs"]) >= 2
        assert result["total_logs"] >= 2
    
    @pytest.mark.asyncio
    async def test_get_system_configuration(self, admin_service):
        """Test getting system configuration"""
        # Test getting system configuration
        result = await admin_service.get_system_configuration()
        
        assert result["success"] == True
        assert "configuration" in result
        assert "database_config" in result
        assert "api_config" in result
        assert "storage_config" in result
        assert "queue_config" in result
    
    @pytest.mark.asyncio
    async def test_update_system_configuration(self, admin_service):
        """Test updating system configuration"""
        # Test updating system configuration
        config_data = {
            "max_file_size": "100MB",
            "max_meetings_per_user": 100,
            "notification_enabled": True
        }
        
        result = await admin_service.update_system_configuration(config_data)
        
        assert result["success"] == True
        assert "updated_config" in result
        assert result["updated_config"]["max_file_size"] == "100MB"
        assert result["updated_config"]["max_meetings_per_user"] == 100
        assert result["updated_config"]["notification_enabled"] == True
    
    @pytest.mark.asyncio
    async def test_get_user_activity(self, admin_service, db_session):
        """Test getting user activity"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Test getting user activity
        result = await admin_service.get_user_activity(user_id=user.id)
        
        assert result["success"] == True
        assert "user_id" in result
        assert "activity_logs" in result
        assert "total_activities" in result
        assert "activities_by_type" in result
        assert result["user_id"] == user.id
    
    @pytest.mark.asyncio
    async def test_get_client_activity(self, admin_service, db_session):
        """Test getting client activity"""
        # Create test client
        client = TestDataFactory.create_client(db_session)
        
        # Test getting client activity
        result = await admin_service.get_client_activity(client_id=client.id)
        
        assert result["success"] == True
        assert "client_id" in result
        assert "activity_logs" in result
        assert "total_activities" in result
        assert "activities_by_type" in result
        assert result["client_id"] == client.id
    
    @pytest.mark.asyncio
    async def test_get_system_performance(self, admin_service):
        """Test getting system performance metrics"""
        # Test getting system performance
        result = await admin_service.get_system_performance()
        
        assert result["success"] == True
        assert "performance_metrics" in result
        assert "response_times" in result
        assert "throughput" in result
        assert "error_rates" in result
        assert "resource_usage" in result
    
    @pytest.mark.asyncio
    async def test_get_security_events(self, admin_service, db_session):
        """Test getting security events"""
        # Test getting security events
        result = await admin_service.get_security_events()
        
        assert result["success"] == True
        assert "security_events" in result
        assert "total_events" in result
        assert "events_by_type" in result
        assert "events_by_severity" in result
    
    @pytest.mark.asyncio
    async def test_get_system_alerts(self, admin_service):
        """Test getting system alerts"""
        # Test getting system alerts
        result = await admin_service.get_system_alerts()
        
        assert result["success"] == True
        assert "alerts" in result
        assert "total_alerts" in result
        assert "alerts_by_type" in result
        assert "alerts_by_severity" in result
    
    @pytest.mark.asyncio
    async def test_create_system_alert(self, admin_service):
        """Test creating system alert"""
        # Test creating system alert
        alert_data = {
            "type": "warning",
            "message": "High CPU usage detected",
            "severity": "medium"
        }
        
        result = await admin_service.create_system_alert(alert_data)
        
        assert result["success"] == True
        assert "alert_id" in result
        assert "type" in result
        assert result["type"] == "warning"
    
    @pytest.mark.asyncio
    async def test_resolve_system_alert(self, admin_service):
        """Test resolving system alert"""
        # Create alert first
        alert_data = {
            "type": "warning",
            "message": "High CPU usage detected",
            "severity": "medium"
        }
        create_result = await admin_service.create_system_alert(alert_data)
        alert_id = create_result["alert_id"]
        
        # Test resolving alert
        result = await admin_service.resolve_system_alert(alert_id)
        
        assert result["success"] == True
        assert "resolved" in result
        assert result["resolved"] == True
    
    @pytest.mark.asyncio
    async def test_get_system_backups(self, admin_service):
        """Test getting system backups"""
        # Test getting system backups
        result = await admin_service.get_system_backups()
        
        assert result["success"] == True
        assert "backups" in result
        assert "total_backups" in result
        assert "backups_by_status" in result
        assert "latest_backup" in result
    
    @pytest.mark.asyncio
    async def test_create_system_backup(self, admin_service):
        """Test creating system backup"""
        # Test creating system backup
        result = await admin_service.create_system_backup()
        
        assert result["success"] == True
        assert "backup_id" in result
        assert "backup_path" in result
        assert "backup_size" in result
        assert "created_at" in result
    
    @pytest.mark.asyncio
    async def test_restore_system_backup(self, admin_service):
        """Test restoring system backup"""
        # Create backup first
        backup_result = await admin_service.create_system_backup()
        backup_id = backup_result["backup_id"]
        
        # Test restoring backup
        result = await admin_service.restore_system_backup(backup_id)
        
        assert result["success"] == True
        assert "restored" in result
        assert result["restored"] == True
    
    @pytest.mark.asyncio
    async def test_get_system_logs(self, admin_service):
        """Test getting system logs"""
        # Test getting system logs
        result = await admin_service.get_system_logs()
        
        assert result["success"] == True
        assert "logs" in result
        assert "total_logs" in result
        assert "logs_by_level" in result
        assert "logs_by_component" in result
    
    @pytest.mark.asyncio
    async def test_clear_system_logs(self, admin_service):
        """Test clearing system logs"""
        # Test clearing system logs
        result = await admin_service.clear_system_logs()
        
        assert result["success"] == True
        assert "cleared" in result
        assert result["cleared"] == True