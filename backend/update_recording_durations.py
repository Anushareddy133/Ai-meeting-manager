"""
Script to update duration for existing recordings that don't have duration set.
Run this script to backfill duration for recordings that were uploaded before duration calculation was added.
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database.connection import get_db_context
from app.models.recording import Recording
from app.services.media_utils import get_media_duration
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def update_recording_durations():
    """Update duration for recordings that don't have it set"""
    updated_count = 0
    error_count = 0
    
    with get_db_context() as db:
        # Get all recordings without duration
        recordings = db.query(Recording).filter(
            Recording.duration_seconds.is_(None),
            Recording.local_path.isnot(None)
        ).all()
        
        logger.info(f"Found {len(recordings)} recordings without duration")
        
        for recording in recordings:
            try:
                if not recording.local_path or not os.path.exists(recording.local_path):
                    logger.warning(f"Recording {recording.id}: File not found at {recording.local_path}")
                    continue
                
                # Determine file type from path
                file_path = recording.local_path.lower()
                if "audio" in file_path or any(ext in file_path for ext in [".mp3", ".wav", ".m4a", ".ogg", ".aac"]):
                    file_type = "audio"
                elif "video" in file_path or any(ext in file_path for ext in [".mp4", ".mov", ".avi", ".mkv"]):
                    file_type = "video"
                else:
                    logger.warning(f"Recording {recording.id}: Unknown file type for {recording.local_path}")
                    continue
                
                # Calculate duration
                duration = get_media_duration(recording.local_path, file_type)
                
                if duration:
                    recording.duration_seconds = duration
                    db.commit()
                    updated_count += 1
                    logger.info(f"Updated recording {recording.id}: {duration} seconds")
                else:
                    logger.warning(f"Could not calculate duration for recording {recording.id}")
                    error_count += 1
                    
            except Exception as e:
                logger.error(f"Error updating recording {recording.id}: {str(e)}")
                error_count += 1
                continue
    
    logger.info(f"Update complete: {updated_count} updated, {error_count} errors")
    return updated_count, error_count


if __name__ == "__main__":
    print("Updating recording durations...")
    updated, errors = update_recording_durations()
    print(f"Done! Updated {updated} recordings, {errors} errors")

