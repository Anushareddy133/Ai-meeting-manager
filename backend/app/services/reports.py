"""
Reports service for generating various reports
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from ..database.connection import get_db_context
from ..models.meeting import Meeting
from ..models.participant import Participant
from ..models.user import User
from ..models.client import Client
from ..models.department import Department
from ..models.usage_tracking import UsageTracking
from ..models.audit_log import AuditLog

logger = logging.getLogger(__name__)

class ReportsService:
    """Service for generating reports"""
    
    def __init__(self):
        pass
    
    async def generate_meeting_summary_report(
        self,
        client_id: str,
        date_from: datetime,
        date_to: datetime
    ) -> Dict[str, Any]:
        """Generate meeting summary report"""
        try:
            with get_db_context() as db:
                # Get meetings in date range
                meetings = db.query(Meeting).filter(
                    Meeting.client_id == client_id,
                    Meeting.start_time >= date_from,
                    Meeting.start_time <= date_to
                ).all()
                
                # Calculate statistics
                total_meetings = len(meetings)
                completed_meetings = len([m for m in meetings if m.status == "completed"])
                cancelled_meetings = len([m for m in meetings if m.status == "cancelled"])
                
                # Get total participants
                total_participants = 0
                for meeting in meetings:
                    participant_count = db.query(Participant).filter(
                        Participant.meeting_id == meeting.id
                    ).count()
                    total_participants += participant_count
                
                # Get average meeting duration
                total_duration = 0
                for meeting in meetings:
                    if meeting.status == "completed":
                        duration = (meeting.end_time - meeting.start_time).total_seconds() / 3600  # hours
                        total_duration += duration
                
                avg_duration = total_duration / completed_meetings if completed_meetings > 0 else 0
                
                # Get meetings by department
                meetings_by_department = {}
                for meeting in meetings:
                    dept_name = "No Department"
                    if meeting.department_id:
                        dept = db.query(Department).filter(Department.id == meeting.department_id).first()
                        if dept:
                            dept_name = dept.name
                    
                    if dept_name not in meetings_by_department:
                        meetings_by_department[dept_name] = 0
                    meetings_by_department[dept_name] += 1
                
                return {
                    "success": True,
                    "report": {
                        "client_id": client_id,
                        "period": {
                            "from": date_from.isoformat(),
                            "to": date_to.isoformat()
                        },
                        "summary": {
                            "total_meetings": total_meetings,
                            "completed_meetings": completed_meetings,
                            "cancelled_meetings": cancelled_meetings,
                            "completion_rate": (completed_meetings / total_meetings * 100) if total_meetings > 0 else 0,
                            "total_participants": total_participants,
                            "average_duration_hours": round(avg_duration, 2)
                        },
                        "meetings_by_department": meetings_by_department,
                        "meetings": [
                            {
                                "id": m.id,
                                "title": m.title,
                                "start_time": m.start_time.isoformat(),
                                "end_time": m.end_time.isoformat(),
                                "status": m.status,
                                "participant_count": db.query(Participant).filter(
                                    Participant.meeting_id == m.id
                                ).count()
                            } for m in meetings
                        ]
                    }
                }
        except Exception as e:
            logger.error(f"Error generating meeting summary report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def generate_participant_attendance_report(
        self,
        client_id: str,
        date_from: datetime,
        date_to: datetime
    ) -> Dict[str, Any]:
        """Generate participant attendance report"""
        try:
            with get_db_context() as db:
                # Get meetings in date range
                meetings = db.query(Meeting).filter(
                    Meeting.client_id == client_id,
                    Meeting.start_time >= date_from,
                    Meeting.start_time <= date_to
                ).all()
                
                meeting_ids = [m.id for m in meetings]
                
                # Get all participants for these meetings
                participants = db.query(Participant).filter(
                    Participant.meeting_id.in_(meeting_ids)
                ).all()
                
                # Group by email to get unique participants
                participant_stats = {}
                for participant in participants:
                    email = participant.email
                    if email not in participant_stats:
                        participant_stats[email] = {
                            "name": participant.name,
                            "total_meetings": 0,
                            "attended_meetings": 0,
                            "attendance_rate": 0
                        }
                    
                    participant_stats[email]["total_meetings"] += 1
                    if participant.attended:
                        participant_stats[email]["attended_meetings"] += 1
                
                # Calculate attendance rates
                for email, stats in participant_stats.items():
                    if stats["total_meetings"] > 0:
                        stats["attendance_rate"] = round(
                            (stats["attended_meetings"] / stats["total_meetings"]) * 100, 2
                        )
                
                # Sort by attendance rate
                sorted_participants = sorted(
                    participant_stats.items(),
                    key=lambda x: x[1]["attendance_rate"],
                    reverse=True
                )
                
                return {
                    "success": True,
                    "report": {
                        "client_id": client_id,
                        "period": {
                            "from": date_from.isoformat(),
                            "to": date_to.isoformat()
                        },
                        "participants": [
                            {
                                "email": email,
                                "name": stats["name"],
                                "total_meetings": stats["total_meetings"],
                                "attended_meetings": stats["attended_meetings"],
                                "attendance_rate": stats["attendance_rate"]
                            }
                            for email, stats in sorted_participants
                        ],
                        "summary": {
                            "total_unique_participants": len(participant_stats),
                            "average_attendance_rate": round(
                                sum(stats["attendance_rate"] for stats in participant_stats.values()) / len(participant_stats),
                                2
                            ) if participant_stats else 0
                        }
                    }
                }
        except Exception as e:
            logger.error(f"Error generating participant attendance report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def generate_usage_report(
        self,
        client_id: str,
        date_from: datetime,
        date_to: datetime
    ) -> Dict[str, Any]:
        """Generate usage report"""
        try:
            with get_db_context() as db:
                # Get usage records in date range
                usage_records = db.query(UsageTracking).filter(
                    UsageTracking.client_id == client_id,
                    UsageTracking.created_at >= date_from,
                    UsageTracking.created_at <= date_to
                ).all()
                
                # Group by usage type
                usage_by_type = {}
                total_cost = 0
                
                for record in usage_records:
                    usage_type = record.usage_type
                    if usage_type not in usage_by_type:
                        usage_by_type[usage_type] = {
                            "quantity": 0,
                            "total_cost": 0,
                            "cost_per_unit": float(record.cost_per_unit)
                        }
                    
                    usage_by_type[usage_type]["quantity"] += record.quantity
                    usage_by_type[usage_type]["total_cost"] += float(record.total_cost)
                    total_cost += float(record.total_cost)
                
                # Get user breakdown
                user_usage = {}
                for record in usage_records:
                    user_id = record.user_id
                    if user_id not in user_usage:
                        user_usage[user_id] = {
                            "total_cost": 0,
                            "usage_by_type": {}
                        }
                    
                    user_usage[user_id]["total_cost"] += float(record.total_cost)
                    
                    usage_type = record.usage_type
                    if usage_type not in user_usage[user_id]["usage_by_type"]:
                        user_usage[user_id]["usage_by_type"][usage_type] = {
                            "quantity": 0,
                            "total_cost": 0
                        }
                    
                    user_usage[user_id]["usage_by_type"][usage_type]["quantity"] += record.quantity
                    user_usage[user_id]["usage_by_type"][usage_type]["total_cost"] += float(record.total_cost)
                
                return {
                    "success": True,
                    "report": {
                        "client_id": client_id,
                        "period": {
                            "from": date_from.isoformat(),
                            "to": date_to.isoformat()
                        },
                        "summary": {
                            "total_cost": round(total_cost, 2),
                            "total_usage_records": len(usage_records)
                        },
                        "usage_by_type": usage_by_type,
                        "user_usage": user_usage
                    }
                }
        except Exception as e:
            logger.error(f"Error generating usage report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def generate_audit_report(
        self,
        client_id: Optional[str] = None,
        user_id: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        action: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate audit report"""
        try:
            with get_db_context() as db:
                query = db.query(AuditLog)
                
                # Apply filters
                if client_id:
                    # Get all users for this client
                    user_ids = db.query(User.id).filter(User.client_id == client_id).all()
                    user_ids = [uid[0] for uid in user_ids]
                    query = query.filter(AuditLog.user_id.in_(user_ids))
                
                if user_id:
                    query = query.filter(AuditLog.user_id == user_id)
                
                if date_from:
                    query = query.filter(AuditLog.timestamp >= date_from)
                
                if date_to:
                    query = query.filter(AuditLog.timestamp <= date_to)
                
                if action:
                    query = query.filter(AuditLog.action == action)
                
                audit_logs = query.order_by(AuditLog.timestamp.desc()).all()
                
                # Group by action
                actions_count = {}
                for log in audit_logs:
                    action_name = log.action
                    if action_name not in actions_count:
                        actions_count[action_name] = 0
                    actions_count[action_name] += 1
                
                # Group by user
                users_count = {}
                for log in audit_logs:
                    if log.user_id:
                        if log.user_id not in users_count:
                            users_count[log.user_id] = 0
                        users_count[log.user_id] += 1
                
                return {
                    "success": True,
                    "report": {
                        "filters": {
                            "client_id": client_id,
                            "user_id": user_id,
                            "date_from": date_from.isoformat() if date_from else None,
                            "date_to": date_to.isoformat() if date_to else None,
                            "action": action
                        },
                        "summary": {
                            "total_logs": len(audit_logs),
                            "actions_count": actions_count,
                            "users_count": users_count
                        },
                        "logs": [
                            {
                                "id": log.id,
                                "user_id": log.user_id,
                                "action": log.action,
                                "resource_type": log.resource_type,
                                "resource_id": log.resource_id,
                                "metadata": log.metadata_json,
                                "timestamp": log.timestamp.isoformat()
                            } for log in audit_logs
                        ]
                    }
                }
        except Exception as e:
            logger.error(f"Error generating audit report: {str(e)}")
            return {"success": False, "error": str(e)}

# Global instance
reports_service = ReportsService()
