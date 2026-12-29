"""
Unit tests for notification service
"""

import pytest
from unittest.mock import patch, Mock, AsyncMock
from app.services.notification import NotificationService, NotificationChannel, NotificationPriority, NotificationStatus
from tests.factories import TestDataFactory

class TestNotificationService:
    """Test notification service functionality"""
    
    @pytest.fixture
    def notification_service(self):
        """Create notification service instance"""
        return NotificationService()
    
    @pytest.mark.asyncio
    async def test_send_email_notification(self, notification_service):
        """Test sending email notification"""
        with patch('app.services.notification.smtplib.SMTP') as mock_smtp:
            mock_server = Mock()
            mock_smtp.return_value.__enter__.return_value = mock_server
            
            result = await notification_service.send_email(
                to_email="test@example.com",
                subject="Test Subject",
                body="Test Body"
            )
            
            assert result["success"] == True
            assert "message_id" in result
            mock_server.send_message.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_sms_notification(self, notification_service):
        """Test sending SMS notification"""
        with patch('app.services.notification.Client') as mock_client:
            mock_twilio = Mock()
            mock_client.return_value = mock_twilio
            mock_twilio.messages.create.return_value.sid = "test-message-sid"
            
            result = await notification_service.send_sms(
                to_phone="+1234567890",
                message="Test SMS"
            )
            
            assert result["success"] == True
            assert "message_id" in result
            assert result["message_id"] == "test-message-sid"
    
    @pytest.mark.asyncio
    async def test_send_push_notification(self, notification_service):
        """Test sending push notification"""
        with patch('app.services.notification.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"success": True, "message_id": "test-push-id"}
            mock_post.return_value = mock_response
            
            result = await notification_service.send_push(
                device_token="test-device-token",
                title="Test Push",
                body="Test Push Body"
            )
            
            assert result["success"] == True
            assert "message_id" in result
            mock_post.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_in_app_notification(self, notification_service, db_session):
        """Test sending in-app notification"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        result = await notification_service.send_in_app(
            user_id=user.id,
            title="Test In-App",
            message="Test In-App Message",
            priority=NotificationPriority.HIGH
        )
        
        assert result["success"] == True
        assert "notification_id" in result
    
    @pytest.mark.asyncio
    async def test_send_webhook_notification(self, notification_service):
        """Test sending webhook notification"""
        with patch('app.services.notification.aiohttp.ClientSession.post') as mock_post:
            mock_response = Mock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={"success": True})
            mock_post.return_value.__aenter__.return_value = mock_response
            
            result = await notification_service.send_webhook(
                webhook_url="https://example.com/webhook",
                payload={"test": "data"}
            )
            
            assert result["success"] == True
            assert "response" in result
    
    @pytest.mark.asyncio
    async def test_send_notification_with_fallback(self, notification_service, db_session):
        """Test sending notification with fallback mechanism"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        with patch.object(notification_service, 'send_email') as mock_email:
            mock_email.return_value = {"success": False, "error": "Email failed"}
            
            with patch.object(notification_service, 'send_in_app') as mock_in_app:
                mock_in_app.return_value = {"success": True, "notification_id": "test-id"}
                
                result = await notification_service.send_notification(
                    user_id=user.id,
                    title="Test Notification",
                    message="Test Message",
                    channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
                    priority=NotificationPriority.MEDIUM
                )
                
                assert result["success"] == True
                assert "fallback_used" in result
                assert result["fallback_used"] == True
                mock_email.assert_called_once()
                mock_in_app.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_bulk_notifications(self, notification_service, db_session):
        """Test sending bulk notifications"""
        # Create test users
        users = [TestDataFactory.create_user(db_session) for _ in range(3)]
        
        with patch.object(notification_service, 'send_in_app') as mock_in_app:
            mock_in_app.return_value = {"success": True, "notification_id": "test-id"}
            
            result = await notification_service.send_bulk_notifications(
                user_ids=[user.id for user in users],
                title="Bulk Test",
                message="Bulk Test Message",
                channels=[NotificationChannel.IN_APP]
            )
            
            assert result["success"] == True
            assert "sent_count" in result
            assert "failed_count" in result
            assert result["sent_count"] == 3
            assert result["failed_count"] == 0
    
    @pytest.mark.asyncio
    async def test_get_user_notifications(self, notification_service, db_session):
        """Test getting user notifications"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Send a notification
        await notification_service.send_in_app(
            user_id=user.id,
            title="Test Notification",
            message="Test Message",
            priority=NotificationPriority.MEDIUM
        )
        
        # Get notifications
        result = await notification_service.get_user_notifications(
            user_id=user.id,
            limit=10
        )
        
        assert result["success"] == True
        assert "notifications" in result
        assert len(result["notifications"]) >= 1
        
        notification = result["notifications"][0]
        assert notification["title"] == "Test Notification"
        assert notification["message"] == "Test Message"
        assert notification["priority"] == NotificationPriority.MEDIUM
    
    @pytest.mark.asyncio
    async def test_mark_notification_read(self, notification_service, db_session):
        """Test marking notification as read"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Send a notification
        send_result = await notification_service.send_in_app(
            user_id=user.id,
            title="Test Notification",
            message="Test Message",
            priority=NotificationPriority.MEDIUM
        )
        
        notification_id = send_result["notification_id"]
        
        # Mark as read
        result = await notification_service.mark_notification_read(notification_id)
        
        assert result["success"] == True
        assert "read_at" in result
    
    @pytest.mark.asyncio
    async def test_get_notification_stats(self, notification_service, db_session):
        """Test getting notification statistics"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Send multiple notifications
        await notification_service.send_in_app(
            user_id=user.id,
            title="Test 1",
            message="Message 1",
            priority=NotificationPriority.HIGH
        )
        await notification_service.send_in_app(
            user_id=user.id,
            title="Test 2",
            message="Message 2",
            priority=NotificationPriority.MEDIUM
        )
        
        # Get stats
        result = await notification_service.get_notification_stats(user_id=user.id)
        
        assert result["success"] == True
        assert "total_notifications" in result
        assert "unread_count" in result
        assert "by_channel" in result
        assert "by_priority" in result
        assert result["total_notifications"] >= 2
    
    @pytest.mark.asyncio
    async def test_cleanup_old_notifications(self, notification_service, db_session):
        """Test cleaning up old notifications"""
        # Create test user
        user = TestDataFactory.create_user(db_session)
        
        # Send a notification
        await notification_service.send_in_app(
            user_id=user.id,
            title="Test Notification",
            message="Test Message",
            priority=NotificationPriority.MEDIUM
        )
        
        # Cleanup old notifications
        result = await notification_service.cleanup_old_notifications(days=0)  # Clean up all
        
        assert result["success"] == True
        assert "cleaned_count" in result
        assert result["cleaned_count"] >= 1
