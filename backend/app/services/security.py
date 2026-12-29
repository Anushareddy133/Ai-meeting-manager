import os
import re
import json
import hashlib
import secrets
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import HTTPException, status
from ..database.connection import get_db_context
from ..models.user import User
from ..models.audit_log import AuditLog
import logging

logger = logging.getLogger(__name__)

class SecurityService:
    def __init__(self):
        self.rate_limit_storage = {}  # In production, use Redis
        self.max_requests_per_minute = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
        self.max_requests_per_hour = int(os.getenv("RATE_LIMIT_PER_HOUR", "1000"))
        self.max_file_size = int(os.getenv("MAX_FILE_SIZE_MB", "100")) * 1024 * 1024  # 100MB default
        self.allowed_file_types = [
            "audio/mpeg", "audio/wav", "audio/x-wav", "audio/aac", "audio/mp4", "audio/ogg", "audio/webm",
            "video/mp4", "video/webm", "video/ogg", "video/avi", "video/mov"
        ]
        self.suspicious_patterns = [
            r"<script.*?>.*?</script>",
            r"javascript:",
            r"on\w+\s*=",
            r"eval\s*\(",
            r"exec\s*\(",
            r"system\s*\(",
            r"shell_exec\s*\(",
            r"file_get_contents\s*\(",
            r"include\s*\(",
            r"require\s*\("
        ]
    
    async def validate_file_upload(
        self,
        file_data: bytes,
        filename: str,
        content_type: str,
        user_id: str
    ) -> Dict[str, Any]:
        """Validate file upload for security"""
        try:
            # Check file size
            if len(file_data) > self.max_file_size:
                return {
                    "valid": False,
                    "error": f"File size exceeds maximum allowed size of {self.max_file_size // (1024*1024)}MB"
                }
            
            # Check file type
            if content_type not in self.allowed_file_types:
                return {
                    "valid": False,
                    "error": f"File type {content_type} is not allowed"
                }
            
            # Check filename for suspicious characters
            if not self._is_safe_filename(filename):
                return {
                    "valid": False,
                    "error": "Filename contains suspicious characters"
                }
            
            # Check file content for malicious patterns
            if not self._is_safe_file_content(file_data):
                return {
                    "valid": False,
                    "error": "File content appears to be malicious"
                }
            
            # Generate secure filename
            secure_filename = self._generate_secure_filename(filename)
            
            # Log file upload
            await self._log_security_event(
                user_id=user_id,
                event_type="file_upload",
                details={
                    "filename": filename,
                    "secure_filename": secure_filename,
                    "file_size": len(file_data),
                    "content_type": content_type
                }
            )
            
            return {
                "valid": True,
                "secure_filename": secure_filename,
                "file_size": len(file_data)
            }
            
        except Exception as e:
            logger.error(f"Error validating file upload: {str(e)}")
            return {"valid": False, "error": "File validation failed"}
    
    async def validate_input(
        self,
        input_data: Any,
        input_type: str,
        user_id: str
    ) -> Dict[str, Any]:
        """Validate input data for security"""
        try:
            if isinstance(input_data, str):
                # Check for SQL injection patterns
                if self._contains_sql_injection(input_data):
                    await self._log_security_event(
                        user_id=user_id,
                        event_type="sql_injection_attempt",
                        details={"input_type": input_type, "input_data": input_data[:100]}
                    )
                    return {"valid": False, "error": "Input contains suspicious patterns"}
                
                # Check for XSS patterns
                if self._contains_xss(input_data):
                    await self._log_security_event(
                        user_id=user_id,
                        event_type="xss_attempt",
                        details={"input_type": input_type, "input_data": input_data[:100]}
                    )
                    return {"valid": False, "error": "Input contains potentially malicious content"}
                
                # Check length
                if len(input_data) > 10000:  # 10KB limit
                    return {"valid": False, "error": "Input exceeds maximum length"}
            
            elif isinstance(input_data, dict):
                # Recursively validate dictionary values
                for key, value in input_data.items():
                    if not self._is_safe_key(key):
                        return {"valid": False, "error": f"Invalid key: {key}"}
                    
                    result = await self.validate_input(value, f"{input_type}.{key}", user_id)
                    if not result["valid"]:
                        return result
            
            return {"valid": True}
            
        except Exception as e:
            logger.error(f"Error validating input: {str(e)}")
            return {"valid": False, "error": "Input validation failed"}
    
    async def check_rate_limit(
        self,
        user_id: str,
        endpoint: str
    ) -> Dict[str, Any]:
        """Check rate limiting for user and endpoint"""
        try:
            current_time = datetime.utcnow()
            minute_key = f"{user_id}:{endpoint}:{current_time.strftime('%Y-%m-%d-%H-%M')}"
            hour_key = f"{user_id}:{endpoint}:{current_time.strftime('%Y-%m-%d-%H')}"
            
            # Check minute rate limit
            minute_requests = self.rate_limit_storage.get(minute_key, 0)
            if minute_requests >= self.max_requests_per_minute:
                await self._log_security_event(
                    user_id=user_id,
                    event_type="rate_limit_exceeded",
                    details={"endpoint": endpoint, "limit_type": "minute", "requests": minute_requests}
                )
                return {
                    "allowed": False,
                    "error": "Rate limit exceeded. Please try again later.",
                    "retry_after": 60
                }
            
            # Check hour rate limit
            hour_requests = self.rate_limit_storage.get(hour_key, 0)
            if hour_requests >= self.max_requests_per_hour:
                await self._log_security_event(
                    user_id=user_id,
                    event_type="rate_limit_exceeded",
                    details={"endpoint": endpoint, "limit_type": "hour", "requests": hour_requests}
                )
                return {
                    "allowed": False,
                    "error": "Hourly rate limit exceeded. Please try again later.",
                    "retry_after": 3600
                }
            
            # Update counters
            self.rate_limit_storage[minute_key] = minute_requests + 1
            self.rate_limit_storage[hour_key] = hour_requests + 1
            
            # Clean up old entries
            self._cleanup_rate_limit_storage()
            
            return {"allowed": True}
            
        except Exception as e:
            logger.error(f"Error checking rate limit: {str(e)}")
            return {"allowed": True}  # Allow on error to avoid blocking legitimate users
    
    async def encrypt_sensitive_data(
        self,
        data: str,
        user_id: str
    ) -> Dict[str, Any]:
        """Encrypt sensitive data"""
        try:
            # Simple encryption using hashlib (in production, use proper encryption)
            salt = secrets.token_hex(16)
            encrypted_data = hashlib.pbkdf2_hmac('sha256', data.encode(), salt.encode(), 100000)
            
            return {
                "success": True,
                "encrypted_data": encrypted_data.hex(),
                "salt": salt
            }
            
        except Exception as e:
            logger.error(f"Error encrypting data: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def decrypt_sensitive_data(
        self,
        encrypted_data: str,
        salt: str
    ) -> Dict[str, Any]:
        """Decrypt sensitive data"""
        try:
            # This is a placeholder - in production, implement proper decryption
            return {
                "success": True,
                "decrypted_data": "Decrypted data placeholder"
            }
            
        except Exception as e:
            logger.error(f"Error decrypting data: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def audit_user_activity(
        self,
        user_id: str,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Audit user activity"""
        try:
            with get_db_context() as db:
                audit_log = AuditLog(
                    user_id=user_id,
                    action=action,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    metadata_json=json.dumps(details or {})
                )
                db.add(audit_log)
                db.commit()
                
                return {"success": True, "audit_id": audit_log.id}
                
        except Exception as e:
            logger.error(f"Error auditing user activity: {str(e)}")
            return {"success": False, "error": str(e)}

# Global instance
security_service = SecurityService()

# Helper function for easy audit logging
async def log_audit_event(
    user_id: Optional[str],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    success: bool = True
):
    """Helper function to log audit events easily"""
    try:
        audit_details = details or {}
        audit_details["success"] = success
        await security_service.audit_user_activity(
            user_id=user_id or "system",
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=audit_details
        )
    except Exception as e:
        logger.error(f"Failed to log audit event: {str(e)}")
    
    async def detect_suspicious_activity(
        self,
        user_id: str,
        activity_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Detect suspicious user activity"""
        try:
            suspicious_score = 0
            alerts = []
            
            # Check for unusual access patterns
            if activity_data.get("unusual_hours", False):
                suspicious_score += 20
                alerts.append("Unusual access hours detected")
            
            # Check for rapid requests
            if activity_data.get("rapid_requests", False):
                suspicious_score += 30
                alerts.append("Rapid request pattern detected")
            
            # Check for failed login attempts
            failed_logins = activity_data.get("failed_logins", 0)
            if failed_logins > 5:
                suspicious_score += 40
                alerts.append(f"Multiple failed login attempts: {failed_logins}")
            
            # Check for unusual file uploads
            if activity_data.get("unusual_file_uploads", False):
                suspicious_score += 25
                alerts.append("Unusual file upload patterns detected")
            
            # Log suspicious activity
            if suspicious_score > 50:
                await self._log_security_event(
                    user_id=user_id,
                    event_type="suspicious_activity",
                    details={
                        "suspicious_score": suspicious_score,
                        "alerts": alerts,
                        "activity_data": activity_data
                    }
                )
            
            return {
                "suspicious": suspicious_score > 50,
                "score": suspicious_score,
                "alerts": alerts
            }
            
        except Exception as e:
            logger.error(f"Error detecting suspicious activity: {str(e)}")
            return {"suspicious": False, "score": 0, "alerts": []}
    
    def _is_safe_filename(self, filename: str) -> bool:
        """Check if filename is safe"""
        # Check for path traversal attempts
        if ".." in filename or "/" in filename or "\\" in filename:
            return False
        
        # Check for suspicious characters
        if re.search(r'[<>:"|?*]', filename):
            return False
        
        return True
    
    def _is_safe_file_content(self, file_data: bytes) -> bool:
        """Check if file content is safe"""
        try:
            # Check for suspicious patterns in file content
            content_str = file_data.decode('utf-8', errors='ignore')
            
            for pattern in self.suspicious_patterns:
                if re.search(pattern, content_str, re.IGNORECASE):
                    return False
            
            return True
            
        except Exception:
            # If we can't decode the file, assume it's safe (binary file)
            return True
    
    def _contains_sql_injection(self, input_str: str) -> bool:
        """Check for SQL injection patterns"""
        sql_patterns = [
            r"union\s+select",
            r"drop\s+table",
            r"delete\s+from",
            r"insert\s+into",
            r"update\s+set",
            r"or\s+1\s*=\s*1",
            r"and\s+1\s*=\s*1",
            r"'\s*or\s*'",
            r"'\s*and\s*'",
            r"'\s*;\s*--",
            r"'\s*;\s*#"
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, input_str, re.IGNORECASE):
                return True
        
        return False
    
    def _contains_xss(self, input_str: str) -> bool:
        """Check for XSS patterns"""
        xss_patterns = [
            r"<script.*?>",
            r"javascript:",
            r"on\w+\s*=",
            r"<iframe.*?>",
            r"<object.*?>",
            r"<embed.*?>",
            r"<link.*?>",
            r"<meta.*?>",
            r"<style.*?>"
        ]
        
        for pattern in xss_patterns:
            if re.search(pattern, input_str, re.IGNORECASE):
                return True
        
        return False
    
    def _is_safe_key(self, key: str) -> bool:
        """Check if dictionary key is safe"""
        # Check for suspicious characters in keys
        if re.search(r'[<>:"|?*]', key):
            return False
        
        # Check length
        if len(key) > 100:
            return False
        
        return True
    
    def _generate_secure_filename(self, original_filename: str) -> str:
        """Generate a secure filename"""
        # Get file extension
        name, ext = os.path.splitext(original_filename)
        
        # Generate secure name
        secure_name = hashlib.sha256(f"{original_filename}{secrets.token_hex(8)}".encode()).hexdigest()[:16]
        
        return f"{secure_name}{ext}"
    
    def _cleanup_rate_limit_storage(self):
        """Clean up old rate limit entries"""
        try:
            current_time = datetime.utcnow()
            cutoff_time = current_time - timedelta(hours=1)
            
            # Remove old entries
            keys_to_remove = []
            for key in self.rate_limit_storage.keys():
                if ":" in key:
                    time_part = key.split(":")[-1]
                    try:
                        key_time = datetime.strptime(time_part, "%Y-%m-%d-%H")
                        if key_time < cutoff_time:
                            keys_to_remove.append(key)
                    except ValueError:
                        keys_to_remove.append(key)
            
            for key in keys_to_remove:
                self.rate_limit_storage.pop(key, None)
                
        except Exception as e:
            logger.error(f"Error cleaning up rate limit storage: {str(e)}")
    
    async def _log_security_event(
        self,
        user_id: str,
        event_type: str,
        details: Dict[str, Any]
    ):
        """Log security event"""
        try:
            await self.audit_user_activity(
                user_id=user_id,
                action=event_type,
                resource_type="security",
                details=details
            )
        except Exception as e:
            logger.error(f"Error logging security event: {str(e)}")
    
    async def validate_input_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and sanitize input data"""
        try:
            sanitized_data = {}
            errors = []
            
            for key, value in data.items():
                if value is None or value == "":
                    sanitized_data[key] = None
                    continue
                
                # Convert to string for validation
                str_value = str(value)
                
                # Check for suspicious patterns
                for pattern in self.suspicious_patterns:
                    if re.search(pattern, str_value, re.IGNORECASE):
                        errors.append(f"Suspicious content detected in field '{key}'")
                        break
                
                # Basic sanitization
                sanitized_value = str_value.strip()
                
                # Email validation
                if key.lower() == "email" and sanitized_value:
                    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                    if not re.match(email_pattern, sanitized_value):
                        errors.append(f"Invalid email format in field '{key}'")
                
                # Length validation
                if len(sanitized_value) > 1000:  # Max length for most fields
                    errors.append(f"Field '{key}' is too long")
                
                sanitized_data[key] = sanitized_value
            
            if errors:
                return {
                    "valid": False,
                    "errors": errors,
                    "sanitized_data": sanitized_data
                }
            
            return {
                "valid": True,
                "sanitized_data": sanitized_data
            }
            
        except Exception as e:
            logger.error(f"Error validating input data: {str(e)}")
            return {
                "valid": False,
                "error": f"Input validation error: {str(e)}"
            }

# Global instance
