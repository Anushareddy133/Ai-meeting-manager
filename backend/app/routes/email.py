from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from ..middleware.auth import get_current_user, JWTPayload
from ..services.email_service import EmailService

router = APIRouter(tags=["email"])

class EmailRequest(BaseModel):
    subject: str
    message: str
    html_message: Optional[str] = None

class MeetingEmailRequest(BaseModel):
    meeting_id: str
    subject: str
    message: str
    html_message: Optional[str] = None

class EmailResponse(BaseModel):
    success: bool
    message: str
    total_participants: Optional[int] = None
    successful_sends: Optional[int] = None
    failed_sends: Optional[int] = None
    results: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None

class TestEmailResponse(BaseModel):
    success: bool
    message: str
    config: Dict[str, Any]
    error: Optional[str] = None

@router.post("/test-connection", response_model=TestEmailResponse)
async def test_email_connection(
    current_user: JWTPayload = Depends(get_current_user)
):
    """
    Test email connection and configuration
    """
    try:
        email_service = EmailService()
        result = email_service.test_email_connection()
        
        if result["success"]:
            return TestEmailResponse(
                success=True,
                message="Email connection successful",
                config=result["config"]
            )
        else:
            return TestEmailResponse(
                success=False,
                message="Email connection failed",
                config=result["config"],
                error=result["error"]
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to test email connection: {str(e)}")

@router.post("/send-to-all-participants", response_model=EmailResponse)
async def send_email_to_all_participants(
    email_request: EmailRequest,
    current_user: JWTPayload = Depends(get_current_user)
):
    """
    Send email to all participants across all meetings
    """
    try:
        email_service = EmailService()
        result = await email_service.send_email_to_all_participants(
            subject=email_request.subject,
            message=email_request.message,
            html_message=email_request.html_message
        )
        
        if result["success"]:
            return EmailResponse(
                success=True,
                message=f"Emails sent successfully to {result['successful_sends']} out of {result['total_participants']} participants",
                total_participants=result["total_participants"],
                successful_sends=result["successful_sends"],
                failed_sends=result["failed_sends"],
                results=result["results"]
            )
        else:
            return EmailResponse(
                success=False,
                message="Failed to send emails",
                error=result["error"]
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send emails: {str(e)}")

@router.post("/send-to-meeting-participants", response_model=EmailResponse)
async def send_email_to_meeting_participants(
    email_request: MeetingEmailRequest,
    current_user: JWTPayload = Depends(get_current_user)
):
    """
    Send email to all participants of a specific meeting
    """
    try:
        email_service = EmailService()
        result = await email_service.send_email_to_participants(
            meeting_id=email_request.meeting_id,
            subject=email_request.subject,
            message=email_request.message,
            html_message=email_request.html_message
        )
        
        if result["success"]:
            return EmailResponse(
                success=True,
                message=f"Emails sent successfully to {result['successful_sends']} out of {result['total_participants']} participants",
                total_participants=result["total_participants"],
                successful_sends=result["successful_sends"],
                failed_sends=result["failed_sends"],
                results=result["results"]
            )
        else:
            return EmailResponse(
                success=False,
                message="Failed to send emails",
                error=result["error"]
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send emails: {str(e)}")

@router.get("/participants")
async def get_all_participants_with_emails(
    current_user: JWTPayload = Depends(get_current_user)
):
    """
    Get all participants with email addresses
    """
    try:
        from ..database.connection import get_db_context
        from ..models.participant import Participant
        from ..models.meeting import Meeting
        
        with get_db_context() as db:
            participants = db.query(Participant).filter(
                Participant.email.isnot(None),
                Participant.email != ""
            ).all()
            
            result = []
            for participant in participants:
                meeting = db.query(Meeting).filter(Meeting.id == participant.meeting_id).first()
                result.append({
                    "participant_id": participant.id,
                    "name": participant.name,
                    "email": participant.email,
                    "meeting_id": participant.meeting_id,
                    "meeting_title": meeting.title if meeting else "Unknown Meeting",
                    "is_speaker": participant.is_speaker,
                    "created_at": participant.created_at.isoformat()
                })
            
            return {
                "success": True,
                "total_participants": len(result),
                "participants": result
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get participants: {str(e)}")
