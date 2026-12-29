from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from typing import Optional, Dict, Any, List
from pydantic import BaseModel
from ..middleware.auth import get_current_user, JWTPayload
from ..middleware.rbac import require_permission, Permission
from ..services.ai_services import ai_services
from ..database.connection import get_db_context
from ..models.meeting import Meeting
from ..models.recording import Recording
import logging
from ..models.recording import Recording
# from app.models import recording

router = APIRouter()
logger = logging.getLogger(__name__)

# @router.post("/transcribe/{meeting_id}")
# async def transcribe_meeting(
#     meeting_id: str,
#     current_user: JWTPayload = Depends(get_current_user)
# ):
#     """Transcribe audio for a meeting"""
#     try:
#         # Check if meeting exists and user has access
#         with get_db_context() as db:
#             meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
#             if not meeting:
#                 raise HTTPException(
#                     status_code=status.HTTP_404_NOT_FOUND,
#                     detail="Meeting not found"
#                 )
            
#             # Check access permissions
#             if current_user.role != "admin" and current_user.client_id != meeting.client_id:
#                 raise HTTPException(
#                     status_code=status.HTTP_403_FORBIDDEN,
#                     detail="Access denied to this meeting"
#                 )
            
#             # Get latest recording file (audio or video)
            
#                 recording = db.query(Recording).filter(
#                 Recording.meeting_id == meeting_id,
#                 (Recording.local_path.like('%/audio/%')) |
#                 (Recording.local_path.like('%\\audio\\%')) |
#                 (Recording.local_path.like('%/video/%')) |
#                 (Recording.local_path.like('%\\video\\%'))
#             ).order_by(Recording.uploaded_at.desc()).first()

#             if not recording or not recording.local_path:
#                 raise HTTPException(
#                     status_code=status.HTTP_404_NOT_FOUND,
#                     detail="No recording found for this meeting"
#                 )
        
#         # Start transcription
#         result = await ai_services.transcribe_audio(recording.local_path, meeting_id)
        
#         if result["success"]:
#             return {
#                 "success": True,
#                 "message": "Transcription completed successfully",
#                 "meeting_id": meeting_id,
#                 "total_segments": result["total_segments"]
#             }
#         else:
#             raise HTTPException(
#                 status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#                 detail=f"Transcription failed: {result['error']}"
#             )
            
#     except HTTPException:
#         raise
#     except Exception as e:
#         logger.error(f"Error transcribing meeting: {str(e)}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail=f"Failed to transcribe meeting: {str(e)}"
#         )



@router.post("/transcribe/{meeting_id}")
async def transcribe_meeting(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Transcribe audio for a meeting"""
    try:
        with get_db_context() as db:
            # Check if meeting exists
            meeting = db.query(Meeting).filter(
                Meeting.id == meeting_id
            ).first()

            if not meeting:
                raise HTTPException(
                    status_code=404,
                    detail="Meeting not found"
                )

            # Check access permissions
            if current_user.role != "admin" and current_user.client_id != meeting.client_id:
                raise HTTPException(
                    status_code=403,
                    detail="Access denied to this meeting"
                )

            # Find latest recording
            recording = db.query(Recording).filter(
                Recording.meeting_id == meeting_id,
                Recording.local_path.isnot(None)
            ).order_by(
                Recording.uploaded_at.desc()
            ).first()

            if not recording or not recording.local_path:
                raise HTTPException(
                    status_code=404,
                    detail="No recording found for this meeting"
                )

            # Save the path before closing the database session
            file_path = recording.local_path

        # Start transcription
        result = await ai_services.transcribe_audio(
            file_path,
            meeting_id
        )

        if result["success"]:
            return {
                "success": True,
                "message": "Transcription completed successfully",
                "meeting_id": meeting_id,
                "total_segments": result["total_segments"]
            }

        raise HTTPException(
            status_code=500,
            detail=f"Transcription failed: {result['error']}"
        )

    except HTTPException:
        raise

    except Exception as e:
        logger.exception("Error transcribing meeting")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to transcribe meeting: {str(e)}"
        )


@router.post("/summarize/{meeting_id}")
async def summarize_meeting(
    meeting_id: str,
    style: str = Query("short", description="Summary style: short, long, or bullet"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Generate meeting summary"""
    try:
        # Check if meeting exists and user has access
        with get_db_context() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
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
        
        # Generate summary
        result = await ai_services.generate_summary(meeting_id, style)
        
        if result["success"]:
            return {
                "success": True,
                "message": "Summary generated successfully",
                "meeting_id": meeting_id,
                "summary_type": style,
                "summary": result["summary"]
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Summary generation failed: {result['error']}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating summary: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate summary: {str(e)}"
        )

@router.post("/action-items/{meeting_id}")
async def extract_action_items(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Extract action items from meeting"""
    try:
        # Check if meeting exists and user has access
        with get_db_context() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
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
        
        # Extract action items
        result = await ai_services.extract_action_items(meeting_id)
        
        if result["success"]:
            return {
                "success": True,
                "message": "Action items extracted successfully",
                "meeting_id": meeting_id,
                "action_items": result["action_items"],
                "total_items": result["total_items"]
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Action items extraction failed: {result['error']}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error extracting action items: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to extract action items: {str(e)}"
        )

@router.post("/auto-tags/{meeting_id}")
async def generate_automatic_tags(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Generate automatic tags for meeting"""
    try:
        # Check if meeting exists and user has access
        with get_db_context() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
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
        
        # Generate automatic tags
        result = await ai_services.generate_automatic_tags(meeting_id)
        
        if result["success"]:
            return {
                "success": True,
                "message": "Automatic tags generated successfully",
                "meeting_id": meeting_id,
                "tags": result["tags"],
                "total_tags": result["total_tags"]
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Tag generation failed: {result['error']}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating automatic tags: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate automatic tags: {str(e)}"
        )

@router.post("/search")
async def search_meetings(
    query: str = Query(..., description="Search query"),
    date_from: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    tags: Optional[str] = Query(None, description="Comma-separated tags to filter by"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Search meetings using AI"""
    try:
        # Prepare filters
        filters = {}
        if date_from:
            filters["date_from"] = date_from
        if date_to:
            filters["date_to"] = date_to
        if tags:
            filters["tags"] = [tag.strip() for tag in tags.split(",")]
        
        # Perform semantic search
        result = await ai_services.semantic_search(query, current_user.user_id, filters)
        
        if result["success"]:
            return {
                "success": True,
                "query": query,
                "results": result["results"],
                "total_results": result["total_results"]
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Search failed: {result['error']}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error searching meetings: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to search meetings: {str(e)}"
        )

class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[Dict[str, str]]] = None

@router.post("/meeting-chat/{meeting_id}")
async def chat_about_meeting(
    meeting_id: str,
    chat_request: ChatRequest = Body(...),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Chat about a meeting using transcript and summary as context"""
    try:
        # Check if meeting exists and user has access
        with get_db_context() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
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
        
        # Chat about meeting
        result = await ai_services.chat_about_meeting(
            meeting_id=meeting_id,
            user_message=chat_request.message,
            conversation_history=chat_request.conversation_history or []
        )
        
        if result["success"]:
            return {
                "success": True,
                "meeting_id": meeting_id,
                "response": result["response"]
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Chat failed: {result['error']}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error chatting about meeting: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to chat about meeting: {str(e)}"
        )
