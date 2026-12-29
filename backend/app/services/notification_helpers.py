"""
Notification helper functions for common scenarios in AI Meeting Manager
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from ..services.notification import NotificationService, NotificationChannel, NotificationPriority
from ..database.connection import get_db_context
import logging

logger = logging.getLogger(__name__)

class NotificationHelpers:
    def __init__(self):
        self.notification_service = NotificationService()
    
    async def send_meeting_reminder(
        self,
        meeting_id: str,
        participant_ids: List[str],
        reminder_minutes: int = 15
    ) -> Dict[str, Any]:
        """Send meeting reminder notifications"""
        try:
            with get_db_context() as db:
                from ..models.meeting import Meeting
                from ..models.user import User
                
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "message": "Meeting not found"}
                
                # Get participant details
                participants = db.query(User).filter(User.id.in_(participant_ids)).all()
                
                results = []
                for participant in participants:
                    title = f"Meeting Reminder: {meeting.title}"
                    message = f"""
                    Your meeting '{meeting.title}' is starting in {reminder_minutes} minutes.
                    
                    Meeting Details:
                    - Time: {meeting.start_time}
                    - Duration: {meeting.duration} minutes
                    - Location: {meeting.location or 'TBD'}
                    
                    Please join on time!
                    """
                    
                    result = await self.notification_service.send_notification(
                        recipient_id=participant.id,
                        title=title,
                        message=message.strip(),
                        channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
                        priority=NotificationPriority.MEDIUM,
                        metadata={
                            "meeting_id": meeting_id,
                            "reminder_type": "meeting_reminder",
                            "reminder_minutes": reminder_minutes
                        }
                    )
                    results.append(result)
                
                return {
                    "success": True,
                    "message": f"Reminders sent to {len(participants)} participants",
                    "results": results
                }
                
        except Exception as e:
            logger.error(f"Error sending meeting reminders: {str(e)}")
            return {"success": False, "message": f"Failed to send reminders: {str(e)}"}
    
    async def send_meeting_summary(
        self,
        meeting_id: str,
        summary_text: str,
        participant_ids: List[str]
    ) -> Dict[str, Any]:
        """Send meeting summary to participants"""
        try:
            with get_db_context() as db:
                from ..models.meeting import Meeting
                from ..models.user import User
                
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "message": "Meeting not found"}
                
                participants = db.query(User).filter(User.id.in_(participant_ids)).all()
                
                results = []
                for participant in participants:
                    title = f"Meeting Summary: {meeting.title}"
                    message = f"""
                    Here's the summary of your recent meeting '{meeting.title}':
                    
                    {summary_text}
                    
                    Meeting Details:
                    - Date: {meeting.start_time.date()}
                    - Duration: {meeting.duration} minutes
                    - Participants: {len(participants)}
                    
                    Thank you for participating!
                    """
                    
                    result = await self.notification_service.send_notification(
                        recipient_id=participant.id,
                        title=title,
                        message=message.strip(),
                        channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
                        priority=NotificationPriority.LOW,
                        metadata={
                            "meeting_id": meeting_id,
                            "notification_type": "meeting_summary"
                        }
                    )
                    results.append(result)
                
                return {
                    "success": True,
                    "message": f"Summaries sent to {len(participants)} participants",
                    "results": results
                }
                
        except Exception as e:
            logger.error(f"Error sending meeting summaries: {str(e)}")
            return {"success": False, "message": f"Failed to send summaries: {str(e)}"}
    
    async def send_invoice_notification(
        self,
        invoice_id: str,
        client_id: str,
        amount: float
    ) -> Dict[str, Any]:
        """Send invoice notification to client"""
        try:
            with get_db_context() as db:
                from ..models.client import Client
                from ..models.invoice import Invoice
                
                client = db.query(Client).filter(Client.id == client_id).first()
                invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
                
                if not client or not invoice:
                    return {"success": False, "message": "Client or invoice not found"}
                
                # Get client users
                from ..models.user import User
                client_users = db.query(User).filter(User.client_id == client_id).all()
                
                if not client_users:
                    return {"success": False, "message": "No users found for client"}
                
                results = []
                for user in client_users:
                    title = f"New Invoice Available - ${amount:.2f}"
                    message = f"""
                    A new invoice has been generated for {client.name}.
                    
                    Invoice Details:
                    - Amount: ${amount:.2f}
                    - Period: {invoice.period_start} to {invoice.period_end}
                    - Status: {invoice.status.title()}
                    - Due Date: {invoice.created_at + timedelta(days=30)}
                    
                    Please review and process payment at your earliest convenience.
                    """
                    
                    result = await self.notification_service.send_notification(
                        recipient_id=user.id,
                        title=title,
                        message=message.strip(),
                        channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
                        priority=NotificationPriority.HIGH,
                        metadata={
                            "invoice_id": invoice_id,
                            "client_id": client_id,
                            "amount": amount,
                            "notification_type": "invoice"
                        }
                    )
                    results.append(result)
                
                return {
                    "success": True,
                    "message": f"Invoice notifications sent to {len(client_users)} users",
                    "results": results
                }
                
        except Exception as e:
            logger.error(f"Error sending invoice notifications: {str(e)}")
            return {"success": False, "message": f"Failed to send invoice notifications: {str(e)}"}
    
    async def send_system_alert(
        self,
        alert_type: str,
        message: str,
        admin_user_ids: List[str] = None
    ) -> Dict[str, Any]:
        """Send system alert to administrators"""
        try:
            with get_db_context() as db:
                from ..models.user import User
                
                if admin_user_ids:
                    admin_users = db.query(User).filter(
                        User.id.in_(admin_user_ids),
                        User.role == "admin"
                    ).all()
                else:
                    admin_users = db.query(User).filter(User.role == "admin").all()
                
                if not admin_users:
                    return {"success": False, "message": "No admin users found"}
                
                results = []
                for admin in admin_users:
                    title = f"System Alert: {alert_type.title()}"
                    alert_message = f"""
                    {message}
                    
                    Alert Type: {alert_type}
                    Timestamp: {datetime.utcnow().isoformat()}
                    
                    Please review and take appropriate action.
                    """
                    
                    result = await self.notification_service.send_notification(
                        recipient_id=admin.id,
                        title=title,
                        message=alert_message.strip(),
                        channels=[
                            NotificationChannel.EMAIL,
                            NotificationChannel.IN_APP,
                            NotificationChannel.WEBHOOK
                        ],
                        priority=NotificationPriority.URGENT,
                        metadata={
                            "alert_type": alert_type,
                            "notification_type": "system_alert"
                        }
                    )
                    results.append(result)
                
                return {
                    "success": True,
                    "message": f"System alerts sent to {len(admin_users)} administrators",
                    "results": results
                }
                
        except Exception as e:
            logger.error(f"Error sending system alerts: {str(e)}")
            return {"success": False, "message": f"Failed to send system alerts: {str(e)}"}
    
    async def send_usage_warning(
        self,
        user_id: str,
        usage_type: str,
        current_usage: int,
        limit: int,
        percentage: float
    ) -> Dict[str, Any]:
        """Send usage warning notification"""
        try:
            with get_db_context() as db:
                from ..models.user import User
                
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    return {"success": False, "message": "User not found"}
                
                title = f"Usage Warning: {usage_type.title()}"
                message = f"""
                You're approaching your {usage_type} limit.
                
                Current Usage: {current_usage} / {limit} ({percentage:.1f}%)
                
                Please consider upgrading your plan or reducing usage to avoid service interruption.
                
                Current Plan: Basic (you may want to upgrade)
                """
                
                result = await self.notification_service.send_notification(
                    recipient_id=user_id,
                    title=title,
                    message=message.strip(),
                    channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
                    priority=NotificationPriority.HIGH,
                    metadata={
                        "usage_type": usage_type,
                        "current_usage": current_usage,
                        "limit": limit,
                        "percentage": percentage,
                        "notification_type": "usage_warning"
                    }
                )
                
                return result
                
        except Exception as e:
            logger.error(f"Error sending usage warning: {str(e)}")
            return {"success": False, "message": f"Failed to send usage warning: {str(e)}"}
    
    async def send_welcome_notification(
        self,
        user_id: str,
        user_name: str
    ) -> Dict[str, Any]:
        """Send welcome notification to new user"""
        try:
            title = "Welcome to AI Meeting Manager!"
            message = f"""
            Hi {user_name},
            
            Welcome to AI Meeting Manager! We're excited to have you on board.
            
            Here's what you can do:
            - Schedule and manage meetings
            - Get AI-powered meeting summaries
            - Track meeting analytics
            - Collaborate with your team
            
            If you have any questions, feel free to reach out to our support team.
            
            Happy meeting!
            The AI Meeting Manager Team
            """
            
            result = await self.notification_service.send_notification(
                recipient_id=user_id,
                title=title,
                message=message.strip(),
                channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
                priority=NotificationPriority.LOW,
                metadata={
                    "notification_type": "welcome",
                    "user_name": user_name
                }
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Error sending welcome notification: {str(e)}")
            return {"success": False, "message": f"Failed to send welcome notification: {str(e)}"}

# Create global instance
notification_helpers = NotificationHelpers()
