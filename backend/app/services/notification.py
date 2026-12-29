import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import aiohttp
import json
from sqlalchemy.orm import Session

from ..database.connection import get_db_context
from ..models.notification import Notification, NotificationStatus

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NotificationPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class NotificationChannel(Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"
    WEBHOOK = "webhook"

class NotificationService:
    def __init__(self):
        self.smtp_config = {
            "host": os.getenv("EMAIL_HOST", "smtp.zoho.in"),
            "port": int(os.getenv("EMAIL_PORT", "465")),
            "username": os.getenv("EMAIL_USER", ""),
            "password": os.getenv("EMAIL_PASS", ""),
            "from_email": os.getenv("EMAIL_FROM", "")
        }
        
        self.sms_config = {
            "twilio_account_sid": os.getenv("TWILIO_ACCOUNT_SID", ""),
            "twilio_auth_token": os.getenv("TWILIO_AUTH_TOKEN", ""),
            "twilio_phone_number": os.getenv("TWILIO_PHONE_NUMBER", "")
        }
        
        self.push_config = {
            "fcm_server_key": os.getenv("FCM_SERVER_KEY", ""),
            "apns_cert_path": os.getenv("APNS_CERT_PATH", ""),
            "apns_key_path": os.getenv("APNS_KEY_PATH", "")
        }
        
        self.webhook_config = {
            "slack_webhook_url": os.getenv("SLACK_WEBHOOK_URL", ""),
            "discord_webhook_url": os.getenv("DISCORD_WEBHOOK_URL", "")
        }
        
        # Fallback order: EMAIL -> SMS -> PUSH -> IN_APP -> WEBHOOK
        self.fallback_order = [
            NotificationChannel.EMAIL,
            NotificationChannel.SMS,
            NotificationChannel.PUSH,
            NotificationChannel.IN_APP,
            NotificationChannel.WEBHOOK
        ]
    
    async def send_notification(
        self,
        recipient_id: str,
        title: str,
        message: str,
        channels: List[NotificationChannel] = None,
        priority: NotificationPriority = NotificationPriority.MEDIUM,
        metadata: Dict[str, Any] = None,
        retry_count: int = 0,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Send notification with automatic fallback mechanism
        """
        if channels is None:
            channels = [NotificationChannel.EMAIL]
        
        if metadata is None:
            metadata = {}
        
        # Create notification record
        notification_id = await self._create_notification_record(
            recipient_id, title, message, channels, priority, metadata
        )
        
        # Try each channel in order
        for channel in channels:
            try:
                success = await self._send_via_channel(
                    notification_id, channel, recipient_id, title, message, metadata
                )
                
                if success:
                    await self._update_notification_status(
                        notification_id, channel, NotificationStatus.SENT
                    )
                    logger.info(f"Notification sent successfully via {channel.value}")
                    return {
                        "success": True,
                        "notification_id": notification_id,
                        "delivered_via": channel.value,
                        "message": "Notification sent successfully"
                    }
                else:
                    await self._update_notification_status(
                        notification_id, channel, NotificationStatus.FAILED
                    )
                    logger.warning(f"Failed to send via {channel.value}, trying fallback")
                    
            except Exception as e:
                logger.error(f"Error sending via {channel.value}: {str(e)}")
                await self._update_notification_status(
                    notification_id, channel, NotificationStatus.FAILED
                )
        
        # If all primary channels failed, try fallback channels
        if retry_count < max_retries:
            fallback_channels = [ch for ch in self.fallback_order if ch not in channels]
            logger.info(f"Trying fallback channels: {[ch.value for ch in fallback_channels]}")
            
            return await self.send_notification(
                recipient_id, title, message, fallback_channels, priority, metadata, retry_count + 1, max_retries
            )
        
        # All channels failed
        await self._update_notification_status(
            notification_id, None, NotificationStatus.FAILED
        )
        
        return {
            "success": False,
            "notification_id": notification_id,
            "message": "All notification channels failed",
            "retry_count": retry_count
        }
    
    async def _send_via_channel(
        self,
        notification_id: str,
        channel: NotificationChannel,
        recipient_id: str,
        title: str,
        message: str,
        metadata: Dict[str, Any]
    ) -> bool:
        """Send notification via specific channel"""
        
        if channel == NotificationChannel.EMAIL:
            return await self._send_email(recipient_id, title, message, metadata)
        elif channel == NotificationChannel.SMS:
            return await self._send_sms(recipient_id, title, message, metadata)
        elif channel == NotificationChannel.PUSH:
            return await self._send_push(recipient_id, title, message, metadata)
        elif channel == NotificationChannel.IN_APP:
            return await self._send_in_app(recipient_id, title, message, metadata)
        elif channel == NotificationChannel.WEBHOOK:
            return await self._send_webhook(recipient_id, title, message, metadata)
        
        return False
    
    async def _send_email(self, recipient_id: str, title: str, message: str, metadata: Dict[str, Any]) -> bool:
        """Send email notification"""
        try:
            # Get recipient email
            recipient_email = await self._get_recipient_email(recipient_id)
            if not recipient_email:
                logger.error(f"No email found for recipient {recipient_id}")
                return False
            
            # Create email
            msg = MIMEMultipart()
            msg['From'] = self.smtp_config["from_email"]
            msg['To'] = recipient_email
            msg['Subject'] = title
            
            # Add HTML and plain text versions
            html_content = f"""
            <html>
                <body>
                    <h2>{title}</h2>
                    <p>{message}</p>
                    <hr>
                    <p><small>This is an automated message from AI Meeting Manager</small></p>
                </body>
            </html>
            """
            
            msg.attach(MIMEText(message, 'plain'))
            msg.attach(MIMEText(html_content, 'html'))
            
            # Send email
            if self.smtp_config["port"] == 465:
                # Use SSL for port 465 (Zoho)
                with smtplib.SMTP_SSL(self.smtp_config["host"], self.smtp_config["port"]) as server:
                    server.login(self.smtp_config["username"], self.smtp_config["password"])
                    server.send_message(msg)
            else:
                # Use STARTTLS for other ports
                with smtplib.SMTP(self.smtp_config["host"], self.smtp_config["port"]) as server:
                    server.starttls()
                    server.login(self.smtp_config["username"], self.smtp_config["password"])
                    server.send_message(msg)
            
            logger.info(f"Email sent successfully to {recipient_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            return False
    
    async def _send_sms(self, recipient_id: str, title: str, message: str, metadata: Dict[str, Any]) -> bool:
        """Send SMS notification via Twilio"""
        try:
            if not all([self.sms_config["twilio_account_sid"], 
                       self.sms_config["twilio_auth_token"], 
                       self.sms_config["twilio_phone_number"]]):
                logger.warning("SMS configuration incomplete, skipping SMS")
                return False
            
            # Get recipient phone number
            phone_number = await self._get_recipient_phone(recipient_id)
            if not phone_number:
                logger.error(f"No phone number found for recipient {recipient_id}")
                return False
            
            # Use Twilio API (you'll need to install twilio: pip install twilio)
            from twilio.rest import Client
            
            client = Client(
                self.sms_config["twilio_account_sid"],
                self.sms_config["twilio_auth_token"]
            )
            
            sms_message = f"{title}\n\n{message}"
            
            message = client.messages.create(
                body=sms_message,
                from_=self.sms_config["twilio_phone_number"],
                to=phone_number
            )
            
            logger.info(f"SMS sent successfully to {phone_number}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send SMS: {str(e)}")
            return False
    
    async def _send_push(self, recipient_id: str, title: str, message: str, metadata: Dict[str, Any]) -> bool:
        """Send push notification"""
        try:
            if not self.push_config["fcm_server_key"]:
                logger.warning("Push notification configuration incomplete, skipping push")
                return False
            
            # Get recipient device tokens
            device_tokens = await self._get_recipient_device_tokens(recipient_id)
            if not device_tokens:
                logger.error(f"No device tokens found for recipient {recipient_id}")
                return False
            
            # Send FCM notification
            fcm_url = "https://fcm.googleapis.com/fcm/send"
            headers = {
                "Authorization": f"key={self.push_config['fcm_server_key']}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "registration_ids": device_tokens,
                "notification": {
                    "title": title,
                    "body": message,
                    "icon": "ic_notification",
                    "sound": "default"
                },
                "data": metadata
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(fcm_url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        logger.info(f"Push notification sent successfully to {len(device_tokens)} devices")
                        return True
                    else:
                        logger.error(f"FCM API error: {response.status}")
                        return False
            
        except Exception as e:
            logger.error(f"Failed to send push notification: {str(e)}")
            return False
    
    async def _send_in_app(self, recipient_id: str, title: str, message: str, metadata: Dict[str, Any]) -> bool:
        """Send in-app notification (store in database)"""
        try:
            with get_db_context() as db:
                notification = db.query(Notification).filter(
                    Notification.recipient_id == recipient_id
                ).first()
                
                if notification:
                    # Update existing notification
                    notification.title = title
                    notification.message = message
                    notification.metadata_json = json.dumps(metadata)
                    notification.updated_at = datetime.utcnow()
                else:
                    # Create new notification
                    notification = Notification(
                        recipient_id=recipient_id,
                        title=title,
                        message=message,
                        channel=NotificationChannel.IN_APP.value,
                        status=NotificationStatus.PENDING.value,
                        metadata_json=json.dumps(metadata)
                    )
                    db.add(notification)
                
                db.commit()
                logger.info(f"In-app notification stored for recipient {recipient_id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to store in-app notification: {str(e)}")
            return False
    
    async def _send_webhook(self, recipient_id: str, title: str, message: str, metadata: Dict[str, Any]) -> bool:
        """Send webhook notification"""
        try:
            webhook_urls = []
            
            if self.webhook_config["slack_webhook_url"]:
                webhook_urls.append(("slack", self.webhook_config["slack_webhook_url"]))
            
            if self.webhook_config["discord_webhook_url"]:
                webhook_urls.append(("discord", self.webhook_config["discord_webhook_url"]))
            
            if not webhook_urls:
                logger.warning("No webhook URLs configured, skipping webhook")
                return False
            
            success_count = 0
            
            for platform, url in webhook_urls:
                try:
                    if platform == "slack":
                        payload = {
                            "text": f"*{title}*\n{message}",
                            "username": "AI Meeting Manager",
                            "icon_emoji": ":robot_face:"
                        }
                    elif platform == "discord":
                        payload = {
                            "content": f"**{title}**\n{message}",
                            "username": "AI Meeting Manager"
                        }
                    
                    async with aiohttp.ClientSession() as session:
                        async with session.post(url, json=payload) as response:
                            if response.status in [200, 204]:
                                success_count += 1
                                logger.info(f"Webhook sent successfully to {platform}")
                            else:
                                logger.error(f"Webhook error for {platform}: {response.status}")
                
                except Exception as e:
                    logger.error(f"Failed to send webhook to {platform}: {str(e)}")
            
            return success_count > 0
            
        except Exception as e:
            logger.error(f"Failed to send webhook notification: {str(e)}")
            return False
    
    async def _get_recipient_email(self, recipient_id: str) -> Optional[str]:
        """Get recipient email address"""
        try:
            with get_db_context() as db:
                from ..models.user import User
                user = db.query(User).filter(User.id == recipient_id).first()
                return user.email if user else None
        except Exception as e:
            logger.error(f"Failed to get recipient email: {str(e)}")
            return None
    
    async def _get_recipient_phone(self, recipient_id: str) -> Optional[str]:
        """Get recipient phone number"""
        try:
            with get_db_context() as db:
                from ..models.user import User
                user = db.query(User).filter(User.id == recipient_id).first()
                # Assuming phone is stored in user metadata or separate field
                return getattr(user, 'phone', None) if user else None
        except Exception as e:
            logger.error(f"Failed to get recipient phone: {str(e)}")
            return None
    
    async def _get_recipient_device_tokens(self, recipient_id: str) -> List[str]:
        """Get recipient device tokens for push notifications"""
        try:
            with get_db_context() as db:
                from ..models.user import User
                user = db.query(User).filter(User.id == recipient_id).first()
                # Assuming device tokens are stored in user metadata
                if user and hasattr(user, 'device_tokens'):
                    return json.loads(user.device_tokens) if user.device_tokens else []
                return []
        except Exception as e:
            logger.error(f"Failed to get recipient device tokens: {str(e)}")
            return []
    
    async def _create_notification_record(
        self,
        recipient_id: str,
        title: str,
        message: str,
        channels: List[NotificationChannel],
        priority: NotificationPriority,
        metadata: Dict[str, Any]
    ) -> str:
        """Create notification record in database"""
        try:
            with get_db_context() as db:
                notification = Notification(
                    recipient_id=recipient_id,
                    title=title,
                    message=message,
                    channels=json.dumps([ch.value for ch in channels]),
                    priority=priority.value,
                    status=NotificationStatus.PENDING.value,
                    metadata=json.dumps(metadata)
                )
                db.add(notification)
                db.commit()
                db.refresh(notification)
                return notification.id
        except Exception as e:
            logger.error(f"Failed to create notification record: {str(e)}")
            return None
    
    async def _update_notification_status(
        self,
        notification_id: str,
        channel: Optional[NotificationChannel],
        status: NotificationStatus
    ):
        """Update notification status"""
        try:
            with get_db_context() as db:
                notification = db.query(Notification).filter(
                    Notification.id == notification_id
                ).first()
                
                if notification:
                    if channel:
                        # Update specific channel status
                        channel_statuses = json.loads(notification.channel_statuses or "{}")
                        channel_statuses[channel.value] = status.value
                        notification.channel_statuses = json.dumps(channel_statuses)
                    else:
                        # Update overall status
                        notification.status = status.value
                    
                    notification.updated_at = datetime.utcnow()
                    db.commit()
                    
        except Exception as e:
            logger.error(f"Failed to update notification status: {str(e)}")
    
    async def get_notifications(self, recipient_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get notifications for a recipient"""
        try:
            with get_db_context() as db:
                notifications = db.query(Notification).filter(
                    Notification.recipient_id == recipient_id
                ).order_by(Notification.created_at.desc()).limit(limit).all()
                
                return [
                    {
                        "id": n.id,
                        "title": n.title,
                        "message": n.message,
                        "status": n.status,
                        "priority": n.priority,
                        "created_at": n.created_at.isoformat(),
                        "metadata": json.loads(n.metadata_json or "{}")
                    }
                    for n in notifications
                ]
        except Exception as e:
            logger.error(f"Failed to get notifications: {str(e)}")
            return []
    
    async def mark_as_read(self, notification_id: str, recipient_id: str) -> bool:
        """Mark notification as read"""
        try:
            with get_db_context() as db:
                notification = db.query(Notification).filter(
                    Notification.id == notification_id,
                    Notification.recipient_id == recipient_id
                ).first()
                
                if notification:
                    notification.status = NotificationStatus.READ.value
                    notification.updated_at = datetime.utcnow()
                    db.commit()
                    return True
                return False
        except Exception as e:
            logger.error(f"Failed to mark notification as read: {str(e)}")
            return False
