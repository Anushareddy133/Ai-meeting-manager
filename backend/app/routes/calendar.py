from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import RedirectResponse, HTMLResponse
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from datetime import datetime
import os
from urllib.parse import unquote
from ..middleware.auth import get_current_user, JWTPayload
from ..middleware.rbac import require_permission, Permission
from ..services.calendar import calendar_service
from ..services.zoom_integration import zoom_integration_service
from ..services.zoom_recording_sync import zoom_recording_sync_service
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

class MeetingSchedule(BaseModel):
    title: str
    description: Optional[str] = None
    client_id: str
    department_id: Optional[str] = None
    start_time: datetime
    end_time: datetime
    platform: str = "zoom"
    platform_link: Optional[str] = None
    participants: List[str] = []

class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    platform_link: Optional[str] = None

class MeetingCancellation(BaseModel):
    reason: Optional[str] = None


@router.get("/zoom/connect")
async def zoom_connect(current_user: JWTPayload = Depends(get_current_user)):
    """
    Start Zoom OAuth flow for the current user (organizer/admin).
    Returns the authorization URL for the frontend to redirect to.
    """
    if current_user.role not in ["organizer", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only organizers and admins can connect Zoom accounts",
        )

    result = await zoom_integration_service.get_authorization_url(
        state=f"user:{current_user.user_id}"
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result.get("error", "Zoom is not properly configured"),
        )

    return {
        "success": True,
        "auth_url": result["url"]
    }


@router.get("/zoom/callback")
async def zoom_callback(
    code: str,
    state: Optional[str] = None,
):
    """
    Zoom OAuth callback endpoint – exchanges the code for tokens and stores them.
    Note: This endpoint doesn't require authentication because Zoom redirects here
    without JWT tokens. We extract the user_id from the state parameter.
    """
    if not code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authorization code is required"
        )
    
    # Extract user_id from state parameter
    # State format: "user:{user_id}" (may be URL-encoded)
    user_id = None
    if state:
        # URL-decode the state parameter first
        decoded_state = unquote(state)
        logger.debug(f"Received state: {state}, decoded: {decoded_state}")
        
        if decoded_state.startswith("user:"):
            user_id = decoded_state.split(":", 1)[1]
        else:
            # Fallback: try to use state as user_id directly
            user_id = decoded_state
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid state parameter. User ID not found in state."
        )
    
    # Exchange code for tokens and store them
    result = await zoom_integration_service.handle_oauth_callback(
        code=code, user_id=user_id
    )
    
    if not result.get("success"):
        # Return error page that redirects to frontend
        error_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Zoom Connection Error</title>
            <meta http-equiv="refresh" content="3;url=http://localhost:3000/dashboard">
        </head>
        <body>
            <h1>Zoom Connection Failed</h1>
            <p>{result.get("error", "Failed to connect Zoom account")}</p>
            <p>Redirecting to dashboard...</p>
            <script>
                setTimeout(function() {{
                    window.location.href = "http://localhost:3000/dashboard";
                }}, 3000);
            </script>
        </body>
        </html>
        """
        return HTMLResponse(content=error_html, status_code=500)
    
    # Return success page that redirects to frontend
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
    success_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Zoom Connected</title>
        <meta http-equiv="refresh" content="2;url={frontend_url}/dashboard">
    </head>
    <body style="font-family: Arial, sans-serif; text-align: center; padding: 50px;">
        <h1 style="color: green;">✓ Zoom Account Connected Successfully!</h1>
        <p>Your Zoom account has been connected.</p>
        <p>Redirecting to dashboard...</p>
        <script>
            setTimeout(function() {{
                window.location.href = "{frontend_url}/dashboard";
            }}, 2000);
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=success_html, status_code=200)


@router.get("/zoom/status")
async def zoom_status(current_user: JWTPayload = Depends(get_current_user)):
    """Return whether the current user has a connected Zoom account."""
    status_payload = await zoom_integration_service.get_connection_status(
        current_user.user_id
    )
    return {"success": True, "status": status_payload}

@router.post("/schedule")
async def schedule_meeting(
    meeting_data: MeetingSchedule,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Schedule a new meeting with calendar integration"""
    try:
        # Check permissions
        if current_user.role not in ["organizer", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organizers and admins can schedule meetings"
            )
        
        # Validate meeting data
        if meeting_data.start_time >= meeting_data.end_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="End time must be after start time"
            )
        
        if meeting_data.start_time < datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot schedule meetings in the past"
            )
        
        # Schedule meeting
        result = await calendar_service.schedule_meeting(
            meeting_data=meeting_data.dict(),
            organizer_id=current_user.user_id
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Meeting scheduled successfully",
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
        logger.error(f"Error scheduling meeting: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to schedule meeting: {str(e)}"
        )

@router.put("/schedule/{meeting_id}")
async def update_meeting_schedule(
    meeting_id: str,
    updates: MeetingUpdate,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Update meeting schedule"""
    try:
        # Check permissions
        if current_user.role not in ["organizer", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organizers and admins can update meetings"
            )
        
        # Validate updates
        if updates.start_time and updates.end_time and updates.start_time >= updates.end_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="End time must be after start time"
            )
        
        # Update meeting
        result = await calendar_service.update_meeting_schedule(
            meeting_id=meeting_id,
            updates=updates.dict(exclude_unset=True)
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Meeting schedule updated successfully",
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
        logger.error(f"Error updating meeting schedule: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update meeting schedule: {str(e)}"
        )

@router.post("/cancel/{meeting_id}")
async def cancel_meeting(
    meeting_id: str,
    cancellation_data: MeetingCancellation,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Cancel a meeting"""
    try:
        # Check permissions
        if current_user.role not in ["organizer", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organizers and admins can cancel meetings"
            )
        
        # Cancel meeting
        result = await calendar_service.cancel_meeting(
            meeting_id=meeting_id,
            reason=cancellation_data.reason
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Meeting cancelled successfully",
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
        logger.error(f"Error cancelling meeting: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel meeting: {str(e)}"
        )

@router.get("/reminders/{meeting_id}")
async def get_meeting_reminders(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get scheduled reminders for a meeting"""
    try:
        result = await calendar_service.get_meeting_reminders(meeting_id)
        
        if result["success"]:
            return {
                "success": True,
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
        logger.error(f"Error getting meeting reminders: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get meeting reminders: {str(e)}"
        )

@router.get("/platforms")
async def get_platform_links(current_user: JWTPayload = Depends(get_current_user)):
    """Get available platform link templates"""
    try:
        result = await calendar_service.get_platform_links()
        
        if result["success"]:
            return {
                "success": True,
                "data": result
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
            
    except Exception as e:
        logger.error(f"Error getting platform links: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get platform links: {str(e)}"
        )

@router.post("/generate-link")
async def generate_platform_link(
    platform: str = Query(..., description="Platform name"),
    meeting_id: str = Query(..., description="Meeting ID"),
    custom_url: Optional[str] = Query(None, description="Custom URL for custom platform"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Generate platform-specific meeting link"""
    try:
        result = await calendar_service.generate_platform_link(
            platform=platform,
            meeting_id=meeting_id,
            custom_url=custom_url
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Platform link generated successfully",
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
        logger.error(f"Error generating platform link: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate platform link: {str(e)}"
        )

@router.get("/availability")
async def check_availability(
    start_time: datetime = Query(..., description="Start time"),
    end_time: datetime = Query(..., description="End time"),
    user_id: Optional[str] = Query(None, description="User ID to check availability for"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Check availability for meeting scheduling"""
    try:
        # Use current user if no user_id provided
        if not user_id:
            user_id = current_user.user_id
        
        # Check if user has conflicting meetings
        from ..database.connection import get_db_context
        from ..models.meeting import Meeting
        
        with get_db_context() as db:
            conflicting_meetings = db.query(Meeting).filter(
                Meeting.organizer_id == user_id,
                Meeting.status.in_(["scheduled", "in_progress"]),
                Meeting.start_time < end_time,
                Meeting.end_time > start_time
            ).all()
        
        if conflicting_meetings:
            return {
                "success": True,
                "available": False,
                "conflicts": [
                    {
                        "meeting_id": meeting.id,
                        "title": meeting.title,
                        "start_time": meeting.start_time.isoformat(),
                        "end_time": meeting.end_time.isoformat()
                    }
                    for meeting in conflicting_meetings
                ]
            }
        else:
            return {
                "success": True,
                "available": True,
                "conflicts": []
            }
            
    except Exception as e:
        logger.error(f"Error checking availability: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to check availability: {str(e)}"
        )

@router.post("/zoom/sync-recordings/{meeting_id}")
async def sync_meeting_recordings(
    meeting_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """
    Sync recordings for a specific meeting from Zoom.
    Downloads recordings and triggers AI processing.
    """
    try:
        if current_user.role not in ["organizer", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organizers and admins can sync recordings"
            )

        # Check meeting access and verify Zoom meeting ID exists
        from ..database.connection import get_db_context
        from ..models.meeting import Meeting
        import json
        
        with get_db_context() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
            if not meeting:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Meeting not found"
                )
            
            if current_user.role != "admin" and meeting.organizer_id != current_user.user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this meeting"
                )

            # Check if meeting has Zoom meeting ID
            metadata = {}
            if meeting.metadata_json:
                try:
                    metadata = json.loads(meeting.metadata_json)
                except:
                    pass

            zoom_meeting_id = metadata.get("zoom_meeting_id")
            if not zoom_meeting_id:
                return {
                    "success": False,
                    "error": "This meeting was not created in Zoom. No recordings available to sync.",
                    "downloaded_count": 0
                }

        # Check if user has Zoom connection
        zoom_status = await zoom_integration_service.get_connection_status(current_user.user_id)
        if not zoom_status.get("connected") or zoom_status.get("expired"):
            return {
                "success": False,
                "error": "Zoom account not connected or token expired. Please reconnect your Zoom account.",
                "downloaded_count": 0
            }

        result = await zoom_recording_sync_service.sync_recordings_for_meeting(
            meeting_id=meeting_id,
            user_id=current_user.user_id
        )

        if result.get("success"):
            return {
                "success": True,
                "message": result.get("message", "Recordings synced successfully"),
                "downloaded_count": result.get("downloaded_count", 0)
            }
        else:
            # Return error as response, not exception, so frontend can handle it gracefully
            return {
                "success": False,
                "error": result.get("error", "Failed to sync recordings"),
                "downloaded_count": 0
            }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error syncing recordings: {str(e)}", exc_info=True)
        return {
            "success": False,
            "error": f"Failed to sync recordings: {str(e)}",
            "downloaded_count": 0
        }

@router.post("/zoom/sync-all-recordings")
async def sync_all_recordings(
    from_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """
    Sync all recordings for the current user from Zoom.
    Matches recordings to meetings and triggers processing.
    """
    try:
        if current_user.role not in ["organizer", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organizers and admins can sync recordings"
            )

        from_date_obj = None
        to_date_obj = None
        
        if from_date:
            from_date_obj = datetime.fromisoformat(from_date)
        if to_date:
            to_date_obj = datetime.fromisoformat(to_date)

        result = await zoom_recording_sync_service.sync_all_recordings(
            user_id=current_user.user_id,
            from_date=from_date_obj,
            to_date=to_date_obj
        )

        if result.get("success"):
            return {
                "success": True,
                "message": result.get("message", "Recordings synced successfully"),
                "synced_meetings": result.get("synced_meetings", 0)
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result.get("error", "Failed to sync recordings")
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error syncing all recordings: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to sync recordings: {str(e)}"
        )
