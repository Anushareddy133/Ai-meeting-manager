"""
Service for syncing and processing Zoom recordings automatically.
"""
import os
import aiohttp
import aiofiles
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from pathlib import Path
import logging

from ..database.connection import get_db_context
from ..models.meeting import Meeting
from ..models.recording import Recording
from ..models.zoom_token import ZoomToken
from ..services.zoom_integration import zoom_integration_service
from ..services.ai_services import ai_services
from ..services.data_processing import data_processing_service
import json

logger = logging.getLogger(__name__)


class ZoomRecordingSyncService:
    """Service to sync Zoom recordings and trigger AI processing"""

    def __init__(self):
        self.uploads_dir = Path("uploads")
        self.audio_dir = self.uploads_dir / "audio"
        self.video_dir = self.uploads_dir / "video"
        
        # Create directories if they don't exist
        self.audio_dir.mkdir(parents=True, exist_ok=True)
        self.video_dir.mkdir(parents=True, exist_ok=True)

    async def sync_recordings_for_meeting(
        self,
        meeting_id: str,
        user_id: str
    ) -> Dict[str, Any]:
        """
        Sync recordings for a specific meeting from Zoom.
        Downloads recordings and triggers AI pipeline.
        """
        try:
            with get_db_context() as db:
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "error": "Meeting not found"}

                # Get Zoom meeting ID from metadata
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
                        "error": "No Zoom meeting ID found for this meeting"
                    }

                # Fetch recordings from Zoom
                recordings_result = await zoom_integration_service.get_meeting_recordings(
                    user_id=user_id,
                    meeting_id=zoom_meeting_id
                )

                if not recordings_result.get("success"):
                    error_msg = recordings_result.get("error", "Failed to fetch recordings from Zoom")
                    # Check if it's a 404 (no recordings available)
                    if "404" in error_msg or "not found" in error_msg.lower():
                        return {
                            "success": True,
                            "downloaded_count": 0,
                            "message": "No recordings available for this meeting. The meeting may not have been recorded, or recordings are still processing."
                        }
                    return recordings_result

                # Process recordings
                # When querying by meeting_id, Zoom returns a single meeting object
                # Structure: { "account_id": "...", "id": "...", "recording_files": [...] }
                recordings_data = recordings_result.get("recordings")
                
                # Check if recordings_data is None (no recordings available)
                if recordings_data is None:
                    return {
                        "success": True,
                        "downloaded_count": 0,
                        "message": "No recordings available for this meeting. The meeting may not have been recorded, or recordings are still processing."
                    }
                
                # Handle single meeting response (when querying by meeting_id)
                if isinstance(recordings_data, dict):
                    meeting_data = recordings_data
                elif isinstance(recordings_data, list):
                    # If it's a list (shouldn't happen when querying by meeting_id, but handle it)
                    if len(recordings_data) > 0:
                        meeting_data = recordings_data[0]
                    else:
                        return {
                            "success": True,
                            "downloaded_count": 0,
                            "message": "No recordings found for this meeting. The meeting may not have been recorded."
                        }
                else:
                    return {
                        "success": True,
                        "downloaded_count": 0,
                        "message": "No recordings found for this meeting. The meeting may not have been recorded."
                    }

                recording_files = meeting_data.get("recording_files", [])
                if not recording_files:
                    return {
                        "success": True,
                        "downloaded_count": 0,
                        "message": "No recording files found for this meeting. Recordings may still be processing or the meeting was not recorded."
                    }

                downloaded_count = 0
                
                for recording_file in recording_files:
                    file_type = recording_file.get("file_type", "").lower()
                    file_extension = recording_file.get("file_extension", "").lower()
                    download_url = recording_file.get("download_url")
                    file_size = recording_file.get("file_size", 0)
                    
                    # Calculate duration
                    recording_start = recording_file.get("recording_start")
                    recording_end = recording_file.get("recording_end")
                    duration = None
                    if recording_start and recording_end:
                        try:
                            start_time = datetime.fromtimestamp(recording_start)
                            end_time = datetime.fromtimestamp(recording_end)
                            duration = int((end_time - start_time).total_seconds())
                        except:
                            pass

                    if not download_url:
                        logger.warning(f"No download URL for recording file: {recording_file.get('id')}")
                        continue

                    # Determine file extension and directory based on file_type
                    if file_extension:
                        ext = file_extension
                    elif file_type == "mp4" or file_type == "video":
                        ext = "mp4"
                    elif file_type == "m4a" or file_type == "audio_only":
                        ext = "m4a"
                    elif file_type == "audio":
                        ext = "mp3"
                    else:
                        ext = "mp4"  # Default

                    # Determine save directory
                    if ext in ["mp4", "mov", "avi", "mkv"]:
                        save_dir = self.video_dir
                    else:
                        save_dir = self.audio_dir

                    # Generate filename
                    recording_id = recording_file.get("id", "")
                    filename = f"{meeting_id}_{recording_id}.{ext}"
                    save_path = save_dir / filename

                    # Check if already downloaded
                    existing = db.query(Recording).filter(
                        Recording.meeting_id == meeting_id,
                        Recording.local_path == str(save_path)
                    ).first()

                    if existing:
                        logger.info(f"Recording already exists: {save_path}")
                        continue

                    # Download recording
                    download_result = await zoom_integration_service.download_recording(
                        user_id=user_id,
                        meeting_id=zoom_meeting_id,
                        recording_id=recording_id,
                        download_url=download_url,
                        save_path=str(save_path)
                    )

                    if download_result.get("success"):
                        # Create recording record
                        recording = Recording(
                            meeting_id=meeting_id,
                            local_path=str(save_path),
                            duration_seconds=duration,
                            file_size_bytes=file_size,
                            uploaded_at=datetime.utcnow()
                        )
                        db.add(recording)
                        downloaded_count += 1
                        logger.info(f"Downloaded recording: {save_path}")

                db.commit()

                if downloaded_count > 0:
                    # Trigger AI pipeline for the meeting
                    try:
                        # Get newly downloaded recordings (most recent)
                        new_recordings = db.query(Recording).filter(
                            Recording.meeting_id == meeting_id
                        ).order_by(Recording.uploaded_at.desc()).limit(downloaded_count).all()

                        transcribed_count = 0
                        for recording in new_recordings:
                            if recording.local_path and os.path.exists(recording.local_path):
                                # Transcribe the recording
                                transcribe_result = await ai_services.transcribe_audio(
                                    file_path=recording.local_path,
                                    meeting_id=meeting_id
                                )
                                if transcribe_result.get("success"):
                                    transcribed_count += 1
                                    logger.info(f"Transcribed recording: {recording.local_path}")

                        # Run full AI pipeline if we have transcripts
                        if transcribed_count > 0:
                            pipeline_result = await data_processing_service.run_ai_pipeline(meeting_id)
                            if pipeline_result.get("success"):
                                logger.info(f"AI pipeline completed for meeting {meeting_id}")
                            else:
                                logger.warning(f"AI pipeline failed: {pipeline_result.get('error')}")
                        else:
                            logger.info(f"Recordings downloaded ({downloaded_count}) but transcription will be done separately")

                    except Exception as e:
                        logger.error(f"Error running AI pipeline: {str(e)}", exc_info=True)

                return {
                    "success": True,
                    "downloaded_count": downloaded_count,
                    "message": f"Downloaded {downloaded_count} recording(s)"
                }

        except Exception as e:
            logger.error(f"Error syncing recordings: {str(e)}", exc_info=True)
            return {"success": False, "error": str(e)}

    async def sync_all_recordings(
        self,
        user_id: str,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Sync all recordings for a user and match them to meetings.
        """
        try:
            # Fetch all recordings from Zoom
            recordings_result = await zoom_integration_service.get_meeting_recordings(
                user_id=user_id,
                from_date=from_date,
                to_date=to_date
            )

            if not recordings_result.get("success"):
                return recordings_result

            synced_count = 0
            with get_db_context() as db:
                for meeting_data in recordings_result.get("recordings", []):
                    zoom_meeting_id = str(meeting_data.get("uuid", ""))
                    meeting_start = meeting_data.get("start_time")

                    # Try to find matching meeting by Zoom meeting ID or time
                    meeting = None
                    if zoom_meeting_id:
                        # Search by metadata
                        meetings = db.query(Meeting).filter(
                            Meeting.organizer_id == user_id
                        ).all()
                        
                        for m in meetings:
                            if m.metadata_json:
                                try:
                                    metadata = json.loads(m.metadata_json)
                                    if metadata.get("zoom_meeting_id") == zoom_meeting_id:
                                        meeting = m
                                        break
                                except:
                                    pass

                    if not meeting and meeting_start:
                        # Try to match by time (within 5 minutes)
                        start_time = datetime.fromisoformat(meeting_start.replace("Z", "+00:00"))
                        meetings = db.query(Meeting).filter(
                            Meeting.organizer_id == user_id,
                            Meeting.start_time >= start_time - timedelta(minutes=5),
                            Meeting.start_time <= start_time + timedelta(minutes=5)
                        ).all()
                        if meetings:
                            meeting = meetings[0]

                    if not meeting:
                        logger.warning(f"No matching meeting found for Zoom meeting {zoom_meeting_id}")
                        continue

                    # Download recordings for this meeting
                    sync_result = await self.sync_recordings_for_meeting(meeting.id, user_id)
                    if sync_result.get("success"):
                        synced_count += 1

            return {
                "success": True,
                "synced_meetings": synced_count,
                "message": f"Synced recordings for {synced_count} meeting(s)"
            }

        except Exception as e:
            logger.error(f"Error syncing all recordings: {str(e)}", exc_info=True)
            return {"success": False, "error": str(e)}


# Global instance
zoom_recording_sync_service = ZoomRecordingSyncService()

