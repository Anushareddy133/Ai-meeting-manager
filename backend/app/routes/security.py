from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Optional, Dict, Any
from pydantic import BaseModel
from ..middleware.auth import get_current_user, require_admin, JWTPayload
from ..services.security import security_service
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

class SecurityAuditRequest(BaseModel):
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

class EncryptionRequest(BaseModel):
    data: str

class DecryptionRequest(BaseModel):
    encrypted_data: str
    salt: str

@router.post("/audit")
async def log_security_audit(
    audit_data: SecurityAuditRequest,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Log security audit event"""
    try:
        result = await security_service.audit_user_activity(
            user_id=current_user.user_id,
            action=audit_data.action,
            resource_type=audit_data.resource_type,
            resource_id=audit_data.resource_id,
            details=audit_data.details
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Security audit logged successfully",
                "audit_id": result["audit_id"]
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error logging security audit: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to log security audit: {str(e)}"
        )

@router.post("/encrypt")
async def encrypt_data(
    encryption_data: EncryptionRequest,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Encrypt sensitive data"""
    try:
        result = await security_service.encrypt_sensitive_data(
            data=encryption_data.data,
            user_id=current_user.user_id
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Data encrypted successfully",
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
        logger.error(f"Error encrypting data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to encrypt data: {str(e)}"
        )

@router.post("/decrypt")
async def decrypt_data(
    decryption_data: DecryptionRequest,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Decrypt sensitive data"""
    try:
        result = await security_service.decrypt_sensitive_data(
            encrypted_data=decryption_data.encrypted_data,
            salt=decryption_data.salt
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Data decrypted successfully",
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
        logger.error(f"Error decrypting data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to decrypt data: {str(e)}"
        )

@router.get("/rate-limit-status")
async def get_rate_limit_status(
    endpoint: str = Query(..., description="Endpoint to check rate limit for"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get current rate limit status for user and endpoint"""
    try:
        result = await security_service.check_rate_limit(
            user_id=current_user.user_id,
            endpoint=endpoint
        )
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Error getting rate limit status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get rate limit status: {str(e)}"
        )

@router.post("/validate-input")
async def validate_input(
    input_data: Dict[str, Any],
    input_type: str = Query(..., description="Type of input being validated"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Validate input data for security"""
    try:
        result = await security_service.validate_input(
            input_data=input_data,
            input_type=input_type,
            user_id=current_user.user_id
        )
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Error validating input: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate input: {str(e)}"
        )

@router.get("/security-events")
async def get_security_events(
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    limit: int = Query(50, description="Maximum number of events to return"),
    current_user: JWTPayload = Depends(require_admin)
):
    """Get security events (admin only)"""
    try:
        from ..database.connection import get_db_context
        from ..models.audit_log import AuditLog
        
        with get_db_context() as db:
            query = db.query(AuditLog).filter(AuditLog.resource_type == "security")
            
            if event_type:
                query = query.filter(AuditLog.action == event_type)
            
            events = query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
            
            return {
                "success": True,
                "data": {
                    "events": [
                        {
                            "id": event.id,
                            "user_id": event.user_id,
                            "action": event.action,
                            "resource_type": event.resource_type,
                            "resource_id": event.resource_id,
                            "metadata": event.metadata_json,
                            "timestamp": event.timestamp.isoformat()
                        }
                        for event in events
                    ],
                    "total": len(events)
                }
            }
            
    except Exception as e:
        logger.error(f"Error getting security events: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get security events: {str(e)}"
        )

@router.get("/security-stats")
async def get_security_stats(
    current_user: JWTPayload = Depends(require_admin)
):
    """Get security statistics (admin only)"""
    try:
        from ..database.connection import get_db_context
        from ..models.audit_log import AuditLog
        from datetime import datetime, timedelta
        
        with get_db_context() as db:
            # Get stats for last 24 hours
            last_24h = datetime.utcnow() - timedelta(hours=24)
            
            # Count different event types
            event_counts = {}
            event_types = ["rate_limit_exceeded", "sql_injection_attempt", "xss_attempt", "suspicious_activity"]
            
            for event_type in event_types:
                count = db.query(AuditLog).filter(
                    AuditLog.resource_type == "security",
                    AuditLog.action == event_type,
                    AuditLog.timestamp >= last_24h
                ).count()
                event_counts[event_type] = count
            
            # Get total security events
            total_events = db.query(AuditLog).filter(
                AuditLog.resource_type == "security",
                AuditLog.timestamp >= last_24h
            ).count()
            
            # Get unique users with security events
            unique_users = db.query(AuditLog.user_id).filter(
                AuditLog.resource_type == "security",
                AuditLog.timestamp >= last_24h
            ).distinct().count()
            
            return {
                "success": True,
                "data": {
                    "last_24_hours": {
                        "total_events": total_events,
                        "unique_users": unique_users,
                        "event_breakdown": event_counts
                    },
                    "rate_limits": {
                        "max_per_minute": security_service.max_requests_per_minute,
                        "max_per_hour": security_service.max_requests_per_hour
                    },
                    "file_limits": {
                        "max_file_size_mb": security_service.max_file_size // (1024 * 1024),
                        "allowed_file_types": security_service.allowed_file_types
                    }
                }
            }
            
    except Exception as e:
        logger.error(f"Error getting security stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get security stats: {str(e)}"
        )

@router.post("/detect-suspicious-activity")
async def detect_suspicious_activity(
    activity_data: Dict[str, Any],
    current_user: JWTPayload = Depends(get_current_user)
):
    """Detect suspicious user activity"""
    try:
        result = await security_service.detect_suspicious_activity(
            user_id=current_user.user_id,
            activity_data=activity_data
        )
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Error detecting suspicious activity: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to detect suspicious activity: {str(e)}"
        )
