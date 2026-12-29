from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from ..middleware.auth import get_current_user, JWTPayload
from ..middleware.rbac import require_permission, Permission
from ..services.data_processing import data_processing_service
from ..database.connection import get_db_context
from ..models.meeting import Meeting
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

class TranscriptProcessing(BaseModel):
    raw_transcript: str

class SpeakerIdentification(BaseModel):
    participants: List[Dict[str, Any]]


def _ensure_meeting_access(meeting_id: str, current_user: JWTPayload) -> Meeting:
    """
    Helper to load a meeting and enforce basic client/role-based access.
    Admins can access all meetings; other users must match on client_id.
    """
    with get_db_context() as db:
        meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
        if not meeting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found",
            )

        if current_user.role != "admin" and current_user.client_id != meeting.client_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this meeting",
            )

        # Return the detached instance for callers that only need read access
        return meeting

@router.post("/process-transcript/{meeting_id}")
async def process_transcript(
    meeting_id: str,
    transcript_data: TranscriptProcessing,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Process and clean raw transcript data"""
    try:
        # Check permissions and meeting access
        _ensure_meeting_access(meeting_id, current_user)
        if current_user.role not in ["organizer", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organizers and admins can process transcripts",
            )
        
        result = await data_processing_service.process_transcript(
            meeting_id=meeting_id,
            raw_transcript=transcript_data.raw_transcript
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Transcript processed successfully",
                "data": result
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing transcript: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process transcript: {str(e)}"
        )

@router.post("/identify-speakers/{meeting_id}")
async def identify_speakers(
    meeting_id: str,
    speaker_data: SpeakerIdentification,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Identify and label speakers in transcript"""
    try:
        # Check permissions and meeting access
        _ensure_meeting_access(meeting_id, current_user)
        if current_user.role not in ["organizer", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organizers and admins can identify speakers",
            )
        
        result = await data_processing_service.identify_speakers(
            meeting_id=meeting_id,
            participants=speaker_data.participants
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Speakers identified successfully",
                "data": result
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error identifying speakers: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to identify speakers: {str(e)}"
        )

@router.post("/extract-insights/{meeting_id}")
async def extract_meeting_insights(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Extract insights and metadata from meeting data"""
    try:
        _ensure_meeting_access(meeting_id, current_user)
        result = await data_processing_service.extract_meeting_insights(meeting_id)
        
        if result["success"]:
            return {
                "success": True,
                "message": "Meeting insights extracted successfully",
                "data": result
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error extracting meeting insights: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to extract meeting insights: {str(e)}"
        )

@router.get("/validate/{meeting_id}")
async def validate_meeting_data(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Validate and quality check meeting data"""
    try:
        _ensure_meeting_access(meeting_id, current_user)
        result = await data_processing_service.validate_meeting_data(meeting_id)
        
        if result["success"]:
            return {
                "success": True,
                "message": "Meeting data validation completed",
                "data": result
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating meeting data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate meeting data: {str(e)}"
        )

@router.post("/clean-transcript")
async def clean_transcript(
    raw_transcript: str = Query(..., description="Raw transcript text to clean"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Clean raw transcript text"""
    try:
        cleaned = await data_processing_service._clean_transcript(raw_transcript)
        
        return {
            "success": True,
            "message": "Transcript cleaned successfully",
            "data": {
                "original_length": len(raw_transcript),
                "cleaned_length": len(cleaned),
                "cleaned_transcript": cleaned
            }
        }
        
    except Exception as e:
        logger.error(f"Error cleaning transcript: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clean transcript: {str(e)}"
        )


@router.post("/run-pipeline/{meeting_id}")
async def run_pipeline(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user),
):
    """
    Run the full AI pipeline for a meeting:
    tags → summary → action items → embeddings.
    """
    try:
        # Only organizers and admins can trigger the pipeline
        _ensure_meeting_access(meeting_id, current_user)
        if current_user.role not in ["organizer", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organizers and admins can run the AI pipeline",
            )

        result = await data_processing_service.run_ai_pipeline(meeting_id)
        if result.get("success"):
            return {
                "success": True,
                "message": "AI pipeline completed successfully",
                "data": result,
            }

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error", "Pipeline failed"),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error running AI pipeline: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to run AI pipeline: {str(e)}",
        )


@router.get("/pipeline-status/{meeting_id}")
async def get_pipeline_status(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user),
):
    """Get the stored AI pipeline status for a meeting."""
    try:
        _ensure_meeting_access(meeting_id, current_user)
        result = await data_processing_service.get_pipeline_status(meeting_id)
        if result.get("success"):
            return result

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error", "Unable to get pipeline status"),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting pipeline status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get pipeline status: {str(e)}",
        )

@router.get("/processing-stats")
async def get_processing_stats(
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get data processing statistics"""
    try:
        from ..database.connection import get_db_context
        from ..models.meeting import Meeting
        from ..models.transcript import Transcript
        
        with get_db_context() as db:
            # Get basic stats
            total_meetings = db.query(Meeting).count()
            meetings_with_transcripts = db.query(Meeting).join(Transcript).distinct().count()
            total_transcript_segments = db.query(Transcript).count()
            
            # Get processing quality stats
            empty_segments = db.query(Transcript).filter(
                Transcript.text == "" or Transcript.text.is_(None)
            ).count()
            
            segments_with_speakers = db.query(Transcript).filter(
                Transcript.speaker_label.isnot(None)
            ).count()
            
            return {
                "success": True,
                "data": {
                    "total_meetings": total_meetings,
                    "meetings_with_transcripts": meetings_with_transcripts,
                    "total_transcript_segments": total_transcript_segments,
                    "empty_segments": empty_segments,
                    "segments_with_speakers": segments_with_speakers,
                    "processing_quality": {
                        "transcript_coverage": (meetings_with_transcripts / total_meetings * 100) if total_meetings > 0 else 0,
                        "speaker_identification_rate": (segments_with_speakers / total_transcript_segments * 100) if total_transcript_segments > 0 else 0,
                        "data_quality_score": ((total_transcript_segments - empty_segments) / total_transcript_segments * 100) if total_transcript_segments > 0 else 0
                    }
                }
            }
            
    except Exception as e:
        logger.error(f"Error getting processing stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get processing stats: {str(e)}"
        )
