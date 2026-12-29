import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Optional, Any
from sqlalchemy.orm import Session
from ..database.connection import get_db_context
from ..models.participant import Participant
from ..models.meeting import Meeting

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self):
        self.smtp_config = {
            "host": os.getenv("EMAIL_HOST", "smtp.zoho.in"),
            "port": int(os.getenv("EMAIL_PORT", "465")),
            "username": os.getenv("EMAIL_USER", ""),
            "password": os.getenv("EMAIL_PASS", ""),
            "from_email": os.getenv("EMAIL_FROM", "")
        }
    
    async def send_email_to_participants(
        self,
        meeting_id: str,
        subject: str,
        message: str,
        html_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send email to all participants of a specific meeting
        """
        try:
            with get_db_context() as db:
                # Get meeting details
                meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
                if not meeting:
                    return {"success": False, "error": "Meeting not found"}
                
                # Get all participants for the meeting
                participants = db.query(Participant).filter(
                    Participant.meeting_id == meeting_id,
                    Participant.email.isnot(None),
                    Participant.email != ""
                ).all()
                
                if not participants:
                    return {"success": False, "error": "No participants with email addresses found"}
                
                # Send email to each participant
                results = []
                for participant in participants:
                    try:
                        success = await self._send_single_email(
                            to_email=participant.email,
                            to_name=participant.name,
                            subject=subject,
                            message=message,
                            html_message=html_message,
                            meeting_title=meeting.title
                        )
                        results.append({
                            "participant_id": participant.id,
                            "email": participant.email,
                            "name": participant.name,
                            "success": success
                        })
                    except Exception as e:
                        logger.error(f"Failed to send email to {participant.email}: {str(e)}")
                        results.append({
                            "participant_id": participant.id,
                            "email": participant.email,
                            "name": participant.name,
                            "success": False,
                            "error": str(e)
                        })
                
                successful_sends = sum(1 for r in results if r["success"])
                
                return {
                    "success": successful_sends > 0,
                    "total_participants": len(participants),
                    "successful_sends": successful_sends,
                    "failed_sends": len(participants) - successful_sends,
                    "results": results
                }
                
        except Exception as e:
            logger.error(f"Failed to send emails to participants: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def send_email_to_all_participants(
        self,
        subject: str,
        message: str,
        html_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send email to all participants across all meetings
        """
        try:
            with get_db_context() as db:
                # Get all unique participants with email addresses
                participants = db.query(Participant).filter(
                    Participant.email.isnot(None),
                    Participant.email != ""
                ).distinct(Participant.email).all()
                
                if not participants:
                    return {"success": False, "error": "No participants with email addresses found"}
                
                # Send email to each participant
                results = []
                for participant in participants:
                    try:
                        success = await self._send_single_email(
                            to_email=participant.email,
                            to_name=participant.name,
                            subject=subject,
                            message=message,
                            html_message=html_message
                        )
                        results.append({
                            "participant_id": participant.id,
                            "email": participant.email,
                            "name": participant.name,
                            "success": success
                        })
                    except Exception as e:
                        logger.error(f"Failed to send email to {participant.email}: {str(e)}")
                        results.append({
                            "participant_id": participant.id,
                            "email": participant.email,
                            "name": participant.name,
                            "success": False,
                            "error": str(e)
                        })
                
                successful_sends = sum(1 for r in results if r["success"])
                
                return {
                    "success": successful_sends > 0,
                    "total_participants": len(participants),
                    "successful_sends": successful_sends,
                    "failed_sends": len(participants) - successful_sends,
                    "results": results
                }
                
        except Exception as e:
            logger.error(f"Failed to send emails to all participants: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _send_single_email(
        self,
        to_email: str,
        to_name: str,
        subject: str,
        message: str,
        html_message: Optional[str] = None,
        meeting_title: Optional[str] = None
    ) -> bool:
        """
        Send a single email
        """
        try:
            # Create email
            msg = MIMEMultipart()
            msg['From'] = self.smtp_config["from_email"]
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Prepare HTML content
            if html_message:
                html_content = html_message
            else:
                html_content = f"""
                <html>
                    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                            <h2 style="color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px;">
                                {subject}
                            </h2>
                            <p>Dear {to_name},</p>
                            <div style="background-color: #f8f9fa; padding: 15px; border-left: 4px solid #3498db; margin: 20px 0;">
                                {message.replace(chr(10), '<br>')}
                            </div>
                            {f'<p><strong>Meeting:</strong> {meeting_title}</p>' if meeting_title else ''}
                            <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                            <p style="font-size: 12px; color: #666;">
                                This is an automated message from AI Meeting Manager<br>
                                If you have any questions, please contact the meeting organizer.
                            </p>
                        </div>
                    </body>
                </html>
                """
            
            # Add both plain text and HTML versions
            msg.attach(MIMEText(message, 'plain'))
            msg.attach(MIMEText(html_content, 'html'))
            
            # Send email
            if self.smtp_config["port"] == 465:
                # Use SSL for port 465 (Zoho)
                with smtplib.SMTP_SSL(self.smtp_config["host"], self.smtp_config["port"]) as server:
                    server.login(self.smtp_config["username"], self.smtp_config["password"])
                    server.send_message(msg)
            else:
                # Use STARTTLS for other ports
                with smtplib.SMTP(self.smtp_config["host"], self.smtp_config["port"]) as server:
                    server.starttls()
                    server.login(self.smtp_config["username"], self.smtp_config["password"])
                    server.send_message(msg)
            
            logger.info(f"Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return False
    
    def test_email_connection(self) -> Dict[str, Any]:
        """
        Test email connection and configuration
        """
        try:
            if self.smtp_config["port"] == 465:
                with smtplib.SMTP_SSL(self.smtp_config["host"], self.smtp_config["port"]) as server:
                    server.login(self.smtp_config["username"], self.smtp_config["password"])
            else:
                with smtplib.SMTP(self.smtp_config["host"], self.smtp_config["port"]) as server:
                    server.starttls()
                    server.login(self.smtp_config["username"], self.smtp_config["password"])
            
            return {
                "success": True,
                "message": "Email connection successful",
                "config": {
                    "host": self.smtp_config["host"],
                    "port": self.smtp_config["port"],
                    "username": self.smtp_config["username"],
                    "from_email": self.smtp_config["from_email"]
                }
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "config": {
                    "host": self.smtp_config["host"],
                    "port": self.smtp_config["port"],
                    "username": self.smtp_config["username"],
                    "from_email": self.smtp_config["from_email"]
                }
            }
