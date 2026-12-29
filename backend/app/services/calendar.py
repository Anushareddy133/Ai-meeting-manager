import os
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from ..database.connection import get_db_context
from ..models.meeting import Meeting
from ..models.user import User
from ..services.notification import NotificationService
import logging

logger = logging.getLogger(__name__)

class CalendarService:
    def __init__(self):
        self.reminder_intervals = [15, 30, 60, 1440]  # minutes: 15min, 30min, 1hr, 24hr
        self.platform_links = {
            "zoom": "https://zoom.us/j/",
            "teams": "https://teams.microsoft.com/l/meetup-join/",
            "google_meet": "https://meet.google.com/",
            "webex": "https://webex.com/meet/",
            "custom": ""
        }
    
    async def schedule_meeting(
        self,
        meeting_data: Dict[str, Any],
        organizer_id: str
    ) -> Dict[str, Any]:
        """Schedule a meeting with calendar integration"""
        try:
            with get_db_context() as db:
                # Create meeting
                meeting = Meeting(
                    title=meeting_data["title"],
                    description=meeting_data.get("description"),
                    organizer_id=organizer_id,
                    client_id=meeting_data["client_id"],
                    department_id=meeting_data.get("department_id"),
                    start_time=meeting_data["start_time"],
                    end_time=meeting_data["end_time"],
                    platform_link=meeting_data.get("platform_link"),
                    status="scheduled"
                )
                
                db.add(meeting)
                db.commit()
                db.refresh(meeting)
                
                # Generate platform link if not provided
                if not meeting.platform_link:
                    platform = meeting_data.get("platform", "zoom")
                    meeting.platform_link = await self._generate_platform_link(platform, meeting.id)
                    db.commit()
                
                # Schedule reminders
                await self._schedule_reminders(meeting)
                
                # Send notifications to participants
                await self._notify_participants(meeting, meeting_data.get("participants", []))
                
                return {
                    "success": True,
                    "meeting_id": meeting.id,
                    "platform_link": meeting.platform_link,
                    "reminders_scheduled": True
                }
                
        except Exception as e:
            logger.error(f"Error scheduling meeting: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def update_meeting_schedule(
        self,
        meeting_id: str,
        updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update meeting schedule and notify participants"""
        try:
            with get_db_context() as db:
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "error": "Meeting not found"}
                
                # Track changes for notifications
                changes = []
                if "start_time" in updates and updates["start_time"] != meeting.start_time:
                    changes.append(f"Start time changed from {meeting.start_time} to {updates['start_time']}")
                    meeting.start_time = updates["start_time"]
                
                if "end_time" in updates and updates["end_time"] != meeting.end_time:
                    changes.append(f"End time changed from {meeting.end_time} to {updates['end_time']}")
                    meeting.end_time = updates["end_time"]
                
                if "platform_link" in updates:
                    changes.append("Meeting platform changed")
                    meeting.platform_link = updates["platform_link"]
                
                if "title" in updates:
                    changes.append(f"Title changed to: {updates['title']}")
                    meeting.title = updates["title"]
                
                if "description" in updates:
                    meeting.description = updates["description"]
                
                meeting.updated_at = datetime.utcnow()
                db.commit()
                
                # Reschedule reminders if time changed
                if any(key in updates for key in ["start_time", "end_time"]):
                    await self._reschedule_reminders(meeting)
                
                # Notify participants of changes
                if changes:
                    await self._notify_schedule_changes(meeting, changes)
                
                return {
                    "success": True,
                    "meeting_id": meeting_id,
                    "changes": changes,
                    "reminders_rescheduled": "start_time" in updates or "end_time" in updates
                }
                
        except Exception as e:
            logger.error(f"Error updating meeting schedule: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def cancel_meeting(
        self,
        meeting_id: str,
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """Cancel a meeting and notify participants"""
        try:
            with get_db_context() as db:
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "error": "Meeting not found"}
                
                # Update meeting status
                meeting.status = "cancelled"
                meeting.updated_at = datetime.utcnow()
                db.commit()
                
                # Cancel scheduled reminders
                await self._cancel_reminders(meeting_id)
                
                # Notify participants
                await self._notify_cancellation(meeting, reason)
                
                return {
                    "success": True,
                    "meeting_id": meeting_id,
                    "status": "cancelled",
                    "notifications_sent": True
                }
                
        except Exception as e:
            logger.error(f"Error cancelling meeting: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_meeting_reminders(
        self,
        meeting_id: str
    ) -> Dict[str, Any]:
        """Get scheduled reminders for a meeting"""
        try:
            with get_db_context() as db:
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "error": "Meeting not found"}
                
                # Get reminder times
                reminder_times = []
                for interval in self.reminder_intervals:
                    reminder_time = meeting.start_time - timedelta(minutes=interval)
                    if reminder_time > datetime.utcnow():
                        reminder_times.append({
                            "interval_minutes": interval,
                            "reminder_time": reminder_time.isoformat(),
                            "status": "scheduled"
                        })
                
                return {
                    "success": True,
                    "meeting_id": meeting_id,
                    "reminders": reminder_times
                }
                
        except Exception as e:
            logger.error(f"Error getting meeting reminders: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_platform_links(self) -> Dict[str, Any]:
        """Get available platform link templates"""
        try:
            return {
                "success": True,
                "platforms": self.platform_links
            }
        except Exception as e:
            logger.error(f"Error getting platform links: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def generate_platform_link(
        self,
        platform: str,
        meeting_id: str,
        custom_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate platform-specific meeting link"""
        try:
            if platform == "custom" and custom_url:
                return {
                    "success": True,
                    "platform": platform,
                    "link": custom_url
                }
            elif platform in self.platform_links:
                base_url = self.platform_links[platform]
                if platform == "zoom":
                    # Generate Zoom meeting ID
                    meeting_code = f"{meeting_id[:8]}{meeting_id[-4:]}"
                    link = f"{base_url}{meeting_code}"
                elif platform == "teams":
                    # Generate Teams meeting link
                    link = f"{base_url}{meeting_id}"
                elif platform == "google_meet":
                    # Generate Google Meet link
                    link = f"{base_url}{meeting_id}"
                elif platform == "webex":
                    # Generate Webex link
                    link = f"{base_url}{meeting_id}"
                else:
                    link = f"{base_url}{meeting_id}"
                
                return {
                    "success": True,
                    "platform": platform,
                    "link": link
                }
            else:
                return {"success": False, "error": f"Unsupported platform: {platform}"}
                
        except Exception as e:
            logger.error(f"Error generating platform link: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _generate_platform_link(self, platform: str, meeting_id: str) -> str:
        """Internal method to generate platform link"""
        result = await self.generate_platform_link(platform, meeting_id)
        return result.get("link", "") if result["success"] else ""
    
    async def _schedule_reminders(self, meeting: Meeting):
        """Schedule reminders for a meeting"""
        try:
            for interval in self.reminder_intervals:
                reminder_time = meeting.start_time - timedelta(minutes=interval)
                if reminder_time > datetime.utcnow():
                    # Schedule reminder notification
                    await NotificationService.send_notification(
                        user_id=meeting.organizer_id,
                        recipient=meeting.organizer_id,
                        message=f"Reminder: Meeting '{meeting.title}' starts in {interval} minutes",
                        channel="in_app",
                        priority="medium",
                        metadata={
                            "meeting_id": meeting.id,
                            "reminder_type": "meeting_start",
                            "interval_minutes": interval
                        }
                    )
        except Exception as e:
            logger.error(f"Error scheduling reminders: {str(e)}")
    
    async def _reschedule_reminders(self, meeting: Meeting):
        """Reschedule reminders for an updated meeting"""
        try:
            # Cancel existing reminders
            await self._cancel_reminders(meeting.id)
            
            # Schedule new reminders
            await self._schedule_reminders(meeting)
        except Exception as e:
            logger.error(f"Error rescheduling reminders: {str(e)}")
    
    async def _cancel_reminders(self, meeting_id: str):
        """Cancel scheduled reminders for a meeting"""
        try:
            # In production, this would cancel scheduled jobs/notifications
            # For now, just log the action
            logger.info(f"Cancelled reminders for meeting {meeting_id}")
        except Exception as e:
            logger.error(f"Error cancelling reminders: {str(e)}")
    
    async def _notify_participants(self, meeting: Meeting, participants: List[str]):
        """Send notifications to meeting participants"""
        try:
            for participant_id in participants:
                await NotificationService.send_notification(
                    user_id=participant_id,
                    recipient=participant_id,
                    message=f"You have been invited to meeting '{meeting.title}' on {meeting.start_time}",
                    channel="in_app",
                    priority="medium",
                    metadata={
                        "meeting_id": meeting.id,
                        "notification_type": "meeting_invitation"
                    }
                )
        except Exception as e:
            logger.error(f"Error notifying participants: {str(e)}")
    
    async def _notify_schedule_changes(self, meeting: Meeting, changes: List[str]):
        """Notify participants of schedule changes"""
        try:
            changes_text = "\n".join(changes)
            await NotificationService.send_notification(
                user_id=meeting.organizer_id,
                recipient=meeting.organizer_id,
                message=f"Meeting '{meeting.title}' has been updated:\n{changes_text}",
                channel="in_app",
                priority="medium",
                metadata={
                    "meeting_id": meeting.id,
                    "notification_type": "schedule_change"
                }
            )
        except Exception as e:
            logger.error(f"Error notifying schedule changes: {str(e)}")
    
    async def _notify_cancellation(self, meeting: Meeting, reason: Optional[str]):
        """Notify participants of meeting cancellation"""
        try:
            message = f"Meeting '{meeting.title}' has been cancelled"
            if reason:
                message += f". Reason: {reason}"
            
            await NotificationService.send_notification(
                user_id=meeting.organizer_id,
                recipient=meeting.organizer_id,
                message=message,
                channel="in_app",
                priority="high",
                metadata={
                    "meeting_id": meeting.id,
                    "notification_type": "meeting_cancelled",
                    "reason": reason
                }
            )
        except Exception as e:
            logger.error(f"Error notifying cancellation: {str(e)}")

# Global instance
calendar_service = CalendarService()
