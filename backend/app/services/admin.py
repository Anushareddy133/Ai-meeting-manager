"""
Admin service for managing system-wide operations
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from ..database.connection import get_db_context
from ..models.user import User
from ..models.client import Client
from ..models.meeting import Meeting
from ..models.department import Department
from ..models.usage_tracking import UsageTracking, BillingPeriod
from ..models.audit_log import AuditLog

logger = logging.getLogger(__name__)

class AdminService:
    """Service for admin operations"""
    
    def __init__(self):
        pass
    
    async def get_system_stats(self) -> Dict[str, Any]:
        """Get system-wide statistics"""
        try:
            with get_db_context() as db:
                # Get basic counts
                total_users = db.query(User).count()
                total_clients = db.query(Client).count()
                total_meetings = db.query(Meeting).count()
                total_departments = db.query(Department).count()
                
                # Get active users (last 30 days)
                thirty_days_ago = datetime.utcnow() - timedelta(days=30)
                active_users = db.query(User).filter(
                    User.updated_at >= thirty_days_ago
                ).count()
                
                # Get meetings by status
                meetings_by_status = {}
                for status in ["scheduled", "in_progress", "completed", "cancelled"]:
                    count = db.query(Meeting).filter(Meeting.status == status).count()
                    meetings_by_status[status] = count
                
                # Get usage statistics
                total_usage_records = db.query(UsageTracking).count()
                total_billing_periods = db.query(BillingPeriod).count()
                
                return {
                    "success": True,
                    "stats": {
                        "total_users": total_users,
                        "total_clients": total_clients,
                        "total_meetings": total_meetings,
                        "total_departments": total_departments,
                        "active_users": active_users,
                        "meetings_by_status": meetings_by_status,
                        "total_usage_records": total_usage_records,
                        "total_billing_periods": total_billing_periods
                    }
                }
        except Exception as e:
            logger.error(f"Error getting system stats: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_user_management_data(self, page: int = 1, limit: int = 50) -> Dict[str, Any]:
        """Get user management data with pagination"""
        try:
            with get_db_context() as db:
                offset = (page - 1) * limit
                
                # Get users with pagination
                users = db.query(User).offset(offset).limit(limit).all()
                total_users = db.query(User).count()
                
                # Format user data
                user_data = []
                for user in users:
                    user_data.append({
                        "id": user.id,
                        "name": user.name,
                        "email": user.email,
                        "role": user.role,
                        "client_id": user.client_id,
                        "department_id": user.department_id,
                        "is_active": user.is_active,
                        "created_at": user.created_at.isoformat(),
                        "updated_at": user.updated_at.isoformat()
                    })
                
                return {
                    "success": True,
                    "users": user_data,
                    "total_users": total_users,
                    "page": page,
                    "limit": limit,
                    "total_pages": (total_users + limit - 1) // limit
                }
        except Exception as e:
            logger.error(f"Error getting user management data: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_client_management_data(self, page: int = 1, limit: int = 50) -> Dict[str, Any]:
        """Get client management data with pagination"""
        try:
            with get_db_context() as db:
                offset = (page - 1) * limit
                
                # Get clients with pagination
                clients = db.query(Client).offset(offset).limit(limit).all()
                total_clients = db.query(Client).count()
                
                # Format client data
                client_data = []
                for client in clients:
                    # Get user count for this client
                    user_count = db.query(User).filter(User.client_id == client.id).count()
                    
                    client_data.append({
                        "id": client.id,
                        "name": client.name,
                        "contact_email": client.contact_email,
                        "billing_info": client.billing_info,
                        "user_count": user_count,
                        "created_at": client.created_at.isoformat(),
                        "updated_at": client.updated_at.isoformat()
                    })
                
                return {
                    "success": True,
                    "clients": client_data,
                    "total_clients": total_clients,
                    "page": page,
                    "limit": limit,
                    "total_pages": (total_clients + limit - 1) // limit
                }
        except Exception as e:
            logger.error(f"Error getting client management data: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_audit_logs(self, page: int = 1, limit: int = 100) -> Dict[str, Any]:
        """Get audit logs with pagination"""
        try:
            with get_db_context() as db:
                offset = (page - 1) * limit
                
                # Get audit logs with pagination
                audit_logs = db.query(AuditLog).order_by(
                    AuditLog.timestamp.desc()
                ).offset(offset).limit(limit).all()
                total_logs = db.query(AuditLog).count()
                
                # Format audit log data
                log_data = []
                for log in audit_logs:
                    log_data.append({
                        "id": log.id,
                        "user_id": log.user_id,
                        "action": log.action,
                        "resource_type": log.resource_type,
                        "resource_id": log.resource_id,
                        "metadata": log.metadata_json,
                        "timestamp": log.timestamp.isoformat()
                    })
                
                return {
                    "success": True,
                    "audit_logs": log_data,
                    "total_logs": total_logs,
                    "page": page,
                    "limit": limit,
                    "total_pages": (total_logs + limit - 1) // limit
                }
        except Exception as e:
            logger.error(f"Error getting audit logs: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def update_user_status(self, user_id: str, is_active: bool) -> Dict[str, Any]:
        """Update user active status"""
        try:
            with get_db_context() as db:
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    return {"success": False, "error": "User not found"}
                
                user.is_active = is_active
                user.updated_at = datetime.utcnow()
                db.commit()
                
                # Log the action
                audit_log = AuditLog(
                    user_id=user_id,
                    action="user_status_updated",
                    resource_type="user",
                    resource_id=user_id,
                    metadata_json=f'{{"is_active": {is_active}}}'
                )
                db.add(audit_log)
                db.commit()
                
                return {
                    "success": True,
                    "message": f"User status updated to {'active' if is_active else 'inactive'}"
                }
        except Exception as e:
            logger.error(f"Error updating user status: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_department_management_data(self) -> Dict[str, Any]:
        """Get department management data"""
        try:
            with get_db_context() as db:
                departments = db.query(Department).all()
                
                # Format department data
                dept_data = []
                for dept in departments:
                    # Get user count for this department
                    user_count = db.query(User).filter(User.department_id == dept.id).count()
                    
                    # Get meeting count for this department
                    meeting_count = db.query(Meeting).filter(Meeting.department_id == dept.id).count()
                    
                    dept_data.append({
                        "id": dept.id,
                        "name": dept.name,
                        "description": dept.description,
                        "user_count": user_count,
                        "meeting_count": meeting_count,
                        "created_at": dept.created_at.isoformat(),
                        "updated_at": dept.updated_at.isoformat()
                    })
                
                return {
                    "success": True,
                    "departments": dept_data
                }
        except Exception as e:
            logger.error(f"Error getting department management data: {str(e)}")
            return {"success": False, "error": str(e)}

# Global instance
admin_service = AdminService()
