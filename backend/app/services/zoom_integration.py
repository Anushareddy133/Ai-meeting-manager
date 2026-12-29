import os
import base64
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from urllib.parse import urlencode

import aiohttp

from ..database.connection import get_db_context
from ..models.zoom_token import ZoomToken
from ..models.user import User
import logging


logger = logging.getLogger(__name__)


class ZoomIntegrationService:
    """
    Lightweight Zoom OAuth client.

    This is intentionally minimal for MVP: it handles OAuth connect/callback
    and stores tokens; deeper meeting/recording sync can be added later.
    """

    def __init__(self) -> None:
        self.client_id = os.getenv("ZOOM_CLIENT_ID")
        self.client_secret = os.getenv("ZOOM_CLIENT_SECRET")
        self.redirect_uri = os.getenv("ZOOM_REDIRECT_URI", "")
        self.auth_base = "https://zoom.us/oauth/authorize"
        self.token_url = "https://zoom.us/oauth/token"
        self.api_base = "https://api.zoom.us/v2"

    def is_configured(self) -> bool:
        return bool(self.client_id and self.client_secret and self.redirect_uri)

    async def get_authorization_url(self, state: Optional[str] = None) -> Dict[str, Any]:
        if not self.is_configured():
            return {
                "success": False,
                "error": "Zoom OAuth is not configured. Set ZOOM_CLIENT_ID, ZOOM_CLIENT_SECRET, ZOOM_REDIRECT_URI.",
            }

        state_param = state or "zoom_connect"
        
        # Build query parameters properly - urlencode will handle encoding
        params = {
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,  # urlencode will encode this properly
            "state": state_param
        }
        
        # Use urlencode to properly build the query string
        query_string = urlencode(params)
        url = f"{self.auth_base}?{query_string}"
        
        logger.debug(f"Generated Zoom OAuth URL with redirect_uri: {self.redirect_uri}")
        logger.debug(f"Full OAuth URL: {url}")
        return {"success": True, "url": url}

    async def handle_oauth_callback(self, code: str, user_id: str) -> Dict[str, Any]:
        """
        Exchange auth code for tokens and persist them for the given user.
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "Zoom OAuth is not configured on the server.",
            }

        basic_auth = base64.b64encode(
            f"{self.client_id}:{self.client_secret}".encode("utf-8")
        ).decode("utf-8")

        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.redirect_uri,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.token_url,
                    data=data,
                    headers={
                        "Authorization": f"Basic {basic_auth}",
                        "Content-Type": "application/x-www-form-urlencoded",
                    },
                ) as resp:
                    if resp.status != 200:
                        text = await resp.text()
                        logger.error(
                            f"Zoom token exchange failed: HTTP {resp.status} - {text}"
                        )
                        return {
                            "success": False,
                            "error": f"Zoom token exchange failed with status {resp.status}",
                        }

                    token_payload = await resp.json()

        except Exception as e:
            logger.error(f"Error calling Zoom token endpoint: {str(e)}")
            return {"success": False, "error": str(e)}

        access_token = token_payload.get("access_token")
        refresh_token = token_payload.get("refresh_token")
        scope = token_payload.get("scope")
        expires_in = token_payload.get("expires_in", 3600)

        if not access_token or not refresh_token:
            return {
                "success": False,
                "error": "Zoom did not return access/refresh tokens.",
            }

        expires_at = datetime.utcnow() + timedelta(seconds=int(expires_in))

        # Persist tokens
        with get_db_context() as db:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return {"success": False, "error": "User not found"}

            token = db.query(ZoomToken).filter(ZoomToken.user_id == user_id).first()
            if token is None:
                token = ZoomToken(
                    user_id=user_id,
                    access_token=access_token,
                    refresh_token=refresh_token,
                    scope=scope,
                    expires_at=expires_at,
                )
                db.add(token)
            else:
                token.access_token = access_token
                token.refresh_token = refresh_token
                token.scope = scope
                token.expires_at = expires_at
                token.updated_at = datetime.utcnow()

            db.commit()

        return {
            "success": True,
            "message": "Zoom account connected successfully.",
            "expires_at": expires_at.isoformat(),
        }

    async def get_connection_status(self, user_id: str) -> Dict[str, Any]:
        with get_db_context() as db:
            token = db.query(ZoomToken).filter(ZoomToken.user_id == user_id).first()
            if not token:
                logger.debug(f"No Zoom token found for user {user_id}")
                return {"connected": False}

            # Check if token is expired
            is_expired = token.expires_at < datetime.utcnow()
            if is_expired:
                logger.debug(f"Zoom token expired for user {user_id}. Expired at: {token.expires_at}")
                # Still return connected=True but with expired flag
                # Frontend can handle showing "expired" status
                return {
                    "connected": True,
                    "expires_at": token.expires_at.isoformat(),
                    "expired": True
                }

            logger.debug(f"Zoom token valid for user {user_id}. Expires at: {token.expires_at}")
            return {
                "connected": True,
                "expires_at": token.expires_at.isoformat(),
                "expired": False
            }

    async def _get_valid_access_token(self, user_id: str) -> Optional[str]:
        """
        Get a valid access token for a user, refreshing if necessary.
        Returns None if token cannot be obtained.
        """
        with get_db_context() as db:
            token = db.query(ZoomToken).filter(ZoomToken.user_id == user_id).first()
            if not token:
                return None

            # Check if token needs refresh (refresh 5 minutes before expiry)
            refresh_threshold = datetime.utcnow() + timedelta(minutes=5)
            if token.expires_at < refresh_threshold:
                # Refresh token
                refresh_result = await self._refresh_access_token(user_id, token.refresh_token)
                if not refresh_result.get("success"):
                    logger.error(f"Failed to refresh token for user {user_id}")
                    return None
                # Get updated token
                db.refresh(token)
                token = db.query(ZoomToken).filter(ZoomToken.user_id == user_id).first()

            return token.access_token

    async def _refresh_access_token(self, user_id: str, refresh_token: str) -> Dict[str, Any]:
        """Refresh an expired access token using the refresh token"""
        if not self.is_configured():
            return {"success": False, "error": "Zoom OAuth is not configured"}

        basic_auth = base64.b64encode(
            f"{self.client_id}:{self.client_secret}".encode("utf-8")
        ).decode("utf-8")

        data = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.token_url,
                    data=data,
                    headers={
                        "Authorization": f"Basic {basic_auth}",
                        "Content-Type": "application/x-www-form-urlencoded",
                    },
                ) as resp:
                    if resp.status != 200:
                        text = await resp.text()
                        logger.error(f"Token refresh failed: HTTP {resp.status} - {text}")
                        return {"success": False, "error": f"Token refresh failed: {resp.status}"}

                    token_payload = await resp.json()
                    access_token = token_payload.get("access_token")
                    new_refresh_token = token_payload.get("refresh_token")
                    expires_in = token_payload.get("expires_in", 3600)

                    if not access_token:
                        return {"success": False, "error": "No access token in refresh response"}

                    expires_at = datetime.utcnow() + timedelta(seconds=int(expires_in))

                    # Update token in database
                    with get_db_context() as db:
                        token = db.query(ZoomToken).filter(ZoomToken.user_id == user_id).first()
                        if token:
                            token.access_token = access_token
                            if new_refresh_token:
                                token.refresh_token = new_refresh_token
                            token.expires_at = expires_at
                            token.updated_at = datetime.utcnow()
                            db.commit()

                    return {"success": True, "expires_at": expires_at.isoformat()}

        except Exception as e:
            logger.error(f"Error refreshing token: {str(e)}")
            return {"success": False, "error": str(e)}

    async def create_zoom_meeting(
        self,
        user_id: str,
        topic: str,
        start_time: datetime,
        duration_minutes: int = 60,
        timezone: str = "UTC",
        settings: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a Zoom meeting for the user.
        Returns meeting details including join_url and meeting_id.
        """
        access_token = await self._get_valid_access_token(user_id)
        if not access_token:
            return {
                "success": False,
                "error": "No valid Zoom access token. Please reconnect your Zoom account."
            }

        # Get user's Zoom user ID
        zoom_user_id = await self._get_zoom_user_id(user_id, access_token)
        if not zoom_user_id:
            return {"success": False, "error": "Could not retrieve Zoom user ID"}

        # Prepare meeting data
        meeting_data = {
            "topic": topic,
            "type": 2,  # Scheduled meeting
            "start_time": start_time.strftime("%Y-%m-%dT%H:%M:%S"),
            "timezone": timezone,
            "duration": duration_minutes,
            "settings": {
                "host_video": True,
                "participant_video": True,
                "join_before_host": False,
                "mute_upon_entry": False,
                "waiting_room": False,
                "recording": True,  # Enable recording
                "auto_recording": "cloud",  # Auto-record to cloud
                **(settings or {})
            }
        }

        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.api_base}/users/{zoom_user_id}/meetings"
                async with session.post(
                    url,
                    json=meeting_data,
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Content-Type": "application/json",
                    },
                ) as resp:
                    if resp.status not in [200, 201]:
                        text = await resp.text()
                        logger.error(f"Failed to create Zoom meeting: HTTP {resp.status} - {text}")
                        return {
                            "success": False,
                            "error": f"Failed to create Zoom meeting: {resp.status}"
                        }

                    meeting_info = await resp.json()
                    return {
                        "success": True,
                        "meeting_id": str(meeting_info.get("id")),
                        "join_url": meeting_info.get("join_url"),
                        "start_url": meeting_info.get("start_url"),
                        "password": meeting_info.get("password"),
                        "meeting_info": meeting_info
                    }

        except Exception as e:
            logger.error(f"Error creating Zoom meeting: {str(e)}")
            return {"success": False, "error": str(e)}

    async def _get_zoom_user_id(self, user_id: str, access_token: str) -> Optional[str]:
        """Get the Zoom user ID for a user"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.api_base}/users/me"
                async with session.get(
                    url,
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Content-Type": "application/json",
                    },
                ) as resp:
                    if resp.status == 200:
                        user_info = await resp.json()
                        return user_info.get("id")
                    return None
        except Exception as e:
            logger.error(f"Error getting Zoom user ID: {str(e)}")
            return None

    async def get_meeting_recordings(
        self,
        user_id: str,
        meeting_id: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Fetch recordings from Zoom.
        If meeting_id is provided, fetches recordings for that specific meeting.
        Otherwise, fetches all recordings for the user within the date range.
        """
        access_token = await self._get_valid_access_token(user_id)
        if not access_token:
            return {
                "success": False,
                "error": "No valid Zoom access token. Please reconnect your Zoom account."
            }

        try:
            if meeting_id:
                # Get recordings for specific meeting
                url = f"{self.api_base}/meetings/{meeting_id}/recordings"
            else:
                # Get all recordings for user
                zoom_user_id = await self._get_zoom_user_id(user_id, access_token)
                if not zoom_user_id:
                    return {"success": False, "error": "Could not retrieve Zoom user ID"}

                url = f"{self.api_base}/users/{zoom_user_id}/recordings"
                params = {}
                if from_date:
                    params["from"] = from_date.strftime("%Y-%m-%d")
                if to_date:
                    params["to"] = to_date.strftime("%Y-%m-%d")

            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    params=params if not meeting_id else None,
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Content-Type": "application/json",
                    },
                ) as resp:
                    if resp.status == 404:
                        # No recordings found - this is not an error, just means recordings don't exist yet
                        logger.info(f"No recordings found for meeting {meeting_id}")
                        return {
                            "success": True,
                            "recordings": None,
                            "total_records": 0,
                            "message": "No recordings available for this meeting"
                        }
                    elif resp.status != 200:
                        text = await resp.text()
                        logger.error(f"Failed to fetch recordings: HTTP {resp.status} - {text}")
                        return {
                            "success": False,
                            "error": f"Failed to fetch recordings: HTTP {resp.status} - {text}"
                        }

                    data = await resp.json()
                    # When querying by meeting_id, Zoom returns a single meeting object
                    # When querying all, it returns { "meetings": [...] }
                    if meeting_id:
                        # Single meeting response
                        return {
                            "success": True,
                            "recordings": data,  # Single meeting object
                            "total_records": 1
                        }
                    else:
                        # List of meetings response
                        return {
                            "success": True,
                            "recordings": data.get("meetings", []),
                            "total_records": data.get("total_records", 0)
                        }

        except Exception as e:
            logger.error(f"Error fetching recordings: {str(e)}")
            return {"success": False, "error": str(e)}

    async def download_recording(
        self,
        user_id: str,
        meeting_id: str,
        recording_id: str,
        download_url: str,
        save_path: str
    ) -> Dict[str, Any]:
        """
        Download a recording from Zoom and save it locally.
        """
        access_token = await self._get_valid_access_token(user_id)
        if not access_token:
            return {
                "success": False,
                "error": "No valid Zoom access token. Please reconnect your Zoom account."
            }

        try:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(save_path), exist_ok=True)

            async with aiohttp.ClientSession() as session:
                async with session.get(
                    download_url,
                    headers={
                        "Authorization": f"Bearer {access_token}",
                    },
                ) as resp:
                    if resp.status != 200:
                        text = await resp.text()
                        logger.error(f"Failed to download recording: HTTP {resp.status} - {text}")
                        return {
                            "success": False,
                            "error": f"Failed to download recording: {resp.status}"
                        }

                    # Save file
                    with open(save_path, "wb") as f:
                        async for chunk in resp.content.iter_chunked(8192):
                            f.write(chunk)

                    file_size = os.path.getsize(save_path)
                    logger.info(f"Downloaded recording to {save_path} ({file_size} bytes)")

                    return {
                        "success": True,
                        "file_path": save_path,
                        "file_size": file_size
                    }

        except Exception as e:
            logger.error(f"Error downloading recording: {str(e)}")
            return {"success": False, "error": str(e)}


# Global instance
zoom_integration_service = ZoomIntegrationService()


