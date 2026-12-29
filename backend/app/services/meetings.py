from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import logging
import traceback
import json
from ..database.connection import get_db_context
from ..models.meeting import Meeting
from ..models.participant import Participant
from ..models.client import Client
from ..models.user import User
from ..types.schemas import MeetingCreate, MeetingUpdate, ParticipantCreate, ParticipantUpdate
from ..services.billing import billing_service
from ..services.zoom_integration import zoom_integration_service

logger = logging.getLogger(__name__)

class MeetingService:
    @staticmethod
    async def create_meeting(meeting_data: MeetingCreate) -> Meeting:
        """Create a new meeting, optionally creating a Zoom meeting"""
        with get_db_context() as db:
            # Initialize metadata
            metadata = {
                "meeting_platform": "zoom" if meeting_data.create_zoom_meeting else "other",
            }
            platform_link = meeting_data.platform_link

            # Create Zoom meeting if requested
            zoom_meeting_id = None
            if meeting_data.create_zoom_meeting:
                try:
                    # Calculate duration in minutes
                    duration = int((meeting_data.end_time - meeting_data.start_time).total_seconds() / 60)
                    if duration <= 0:
                        duration = 60  # Default to 60 minutes
                    
                    zoom_result = await zoom_integration_service.create_zoom_meeting(
                        user_id=meeting_data.organizer_id,
                        topic=meeting_data.title,
                        start_time=meeting_data.start_time,
                        duration_minutes=duration,
                        settings={
                            "agenda": meeting_data.description or "",
                        }
                    )
                    
                    if zoom_result.get("success"):
                        platform_link = zoom_result.get("join_url")
                        zoom_meeting_id = zoom_result.get("meeting_id")
                        metadata["zoom_meeting_id"] = zoom_meeting_id
                        metadata["zoom_start_url"] = zoom_result.get("start_url")
                        metadata["zoom_password"] = zoom_result.get("password")
                        logger.info(f"Created Zoom meeting {zoom_meeting_id} for meeting {meeting_data.title}")
                    else:
                        logger.warning(f"Failed to create Zoom meeting: {zoom_result.get('error')}")
                        # Continue with meeting creation even if Zoom fails
                except Exception as e:
                    logger.error(f"Error creating Zoom meeting: {str(e)}", exc_info=True)
                    # Continue with meeting creation even if Zoom fails

            meeting = Meeting(
                title=meeting_data.title,
                description=meeting_data.description,
                start_time=meeting_data.start_time,
                end_time=meeting_data.end_time,
                organizer_id=meeting_data.organizer_id,
                client_id=meeting_data.client_id,
                platform_link=platform_link,
                metadata_json=json.dumps(metadata),
            )
            
            db.add(meeting)
            db.commit()
            db.refresh(meeting)
            
            # Add participants
            for participant_data in meeting_data.participants:
                # Validate that the email belongs to a registered user
                email = participant_data.get("email")
                if email:
                    user = db.query(User).filter(User.email == email).first()
                    if not user:
                        raise ValueError(f"Email {email} is not registered. Only registered users can be added as participants.")
                
                participant = Participant(
                    meeting_id=meeting.id,
                    name=participant_data["name"],
                    email=participant_data.get("email"),
                    is_speaker=participant_data.get("is_speaker", False)
                )
                db.add(participant)
            
            db.commit()
            
            # Track usage for billing
            try:
                await billing_service.track_usage(
                    user_id=meeting_data.organizer_id,
                    client_id=meeting_data.client_id,
                    usage_type="meeting_attended",
                    quantity=1,
                    meeting_id=meeting.id,
                    metadata={"action": "meeting_created", "title": meeting_data.title}
                )
            except Exception as e:
                # Log error but don't fail meeting creation
                print(f"Failed to track usage for meeting {meeting.id}: {e}")
            
            # Return a fresh copy of the meeting to avoid session binding issues
            meeting_id = meeting.id
            fresh_meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
            return fresh_meeting
    
    @staticmethod
    async def get_meetings(db_session, client_id: Optional[str] = None, organizer_id: Optional[str] = None, 
                          limit: int = 10, offset: int = 0, **filters) -> List[Meeting]:
        """Get meetings with filters - returns list of meetings"""
        query = db_session.query(Meeting)
        
        # Apply filters
        if client_id:
            query = query.filter(Meeting.client_id == client_id)
        
        if organizer_id:
            query = query.filter(Meeting.organizer_id == organizer_id)
        
        if filters.get("from"):
            from_date = datetime.fromisoformat(filters["from"].replace("Z", "+00:00"))
            query = query.filter(Meeting.start_time >= from_date)
        
        if filters.get("to"):
            to_date = datetime.fromisoformat(filters["to"].replace("Z", "+00:00"))
            query = query.filter(Meeting.start_time <= to_date)
        
        if filters.get("tags"):
            # This would require a join with tags table
            pass
        
        # Apply pagination
        meetings = query.offset(offset).limit(limit).all()
        return meetings
    
    @staticmethod
    async def get_meetings_with_pagination(filters: Dict[str, Any]) -> Dict[str, Any]:
        """Get meetings with filters and pagination info"""
        try:
            logger.info(f"Getting meetings with filters: {filters}")
            with get_db_context() as db:
                query = db.query(Meeting)
                
                # Apply filters
                if filters.get("client_id"):
                    query = query.filter(Meeting.client_id == filters["client_id"])
                    logger.debug(f"Filtered by client_id: {filters['client_id']}")
                
                if filters.get("organizer_id"):
                    query = query.filter(Meeting.organizer_id == filters["organizer_id"])
                    logger.debug(f"Filtered by organizer_id: {filters['organizer_id']}")
                
                if filters.get("from"):
                    from_date = datetime.fromisoformat(filters["from"].replace("Z", "+00:00"))
                    query = query.filter(Meeting.start_time >= from_date)
                    logger.debug(f"Filtered by from_date: {from_date}")
                
                if filters.get("to"):
                    to_date = datetime.fromisoformat(filters["to"].replace("Z", "+00:00"))
                    query = query.filter(Meeting.start_time <= to_date)
                    logger.debug(f"Filtered by to_date: {to_date}")
                
                if filters.get("status"):
                    query = query.filter(Meeting.status == filters["status"])
                    logger.debug(f"Filtered by status: {filters['status']}")
                
                if filters.get("search"):
                    search_term = f"%{filters['search']}%"
                    query = query.filter(
                        (Meeting.title.ilike(search_term)) |
                        (Meeting.description.ilike(search_term))
                    )
                    logger.debug(f"Filtered by search: {filters['search']}")
                
                if filters.get("tags"):
                    # This would require a join with tags table
                    pass
                
                # Pagination
                page = filters.get("page", 1)
                limit = filters.get("limit", 10)
                offset = (page - 1) * limit
                
                logger.debug(f"Executing query count...")
                total = query.count()
                logger.debug(f"Total meetings found: {total}")
                
                logger.debug(f"Fetching meetings with offset={offset}, limit={limit}")
                meetings = query.offset(offset).limit(limit).all()
                logger.debug(f"Retrieved {len(meetings)} meetings")
                
                # Convert meetings to dictionaries for serialization
                meetings_data = []
                for meeting in meetings:
                    try:
                        # Get organizer name
                        organizer = db.query(User).filter(User.id == meeting.organizer_id).first()
                        organizer_name = organizer.name if organizer else "Unknown"
                        
                        # Get participant count
                        participant_count = db.query(Participant).filter(Participant.meeting_id == meeting.id).count()
                        
                        meetings_data.append({
                            "id": meeting.id,
                            "title": meeting.title,
                            "description": meeting.description,
                            "start_time": meeting.start_time.isoformat(),
                            "end_time": meeting.end_time.isoformat(),
                            "organizer_id": meeting.organizer_id,
                            "organizer_name": organizer_name,
                            "client_id": meeting.client_id,
                            "platform_link": meeting.platform_link,
                            "status": meeting.status,
                            "participant_count": participant_count,
                            "created_at": meeting.created_at.isoformat(),
                            "updated_at": meeting.updated_at.isoformat()
                        })
                    except Exception as e:
                        logger.error(f"Error processing meeting {meeting.id}: {str(e)}", exc_info=True)
                        # Continue with other meetings
                        continue
                
                logger.info(f"Successfully retrieved {len(meetings_data)} meetings")
                return {
                    "success": True,
                    "meetings": meetings_data,
                    "total": total,
                    "page": page,
                    "limit": limit,
                    "pages": (total + limit - 1) // limit
                }
        except Exception as e:
            error_msg = f"Error in get_meetings_with_pagination: {str(e)}"
            logger.error(error_msg, exc_info=True)
            logger.error(f"Full traceback:\n{traceback.format_exc()}")
            logger.error(f"Filters that caused error: {filters}")
            raise
    
    @staticmethod
    async def get_meetings_count(db_session, client_id: Optional[str] = None, organizer_id: Optional[str] = None, **filters) -> int:
        """Get count of meetings with filters"""
        query = db_session.query(Meeting)
        
        # Apply filters
        if client_id:
            query = query.filter(Meeting.client_id == client_id)
        
        if organizer_id:
            query = query.filter(Meeting.organizer_id == organizer_id)
        
        if filters.get("from"):
            from_date = datetime.fromisoformat(filters["from"].replace("Z", "+00:00"))
            query = query.filter(Meeting.start_time >= from_date)
        
        if filters.get("to"):
            to_date = datetime.fromisoformat(filters["to"].replace("Z", "+00:00"))
            query = query.filter(Meeting.start_time <= to_date)
        
        if filters.get("tags"):
            # This would require a join with tags table
            pass
        
        return query.count()
    
    @staticmethod
    async def get_meeting_by_id(meeting_id: str) -> Optional[Meeting]:
        """Get meeting by ID"""
        with get_db_context() as db:
            return db.query(Meeting).filter(Meeting.id == meeting_id).first()
    
    @staticmethod
    async def update_meeting(meeting_id: str, updates: MeetingUpdate) -> Optional[Meeting]:
        """Update meeting"""
        with get_db_context() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
            if not meeting:
                return None
            
            for key, value in updates.dict(exclude_unset=True).items():
                if hasattr(meeting, key) and value is not None:
                    setattr(meeting, key, value)
            
            meeting.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(meeting)
            return meeting
    
    @staticmethod
    async def delete_meeting(meeting_id: str) -> bool:
        """Delete meeting"""
        with get_db_context() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
            if not meeting:
                return False
            
            db.delete(meeting)
            db.commit()
            return True
    
    @staticmethod
    async def get_meeting_participants(meeting_id: str) -> List[Participant]:
        """Get meeting participants"""
        with get_db_context() as db:
            return db.query(Participant).filter(Participant.meeting_id == meeting_id).all()
    
    @staticmethod
    def add_participant(meeting_id: str, participant_data: Dict[str, Any]) -> Participant:
        """Add participant to meeting"""
        with get_db_context() as db:
            # Validate that the email belongs to a registered user
            email = participant_data.get("email")
            if email:
                user = db.query(User).filter(User.email == email).first()
                if not user:
                    raise ValueError(f"Email {email} is not registered. Only registered users can be added as participants.")
            
            participant = Participant(
                meeting_id=meeting_id,
                name=participant_data["name"],
                email=participant_data.get("email"),
                is_speaker=participant_data.get("is_speaker", False)
            )
            
            db.add(participant)
            db.commit()
            db.refresh(participant)
            return participant
    
    @staticmethod
    async def update_participant(participant_id: str, updates: Dict[str, Any]) -> Optional[Participant]:
        """Update participant"""
        with get_db_context() as db:
            participant = db.query(Participant).filter(Participant.id == participant_id).first()
            if not participant:
                return None
            
            for key, value in updates.items():
                if hasattr(participant, key) and value is not None:
                    setattr(participant, key, value)
            
            db.commit()
            db.refresh(participant)
            return participant
    
    @staticmethod
    async def delete_participant(participant_id: str) -> bool:
        """Delete participant"""
        with get_db_context() as db:
            participant = db.query(Participant).filter(Participant.id == participant_id).first()
            if not participant:
                return False
            
            db.delete(participant)
            db.commit()
            return True
