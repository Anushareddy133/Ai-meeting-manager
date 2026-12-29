"""
Utility functions for media file processing (duration, metadata, etc.)
"""
import os
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)

try:
    from mutagen import File as MutagenFile
    from mutagen.mp3 import MP3
    from mutagen.mp4 import MP4
    from mutagen.wave import WAVE
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False
    logger.warning("mutagen not available. Duration calculation will be limited.")


def get_audio_duration(file_path: str) -> Optional[int]:
    """
    Get duration of an audio file in seconds.
    Returns None if duration cannot be determined.
    """
    if not os.path.exists(file_path):
        logger.warning(f"File not found: {file_path}")
        return None

    if not MUTAGEN_AVAILABLE:
        logger.warning("mutagen library not available. Cannot calculate duration.")
        return None

    try:
        audio_file = MutagenFile(file_path)
        
        if audio_file is None:
            logger.warning(f"Could not read file: {file_path}")
            return None

        # Get duration in seconds
        duration = audio_file.info.length
        
        if duration and duration > 0:
            return int(duration)
        
        return None
        
    except Exception as e:
        logger.error(f"Error getting duration for {file_path}: {str(e)}")
        return None


def get_video_duration(file_path: str) -> Optional[int]:
    """
    Get duration of a video file in seconds.
    For MP4 files, mutagen can often read the duration.
    Returns None if duration cannot be determined.
    """
    if not os.path.exists(file_path):
        logger.warning(f"File not found: {file_path}")
        return None

    if not MUTAGEN_AVAILABLE:
        logger.warning("mutagen library not available. Cannot calculate duration.")
        return None

    try:
        # Try using mutagen for MP4 files
        video_file = MutagenFile(file_path)
        
        if video_file is None:
            logger.warning(f"Could not read file: {file_path}")
            return None

        # Get duration in seconds
        duration = video_file.info.length
        
        if duration and duration > 0:
            return int(duration)
        
        return None
        
    except Exception as e:
        logger.error(f"Error getting video duration for {file_path}: {str(e)}")
        return None


def get_media_duration(file_path: str, file_type: str) -> Optional[int]:
    """
    Get duration of a media file (audio or video) in seconds.
    
    Args:
        file_path: Path to the media file
        file_type: Type of file ('audio' or 'video')
    
    Returns:
        Duration in seconds, or None if cannot be determined
    """
    if file_type == "audio":
        return get_audio_duration(file_path)
    elif file_type == "video":
        return get_video_duration(file_path)
    else:
        logger.warning(f"Unknown file type for duration calculation: {file_type}")
        return None

