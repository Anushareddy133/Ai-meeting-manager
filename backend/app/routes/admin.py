from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime, timedelta
from ..middleware.auth import get_current_user, require_admin, JWTPayload
from ..database.connection import get_db_context
from ..models.user import User
from ..models.client import Client
from ..models.department import Department
from ..models.meeting import Meeting
from ..models.usage_tracking import UsageTracking, BillingPeriod
from ..models.audit_log import AuditLog
from ..services.billing import billing_service
from ..services.security import log_audit_event
import logging
import json

router = APIRouter()
logger = logging.getLogger(__name__)

class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    role: str
    client_id: Optional[str] = None
    department_id: Optional[str] = None
    phone: Optional[str] = None

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    department_id: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None

class ClientCreate(BaseModel):
    name: str
    contact_email: str
    billing_info: Optional[str] = None

class DepartmentCreate(BaseModel):
    name: str
    description: Optional[str] = None

@router.get("/users")
async def get_all_users(
    client_id: Optional[str] = Query(None, description="Filter by client ID"),
    department_id: Optional[str] = Query(None, description="Filter by department ID"),
    role: Optional[str] = Query(None, description="Filter by role"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    limit: int = Query(50, description="Maximum number of users to return"),
    current_user: JWTPayload = Depends(require_admin)
):
    """Get all users with optional filters (admin only)"""
    try:
        with get_db_context() as db:
            query = db.query(User)
            
            # Apply filters
            if client_id:
                query = query.filter(User.client_id == client_id)
            if department_id:
                query = query.filter(User.department_id == department_id)
            if role:
                query = query.filter(User.role == role)
            if is_active is not None:
                query = query.filter(User.is_active == is_active)
            
            # Apply limit
            users = query.limit(limit).all()
            
            # Get meeting counts for each user
            from sqlalchemy import func
            from ..models.meeting import Meeting
            
            users_list = []
            for user in users:
                meeting_count = db.query(func.count(Meeting.id)).filter(
                    Meeting.organizer_id == user.id
                ).scalar() or 0
                
                # Get last login (simplified - use updated_at as proxy)
                last_login = user.updated_at.isoformat() if user.updated_at else user.created_at.isoformat()
                
                users_list.append({
                    "user_id": user.id,  # Frontend expects user_id
                    "id": user.id,
                    "full_name": user.name,  # Frontend expects full_name
                    "name": user.name,
                    "email": user.email,
                    "role": user.role,
                    "client_id": user.client_id,
                    "department_id": user.department_id,
                    "is_active": user.is_active,
                    "phone": user.phone,
                    "created_at": user.created_at.isoformat(),
                    "last_login": last_login,
                    "total_meetings": meeting_count
                })
            
            return {
                "users": users_list,
                "total": len(users_list)
            }
            
    except Exception as e:
        logger.error(f"Error getting users: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get users: {str(e)}"
        )

@router.post("/users")
async def create_user(
    user_data: UserCreate,
    current_user: JWTPayload = Depends(require_admin)
):
    """Create a new user (admin only)"""
    try:
        with get_db_context() as db:
            # Check if user already exists
            existing_user = db.query(User).filter(User.email == user_data.email).first()
            if existing_user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User with this email already exists"
                )
            
            # Validate client exists if provided
            if user_data.client_id:
                client = db.query(Client).filter(Client.id == user_data.client_id).first()
                if not client:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Client not found"
                    )
            
            # Validate department exists if provided
            if user_data.department_id:
                department = db.query(Department).filter(Department.id == user_data.department_id).first()
                if not department:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Department not found"
                    )
            
            # Hash password
            from ..services.auth import AuthService
            password_hash = AuthService.hash_password(user_data.password)
            
            # Create user
            user = User(
                name=user_data.name,
                email=user_data.email,
                password_hash=password_hash,
                role=user_data.role,
                client_id=user_data.client_id,
                department_id=user_data.department_id,
                phone=user_data.phone
            )
            
            db.add(user)
            db.commit()
            db.refresh(user)
            
            # Log audit event
            await log_audit_event(
                user_id=current_user.user_id,
                action="create_user",
                resource_type="user",
                resource_id=user.id,
                details={"email": user.email, "role": user.role},
                success=True
            )
            
            return {
                "success": True,
                "message": "User created successfully",
                "user": {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "role": user.role,
                    "client_id": user.client_id,
                    "department_id": user.department_id,
                    "is_active": user.is_active,
                    "phone": user.phone,
                    "created_at": user.created_at.isoformat()
                }
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create user: {str(e)}"
        )

@router.get("/clients")
async def get_all_clients(
    limit: int = Query(50, description="Maximum number of clients to return"),
    current_user: JWTPayload = Depends(require_admin)
):
    """Get all clients (admin only)"""
    try:
        with get_db_context() as db:
            clients = db.query(Client).limit(limit).all()
            
            return {
                "clients": [
                    {
                        "id": client.id,
                        "name": client.name,
                        "contact_email": client.contact_email,
                        "billing_info": client.billing_info,
                        "created_at": client.created_at.isoformat()
                    }
                    for client in clients
                ],
                "total": len(clients)
            }
            
    except Exception as e:
        logger.error(f"Error getting clients: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get clients: {str(e)}"
        )

@router.post("/clients")
async def create_client(
    client_data: ClientCreate,
    current_user: JWTPayload = Depends(require_admin)
):
    """Create a new client (admin only)"""
    try:
        with get_db_context() as db:
            # Check if client already exists
            existing_client = db.query(Client).filter(Client.name == client_data.name).first()
            if existing_client:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Client with this name already exists"
                )
            
            # Create client
            client = Client(
                name=client_data.name,
                contact_email=client_data.contact_email,
                billing_info=client_data.billing_info
            )
            
            db.add(client)
            db.commit()
            db.refresh(client)
            
            return {
                "success": True,
                "message": "Client created successfully",
                "client": {
                    "id": client.id,
                    "name": client.name,
                    "contact_email": client.contact_email,
                    "billing_info": client.billing_info,
                    "created_at": client.created_at.isoformat()
                }
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating client: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create client: {str(e)}"
        )

@router.get("/departments")
async def get_departments(
    limit: int = Query(50, description="Maximum number of departments to return"),
    current_user: JWTPayload = Depends(require_admin)
):
    """Get all departments (admin only)"""
    try:
        with get_db_context() as db:
            departments = db.query(Department).limit(limit).all()
            
            return {
                "departments": [
                    {
                        "id": department.id,
                        "name": department.name,
                        "description": department.description,
                        "created_at": department.created_at.isoformat()
                    }
                    for department in departments
                ],
                "total": len(departments)
            }
            
    except Exception as e:
        logger.error(f"Error getting departments: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get departments: {str(e)}"
        )

@router.post("/departments")
async def create_department(
    department_data: DepartmentCreate,
    current_user: JWTPayload = Depends(require_admin)
):
    """Create a new department (admin only)"""
    try:
        with get_db_context() as db:
            # Check if department already exists
            existing_department = db.query(Department).filter(Department.name == department_data.name).first()
            if existing_department:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Department with this name already exists"
                )
            
            # Create department
            department = Department(
                name=department_data.name,
                description=department_data.description
            )
            
            db.add(department)
            db.commit()
            db.refresh(department)
            
            return {
                "success": True,
                "message": "Department created successfully",
                "department": {
                    "id": department.id,
                    "name": department.name,
                    "description": department.description,
                    "created_at": department.created_at.isoformat()
                }
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating department: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create department: {str(e)}"
        )

@router.get("/stats")
async def get_system_stats(
    period_days: int = Query(30, description="Number of days to look back"),
    current_user: JWTPayload = Depends(require_admin)
):
    """Get system statistics (admin only)"""
    try:
        with get_db_context() as db:
            # Calculate date range
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=period_days)
            
            # Get basic counts
            total_users = db.query(User).count()
            active_users = db.query(User).filter(User.is_active == True).count()
            total_clients = db.query(Client).count()
            total_departments = db.query(Department).count()
            total_meetings = db.query(Meeting).count()
            
            # Get recent activity
            recent_meetings = db.query(Meeting).filter(
                Meeting.created_at >= start_date
            ).count()
            
            # Get usage statistics
            usage_stats = await billing_service.get_usage_stats(period_days=period_days)
            
            # Get meeting statistics by status
            meeting_stats = {}
            for status in ["scheduled", "in_progress", "completed", "cancelled"]:
                count = db.query(Meeting).filter(Meeting.status == status).count()
                meeting_stats[status] = count
            
            # Get user role distribution
            role_distribution = {}
            for role in ["customer", "organizer", "admin"]:
                count = db.query(User).filter(User.role == role).count()
                role_distribution[role] = count
            
            # Calculate storage used (simplified - count recordings)
            from ..models.recording import Recording
            total_recordings = db.query(Recording).count()
            # Estimate storage (rough calculation: assume average 50MB per recording)
            storage_used_gb = round((total_recordings * 50) / 1024, 2)
            
            # Get transcription count
            from ..models.transcript import Transcript
            total_transcriptions = db.query(Transcript).count()
            
            # Get API requests today (simplified - count usage tracking records today)
            today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            api_requests_today = db.query(UsageTracking).filter(
                UsageTracking.created_at >= today_start
            ).count()
            
            return {
                "total_users": total_users,
                "active_users": active_users,
                "total_meetings": total_meetings,
                "total_transcriptions": total_transcriptions,
                "storage_used_gb": storage_used_gb,
                "api_requests_today": api_requests_today,
                # Also include detailed stats for future use
                "detailed_stats": {
                    "system_overview": {
                        "total_clients": total_clients,
                        "total_departments": total_departments,
                    },
                    "recent_activity": {
                        "meetings_last_period": recent_meetings,
                        "period_days": period_days
                    },
                    "meeting_statistics": meeting_stats,
                    "user_role_distribution": role_distribution,
                    "usage_statistics": usage_stats.get("data", {}),
                },
                "generated_at": datetime.utcnow().isoformat()
            }
            
    except Exception as e:
        logger.error(f"Error getting system stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get system stats: {str(e)}"
        )

@router.get("/audit-logs")
async def get_audit_logs(
    limit: int = Query(100, description="Maximum number of logs to return"),
    current_user: JWTPayload = Depends(require_admin)
):
    """Get audit logs (admin only)"""
    try:
        with get_db_context() as db:
            logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()
            
            return {
                "audit_logs": [
                    {
                        "id": log.id,
                        "user_id": log.user_id,
                        "action": log.action,
                        "resource": log.resource_type,  # Frontend expects "resource"
                        "resource_type": log.resource_type,
                        "resource_id": log.resource_id,
                        "timestamp": log.timestamp.isoformat(),
                        "success": True,  # Default to True, can be parsed from metadata if needed
                        "ip_address": "N/A",  # Not stored in current model
                        "metadata": json.loads(log.metadata_json) if log.metadata_json else {}
                    }
                    for log in logs
                ],
                "total": len(logs)
            }
            
    except Exception as e:
        logger.error(f"Error getting audit logs: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get audit logs: {str(e)}"
        )

@router.put("/users/{user_id}/activate")
async def activate_user(
    user_id: str,
    current_user: JWTPayload = Depends(require_admin)
):
    """Activate a user (admin only)"""
    try:
        with get_db_context() as db:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            user.is_active = True
            db.commit()
            
            # Log audit event
            await log_audit_event(
                user_id=current_user.user_id,
                action="activate_user",
                resource_type="user",
                resource_id=user_id,
                details={"email": user.email},
                success=True
            )
            
            return {
                "success": True,
                "message": "User activated successfully",
                "user": {
                    "id": user.id,
                    "is_active": user.is_active
                }
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error activating user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to activate user: {str(e)}"
        )

@router.put("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: str,
    current_user: JWTPayload = Depends(require_admin)
):
    """Deactivate a user (admin only)"""
    try:
        with get_db_context() as db:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            user.is_active = False
            db.commit()
            
            # Log audit event
            await log_audit_event(
                user_id=current_user.user_id,
                action="deactivate_user",
                resource_type="user",
                resource_id=user_id,
                details={"email": user.email},
                success=True
            )
            
            return {
                "success": True,
                "message": "User deactivated successfully",
                "user": {
                    "id": user.id,
                    "is_active": user.is_active
                }
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deactivating user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to deactivate user: {str(e)}"
        )