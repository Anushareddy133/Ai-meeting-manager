from fastapi import APIRouter, HTTPException, Depends, status, Query
from typing import Optional, List
import logging
import traceback
import json
from ..services.meetings import MeetingService
from ..types.schemas import MeetingCreate, MeetingUpdate, ParticipantCreate, ParticipantUpdate
from ..middleware.auth import get_current_user, JWTPayload
from ..database.connection import get_db_context
from ..models.summary import Summary
from ..models.tag import Tag
from ..models.transcript import Transcript
from ..models.user import User
from ..services.security import log_audit_event

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/", response_model=dict)
async def create_meeting(
    meeting_data: MeetingCreate,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Create a new meeting"""
    try:
        # Check if user has access to create meetings for this client
        if current_user.role != "admin" and current_user.client_id != meeting_data.client_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this client"
            )
        
        meeting = await MeetingService.create_meeting(meeting_data)
        # Convert SQLAlchemy model to dict for serialization
        meeting_dict = {
            "id": meeting.id,
            "title": meeting.title,
            "description": meeting.description,
            "start_time": meeting.start_time.isoformat(),
            "end_time": meeting.end_time.isoformat(),
            "organizer_id": meeting.organizer_id,
            "client_id": meeting.client_id,
            "platform_link": meeting.platform_link,
            "status": meeting.status,
            "created_at": meeting.created_at.isoformat(),
            "updated_at": meeting.updated_at.isoformat()
        }
        
        # Log audit event
        await log_audit_event(
            user_id=current_user.user_id,
            action="create_meeting",
            resource_type="meeting",
            resource_id=meeting.id,
            details={"title": meeting.title, "client_id": meeting.client_id},
            success=True
        )
        
        return {"meeting": meeting_dict}
    except ValueError as e:
        # Handle validation errors (e.g., unregistered participant email)
        await log_audit_event(
            user_id=current_user.user_id,
            action="create_meeting_failed",
            resource_type="meeting",
            details={"error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        await log_audit_event(
            user_id=current_user.user_id,
            action="create_meeting_error",
            resource_type="meeting",
            details={"error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create meeting: {str(e)}"
        )

@router.get("/", response_model=dict)
async def get_meetings(
    client_id: Optional[str] = Query(None),
    organizer_id: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    meeting_status: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    tags: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get meetings with filters"""
    try:
        filters = {
            "client_id": client_id,
            "organizer_id": organizer_id,
            "from": from_date,
            "to": to_date,
            "status": meeting_status,
            "search": search,
            "tags": tags.split(",") if tags else None,
            "page": page,
            "limit": limit
        }
        
        # Filter by client if user is not admin
        if current_user.role != "admin" and current_user.client_id:
            filters["client_id"] = current_user.client_id
        
        # For non-admin users, also filter by organizer to show only their own meetings
        if current_user.role != "admin":
            filters["organizer_id"] = current_user.user_id
        
        result = await MeetingService.get_meetings_with_pagination(filters)
        return result
    except HTTPException:
        raise
    except Exception as e:
        # Log the full error with traceback
        error_msg = f"Error getting meetings: {str(e)}"
        logger.error(error_msg, exc_info=True)
        logger.error(f"Traceback: {traceback.format_exc()}")
        logger.error(f"Filters: {filters}")
        logger.error(f"Current user: {current_user.user_id}, role: {current_user.role}, client_id: {current_user.client_id}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get meetings: {str(e)}"
        )

@router.get("/{meeting_id}", response_model=dict)
async def get_meeting(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get meeting by ID with additional data"""
    try:
        meeting = await MeetingService.get_meeting_by_id(meeting_id)
        if not meeting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found"
            )
        
        # Check access permissions
        if current_user.role != "admin" and current_user.client_id != meeting.client_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this meeting"
            )
        
        # Get additional data
        participants_raw = await MeetingService.get_meeting_participants(meeting_id)
        
        # Convert participants to list of dictionaries
        participants = []
        for participant in participants_raw:
            participants.append({
                "id": participant.id,
                "meeting_id": participant.meeting_id,
                "name": participant.name,
                "email": participant.email,
                "is_speaker": participant.is_speaker,
                "attended": getattr(participant, 'attended', None),
                "role": getattr(participant, 'role', None),
                "created_at": participant.created_at.isoformat() if hasattr(participant, 'created_at') and participant.created_at else None
            })
        
        with get_db_context() as db:
            # Get summary
            summary = db.query(Summary).filter(
                Summary.meeting_id == meeting_id
            ).order_by(Summary.created_at.desc()).first()
            
            # Get tags
            tags = db.query(Tag).filter(Tag.meeting_id == meeting_id).all()
            
            # Get transcripts
            transcripts = db.query(Transcript).filter(
                Transcript.meeting_id == meeting_id
            ).order_by(Transcript.start_time).all()
            
            # Get recordings
            from ..models.recording import Recording
            recordings = db.query(Recording).filter(
                Recording.meeting_id == meeting_id
            ).all()
        
        # Get organizer name
        organizer = db.query(User).filter(User.id == meeting.organizer_id).first()
        organizer_name = organizer.name if organizer else "Unknown"
        
        # Get participant count
        participant_count = len(participants_raw)
        
        # Convert meeting to dictionary for serialization
        meeting_dict = {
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
        }
        
        # Convert summary to dictionary if exists
        summary_dict = None
        if summary:
            # Parse action_items if it's a JSON string
            action_items = None
            if summary.action_items:
                try:
                    if isinstance(summary.action_items, str):
                        action_items = json.loads(summary.action_items)
                    else:
                        action_items = summary.action_items
                except (json.JSONDecodeError, TypeError):
                    logger.warning(f"Failed to parse action_items for summary {summary.id}")
                    action_items = []
            
            summary_dict = {
                "id": summary.id,
                "meeting_id": summary.meeting_id,
                "model_version": summary.model_version,
                "summary_short": summary.summary_short,
                "summary_long": summary.summary_long,
                "action_items": action_items,
                "created_at": summary.created_at.isoformat()
            }
        
        # Convert tags to list of dictionaries
        tags_list = []
        for tag in tags:
            tags_list.append({
                "id": tag.id,
                "tag_name": tag.tag_name,  # Use tag_name to match frontend interface
                "meeting_id": tag.meeting_id,
                "score": float(tag.score) if tag.score else 1.0,
                "source": tag.source,
                "created_by": tag.created_by,
                "created_at": tag.created_at.isoformat()
            })
        
        # Convert transcripts to list of dictionaries
        transcripts_list = []
        for transcript in transcripts:
            transcripts_list.append({
                "id": transcript.id,
                "meeting_id": transcript.meeting_id,
                "speaker_label": transcript.speaker_label,
                "start_time": transcript.start_time,
                "end_time": transcript.end_time,
                "text": transcript.text,
                "confidence": transcript.confidence,
                "chunk_index": transcript.chunk_index,
                "created_at": transcript.created_at.isoformat()
            })
        
        # Convert recordings to list of dictionaries
        recordings_list = []
        for recording in recordings:
            recordings_list.append({
                "id": recording.id,
                "meeting_id": recording.meeting_id,
                "file_name": getattr(recording, 'file_name', None),
                "file_type": getattr(recording, 'file_type', None),
                "file_size": getattr(recording, 'file_size_bytes', None),
                "local_path": recording.local_path,
                "s3_url": getattr(recording, 's3_url', None),
                "duration_seconds": getattr(recording, 'duration_seconds', None),
                "uploaded_at": recording.uploaded_at.isoformat() if recording.uploaded_at else None
            })
        
        return {
            "success": True,
            "meeting": meeting_dict,
            "participants": participants,
            "summary": summary_dict,
            "tags": tags_list,
            "transcripts": transcripts_list,
            "recordings": recordings_list
        }
    except HTTPException:
        raise
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error getting meeting {meeting_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get meeting: {str(e)}"
        )

@router.put("/{meeting_id}", response_model=dict)
async def update_meeting(
    meeting_id: str,
    updates: MeetingUpdate,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Update meeting"""
    try:
        # Check if meeting exists and user has access
        existing_meeting = await MeetingService.get_meeting_by_id(meeting_id)
        if not existing_meeting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found"
            )
        
        if current_user.role != "admin" and current_user.client_id != existing_meeting.client_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this meeting"
            )
        
        meeting = await MeetingService.update_meeting(meeting_id, updates)
        
        # Log audit event
        await log_audit_event(
            user_id=current_user.user_id,
            action="update_meeting",
            resource_type="meeting",
            resource_id=meeting_id,
            details={"updated_fields": list(updates.dict(exclude_unset=True).keys()) if hasattr(updates, 'dict') else list(updates.keys())},
            success=True
        )
        
        return {"meeting": meeting}
    except HTTPException:
        raise
    except Exception as e:
        await log_audit_event(
            user_id=current_user.user_id,
            action="update_meeting_error",
            resource_type="meeting",
            resource_id=meeting_id,
            details={"error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update meeting"
        )

@router.delete("/{meeting_id}", response_model=dict)
async def delete_meeting(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Delete meeting"""
    try:
        # Check if meeting exists and user has access
        existing_meeting = await MeetingService.get_meeting_by_id(meeting_id)
        if not existing_meeting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found"
            )
        
        if current_user.role != "admin" and current_user.client_id != existing_meeting.client_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this meeting"
            )
        
        deleted = await MeetingService.delete_meeting(meeting_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found"
            )
        
        # Log audit event
        await log_audit_event(
            user_id=current_user.user_id,
            action="delete_meeting",
            resource_type="meeting",
            resource_id=meeting_id,
            details={"title": existing_meeting.title if existing_meeting else None},
            success=True
        )
        
        return {"message": "Meeting deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        await log_audit_event(
            user_id=current_user.user_id,
            action="delete_meeting_error",
            resource_type="meeting",
            resource_id=meeting_id,
            details={"error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete meeting"
        )

@router.post("/{meeting_id}/participants", response_model=dict)
async def add_participant(
    meeting_id: str,
    participant: ParticipantCreate,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Add participant to meeting"""
    try:
        # Check if meeting exists and user has access
        meeting = await MeetingService.get_meeting_by_id(meeting_id)
        if not meeting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found"
            )
        
        if current_user.role != "admin" and current_user.client_id != meeting.client_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this meeting"
            )
        
        new_participant = MeetingService.add_participant(meeting_id, participant.dict())
        return {"participant": new_participant}
    except ValueError as e:
        # Handle validation errors (e.g., unregistered participant email)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to add participant"
        )

@router.put("/{meeting_id}/participants/{participant_id}", response_model=dict)
async def update_participant(
    meeting_id: str,
    participant_id: str,
    updates: ParticipantUpdate,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Update participant"""
    try:
        # Check if meeting exists and user has access
        meeting = await MeetingService.get_meeting_by_id(meeting_id)
        if not meeting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found"
            )
        
        if current_user.role != "admin" and current_user.client_id != meeting.client_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this meeting"
            )
        
        participant = await MeetingService.update_participant(participant_id, updates.dict(exclude_unset=True))
        if not participant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Participant not found"
            )
        
        return {"participant": participant}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update participant"
        )

@router.get("/users/search")
async def search_users(
    email: str = Query(..., description="Email to search for"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Search for users by email to validate participants"""
    try:
        with get_db_context() as db:
            user = db.query(User).filter(User.email == email).first()
            if user:
                return {
                    "found": True,
                    "user": {
                        "id": user.id,
                        "name": user.name,
                        "email": user.email,
                        "role": user.role
                    }
                }
            else:
                return {
                    "found": False,
                    "message": f"Email {email} is not registered. Only registered users can be added as participants."
                }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to search users: {str(e)}"
        )

@router.delete("/{meeting_id}/participants/{participant_id}", response_model=dict)
async def delete_participant(
    meeting_id: str,
    participant_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Delete participant"""
    try:
        # Check if meeting exists and user has access
        meeting = await MeetingService.get_meeting_by_id(meeting_id)
        if not meeting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found"
            )
        
        if current_user.role != "admin" and current_user.client_id != meeting.client_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this meeting"
            )
        
        deleted = await MeetingService.delete_participant(participant_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Participant not found"
            )
        
        return {"message": "Participant deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete participant"
        )
