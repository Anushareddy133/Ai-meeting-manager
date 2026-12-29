"""
Meeting service for managing meetings
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from ..database.connection import get_db_context
from ..models.meeting import Meeting
from ..models.participant import Participant
from ..models.recording import Recording
from ..models.transcript import Transcript
from ..models.summary import Summary
from ..models.tag import Tag
from ..models.user import User
from ..models.client import Client
from ..models.department import Department

logger = logging.getLogger(__name__)

class MeetingService:
    """Service for managing meetings"""
    
    def __init__(self):
        pass
    
    @staticmethod
    async def create_meeting(
        db_session,
        title: str,
        description: str,
        organizer_id: str,
        client_id: str,
        start_time: datetime,
        end_time: datetime,
        platform_link: Optional[str] = None,
        department_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new meeting"""
        try:
            with get_db_context() as db:
                # Validate organizer exists
                organizer = db.query(User).filter(User.id == organizer_id).first()
                if not organizer:
                    return {"success": False, "error": "Organizer not found"}
                
                # Validate client exists
                client = db.query(Client).filter(Client.id == client_id).first()
                if not client:
                    return {"success": False, "error": "Client not found"}
                
                # Validate department if provided
                if department_id:
                    department = db.query(Department).filter(Department.id == department_id).first()
                    if not department:
                        return {"success": False, "error": "Department not found"}
                
                # Create meeting
                meeting = Meeting(
                    title=title,
                    description=description,
                    organizer_id=organizer_id,
                    client_id=client_id,
                    department_id=department_id,
                    start_time=start_time,
                    end_time=end_time,
                    platform_link=platform_link,
                    status="scheduled"
                )
                
                db.add(meeting)
                db.commit()
                db.refresh(meeting)
                
                logger.info(f"Created meeting {meeting.id} for organizer {organizer_id}")
                return {
                    "success": True,
                    "meeting": {
                        "id": meeting.id,
                        "title": meeting.title,
                        "description": meeting.description,
                        "organizer_id": meeting.organizer_id,
                        "client_id": meeting.client_id,
                        "department_id": meeting.department_id,
                        "start_time": meeting.start_time.isoformat(),
                        "end_time": meeting.end_time.isoformat(),
                        "platform_link": meeting.platform_link,
                        "status": meeting.status,
                        "created_at": meeting.created_at.isoformat()
                    }
                }
        except Exception as e:
            logger.error(f"Error creating meeting: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_meeting(self, meeting_id: str) -> Dict[str, Any]:
        """Get a meeting by ID"""
        try:
            with get_db_context() as db:
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "error": "Meeting not found"}
                
                # Get participants
                participants = db.query(Participant).filter(
                    Participant.meeting_id == meeting_id
                ).all()
                
                # Get recordings
                recordings = db.query(Recording).filter(
                    Recording.meeting_id == meeting_id
                ).all()
                
                # Get transcripts
                transcripts = db.query(Transcript).filter(
                    Transcript.meeting_id == meeting_id
                ).all()
                
                # Get summaries
                summaries = db.query(Summary).filter(
                    Summary.meeting_id == meeting_id
                ).all()
                
                # Get tags
                tags = db.query(Tag).filter(
                    Tag.meeting_id == meeting_id
                ).all()
                
                return {
                    "success": True,
                    "meeting": {
                        "id": meeting.id,
                        "title": meeting.title,
                        "description": meeting.description,
                        "organizer_id": meeting.organizer_id,
                        "client_id": meeting.client_id,
                        "department_id": meeting.department_id,
                        "start_time": meeting.start_time.isoformat(),
                        "end_time": meeting.end_time.isoformat(),
                        "platform_link": meeting.platform_link,
                        "status": meeting.status,
                        "created_at": meeting.created_at.isoformat(),
                        "updated_at": meeting.updated_at.isoformat(),
                        "participants": [
                            {
                                "id": p.id,
                                "name": p.name,
                                "email": p.email,
                                "role": p.role,
                                "attended": p.attended
                            } for p in participants
                        ],
                        "recordings": [
                            {
                                "id": r.id,
                                "file_name": r.file_name,
                                "file_type": r.file_type,
                                "file_size": r.file_size,
                                "s3_url": r.s3_url,
                                "local_path": r.local_path
                            } for r in recordings
                        ],
                        "transcripts": [
                            {
                                "id": t.id,
                                "speaker_label": t.speaker_label,
                                "start_time": t.start_time,
                                "end_time": t.end_time,
                                "text": t.text,
                                "confidence": t.confidence
                            } for t in transcripts
                        ],
                        "summaries": [
                            {
                                "id": s.id,
                                "summary_text": s.summary_text,
                                "summary_type": s.summary_type,
                                "generated_by_user_id": s.generated_by_user_id
                            } for s in summaries
                        ],
                        "tags": [
                            {
                                "id": t.id,
                                "name": t.name,
                                "category": t.category,
                                "is_ai_generated": t.is_ai_generated,
                                "confidence": t.confidence
                            } for t in tags
                        ]
                    }
                }
        except Exception as e:
            logger.error(f"Error getting meeting: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def update_meeting(
        self,
        meeting_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        platform_link: Optional[str] = None,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update a meeting"""
        try:
            with get_db_context() as db:
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "error": "Meeting not found"}
                
                # Update fields
                if title is not None:
                    meeting.title = title
                if description is not None:
                    meeting.description = description
                if start_time is not None:
                    meeting.start_time = start_time
                if end_time is not None:
                    meeting.end_time = end_time
                if platform_link is not None:
                    meeting.platform_link = platform_link
                if status is not None:
                    meeting.status = status
                
                meeting.updated_at = datetime.utcnow()
                db.commit()
                db.refresh(meeting)
                
                logger.info(f"Updated meeting {meeting_id}")
                return {
                    "success": True,
                    "meeting": {
                        "id": meeting.id,
                        "title": meeting.title,
                        "description": meeting.description,
                        "start_time": meeting.start_time.isoformat(),
                        "end_time": meeting.end_time.isoformat(),
                        "platform_link": meeting.platform_link,
                        "status": meeting.status,
                        "updated_at": meeting.updated_at.isoformat()
                    }
                }
        except Exception as e:
            logger.error(f"Error updating meeting: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def delete_meeting(self, meeting_id: str) -> Dict[str, Any]:
        """Delete a meeting"""
        try:
            with get_db_context() as db:
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "error": "Meeting not found"}
                
                # Delete related records (cascade should handle this)
                db.delete(meeting)
                db.commit()
                
                logger.info(f"Deleted meeting {meeting_id}")
                return {"success": True, "message": "Meeting deleted successfully"}
        except Exception as e:
            logger.error(f"Error deleting meeting: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_meetings(
        self,
        client_id: Optional[str] = None,
        organizer_id: Optional[str] = None,
        department_id: Optional[str] = None,
        status: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        page: int = 1,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Get meetings with filters and pagination"""
        try:
            with get_db_context() as db:
                offset = (page - 1) * limit
                
                query = db.query(Meeting)
                
                # Apply filters
                if client_id:
                    query = query.filter(Meeting.client_id == client_id)
                if organizer_id:
                    query = query.filter(Meeting.organizer_id == organizer_id)
                if department_id:
                    query = query.filter(Meeting.department_id == department_id)
                if status:
                    query = query.filter(Meeting.status == status)
                if date_from:
                    query = query.filter(Meeting.start_time >= date_from)
                if date_to:
                    query = query.filter(Meeting.start_time <= date_to)
                
                meetings = query.order_by(Meeting.start_time.desc()).offset(offset).limit(limit).all()
                total_meetings = query.count()
                
                meeting_data = []
                for meeting in meetings:
                    meeting_data.append({
                        "id": meeting.id,
                        "title": meeting.title,
                        "description": meeting.description,
                        "organizer_id": meeting.organizer_id,
                        "client_id": meeting.client_id,
                        "department_id": meeting.department_id,
                        "start_time": meeting.start_time.isoformat(),
                        "end_time": meeting.end_time.isoformat(),
                        "platform_link": meeting.platform_link,
                        "status": meeting.status,
                        "created_at": meeting.created_at.isoformat()
                    })
                
                return {
                    "success": True,
                    "meetings": meeting_data,
                    "total_meetings": total_meetings,
                    "page": page,
                    "limit": limit,
                    "total_pages": (total_meetings + limit - 1) // limit
                }
        except Exception as e:
            logger.error(f"Error getting meetings: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def add_participant(
        self,
        meeting_id: str,
        name: str,
        email: str,
        role: str = "participant"
    ) -> Dict[str, Any]:
        """Add a participant to a meeting"""
        try:
            with get_db_context() as db:
                # Check if meeting exists
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "error": "Meeting not found"}
                
                # Check if participant already exists
                existing_participant = db.query(Participant).filter(
                    Participant.meeting_id == meeting_id,
                    Participant.email == email
                ).first()
                
                if existing_participant:
                    return {"success": False, "error": "Participant already exists"}
                
                # Create participant
                participant = Participant(
                    meeting_id=meeting_id,
                    name=name,
                    email=email,
                    role=role
                )
                
                db.add(participant)
                db.commit()
                db.refresh(participant)
                
                logger.info(f"Added participant {email} to meeting {meeting_id}")
                return {
                    "success": True,
                    "participant": {
                        "id": participant.id,
                        "name": participant.name,
                        "email": participant.email,
                        "role": participant.role
                    }
                }
        except Exception as e:
            logger.error(f"Error adding participant: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def update_participant_attendance(
        self,
        participant_id: str,
        attended: bool
    ) -> Dict[str, Any]:
        """Update participant attendance"""
        try:
            with get_db_context() as db:
                participant = db.query(Participant).filter(Participant.id == participant_id).first()
                if not participant:
                    return {"success": False, "error": "Participant not found"}
                
                participant.attended = attended
                db.commit()
                
                logger.info(f"Updated attendance for participant {participant_id}: {attended}")
                return {"success": True, "message": "Attendance updated successfully"}
        except Exception as e:
            logger.error(f"Error updating attendance: {str(e)}")
            return {"success": False, "error": str(e)}

# Global instance
meeting_service = MeetingService()
