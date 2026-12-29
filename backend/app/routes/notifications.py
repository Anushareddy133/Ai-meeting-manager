from fastapi import APIRouter, Depends, HTTPException, Body
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from ..middleware.auth import get_current_user, JWTPayload
from ..services.notification import NotificationService, NotificationChannel, NotificationPriority
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

# Pydantic models for request/response
class NotificationRequest(BaseModel):
    recipient_id: str = Field(..., description="ID of the recipient user")
    title: str = Field(..., description="Notification title")
    message: str = Field(..., description="Notification message")
    channels: Optional[List[str]] = Field(None, description="List of channels to use")
    priority: Optional[str] = Field("medium", description="Notification priority")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

class BulkNotificationRequest(BaseModel):
    recipient_ids: List[str] = Field(..., description="List of recipient user IDs")
    title: str = Field(..., description="Notification title")
    message: str = Field(..., description="Notification message")
    channels: Optional[List[str]] = Field(None, description="List of channels to use")
    priority: Optional[str] = Field("medium", description="Notification priority")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

class NotificationResponse(BaseModel):
    success: bool
    notification_id: Optional[str] = None
    delivered_via: Optional[str] = None
    message: str
    retry_count: Optional[int] = None

class NotificationListResponse(BaseModel):
    notifications: List[Dict[str, Any]]
    total: int
    unread_count: int

# Initialize notification service
notification_service = NotificationService()

@router.post("/send", response_model=NotificationResponse)
async def send_notification(
    notification_data: NotificationRequest,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Send a notification to a specific user"""
    try:
        # Convert string channels to enum
        channels = []
        if notification_data.channels:
            for channel_str in notification_data.channels:
                try:
                    channels.append(NotificationChannel(channel_str))
                except ValueError:
                    logger.warning(f"Invalid channel: {channel_str}")
        
        # Convert priority string to enum
        try:
            priority = NotificationPriority(notification_data.priority)
        except ValueError:
            priority = NotificationPriority.MEDIUM
        
        # Send notification
        result = await notification_service.send_notification(
            recipient_id=notification_data.recipient_id,
            title=notification_data.title,
            message=notification_data.message,
            channels=channels if channels else [NotificationChannel.EMAIL],
            priority=priority,
            metadata=notification_data.metadata or {}
        )
        
        return NotificationResponse(**result)
        
    except Exception as e:
        logger.error(f"Error sending notification: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to send notification: {str(e)}")

@router.post("/send-bulk", response_model=List[NotificationResponse])
async def send_bulk_notifications(
    notification_data: BulkNotificationRequest,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Send notifications to multiple users"""
    try:
        # Convert string channels to enum
        channels = []
        if notification_data.channels:
            for channel_str in notification_data.channels:
                try:
                    channels.append(NotificationChannel(channel_str))
                except ValueError:
                    logger.warning(f"Invalid channel: {channel_str}")
        
        # Convert priority string to enum
        try:
            priority = NotificationPriority(notification_data.priority)
        except ValueError:
            priority = NotificationPriority.MEDIUM
        
        results = []
        
        # Send to each recipient
        for recipient_id in notification_data.recipient_ids:
            try:
                result = await notification_service.send_notification(
                    recipient_id=recipient_id,
                    title=notification_data.title,
                    message=notification_data.message,
                    channels=channels if channels else [NotificationChannel.EMAIL],
                    priority=priority,
                    metadata=notification_data.metadata or {}
                )
                results.append(NotificationResponse(**result))
            except Exception as e:
                logger.error(f"Error sending notification to {recipient_id}: {str(e)}")
                results.append(NotificationResponse(
                    success=False,
                    message=f"Failed to send to {recipient_id}: {str(e)}"
                ))
        
        return results
        
    except Exception as e:
        logger.error(f"Error sending bulk notifications: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to send bulk notifications: {str(e)}")

@router.get("/me", response_model=NotificationListResponse)
async def get_my_notifications(
    limit: int = 50,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get notifications for the current user"""
    try:
        notifications = await notification_service.get_notifications(
            recipient_id=current_user.user_id,
            limit=limit
        )
        
        # Count unread notifications
        unread_count = sum(1 for n in notifications if n["status"] == "pending")
        
        return NotificationListResponse(
            notifications=notifications,
            total=len(notifications),
            unread_count=unread_count
        )
        
    except Exception as e:
        logger.error(f"Error getting notifications: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get notifications: {str(e)}")

@router.put("/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Mark a notification as read"""
    try:
        success = await notification_service.mark_as_read(
            notification_id=notification_id,
            recipient_id=current_user.user_id
        )
        
        if success:
            return {"message": "Notification marked as read"}
        else:
            raise HTTPException(status_code=404, detail="Notification not found")
            
    except Exception as e:
        logger.error(f"Error marking notification as read: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to mark notification as read: {str(e)}")

@router.put("/mark-all-read")
async def mark_all_notifications_read(
    current_user: JWTPayload = Depends(get_current_user)
):
    """Mark all notifications as read for the current user"""
    try:
        # This would require a bulk update method in the service
        # For now, we'll get all notifications and mark them individually
        notifications = await notification_service.get_notifications(
            recipient_id=current_user.user_id,
            limit=1000  # Large limit to get all
        )
        
        marked_count = 0
        for notification in notifications:
            if notification["status"] == "pending":
                success = await notification_service.mark_as_read(
                    notification_id=notification["id"],
                    recipient_id=current_user.user_id
                )
                if success:
                    marked_count += 1
        
        return {
            "message": f"Marked {marked_count} notifications as read",
            "marked_count": marked_count
        }
        
    except Exception as e:
        logger.error(f"Error marking all notifications as read: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to mark all notifications as read: {str(e)}")

@router.get("/channels")
async def get_available_channels():
    """Get list of available notification channels"""
    return {
        "channels": [
            {
                "value": channel.value,
                "name": channel.name,
                "description": f"Send via {channel.value}"
            }
            for channel in NotificationChannel
        ]
    }

@router.get("/priorities")
async def get_available_priorities():
    """Get list of available notification priorities"""
    return {
        "priorities": [
            {
                "value": priority.value,
                "name": priority.name,
                "description": f"{priority.value.title()} priority"
            }
            for priority in NotificationPriority
        ]
    }

@router.post("/test")
async def test_notification(
    current_user: JWTPayload = Depends(get_current_user)
):
    """Send a test notification to the current user"""
    try:
        result = await notification_service.send_notification(
            recipient_id=current_user.user_id,
            title="Test Notification",
            message="This is a test notification to verify the system is working correctly.",
            channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
            priority=NotificationPriority.MEDIUM,
            metadata={"test": True, "timestamp": str(datetime.utcnow())}
        )
        
        return NotificationResponse(**result)
        
    except Exception as e:
        logger.error(f"Error sending test notification: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to send test notification: {str(e)}")

@router.get("/stats")
async def get_notification_stats(
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get notification statistics for the current user"""
    try:
        notifications = await notification_service.get_notifications(
            recipient_id=current_user.user_id,
            limit=1000
        )
        
        # Calculate stats
        total = len(notifications)
        unread = sum(1 for n in notifications if n["status"] == "pending")
        read = sum(1 for n in notifications if n["status"] == "read")
        failed = sum(1 for n in notifications if n["status"] == "failed")
        
        # Group by priority
        priority_stats = {}
        for priority in NotificationPriority:
            priority_stats[priority.value] = sum(
                1 for n in notifications if n["priority"] == priority.value
            )
        
        return {
            "total": total,
            "unread": unread,
            "read": read,
            "failed": failed,
            "priority_breakdown": priority_stats
        }
        
    except Exception as e:
        logger.error(f"Error getting notification stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get notification stats: {str(e)}")
