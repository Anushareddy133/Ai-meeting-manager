from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Dict, Any
import time
import json
from ..services.security import security_service
import logging

logger = logging.getLogger(__name__)

class SecurityMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.security_service = security_service
    
    async def dispatch(self, request: Request, call_next):
        try:
            # Get user ID from request (if available)
            user_id = getattr(request.state, 'user_id', 'anonymous')
            
            # Check rate limiting
            rate_limit_result = await self.security_service.check_rate_limit(
                user_id=user_id,
                endpoint=request.url.path
            )
            
            if not rate_limit_result["allowed"]:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "error": "Rate limit exceeded",
                        "message": rate_limit_result["error"],
                        "retry_after": rate_limit_result.get("retry_after", 60)
                    }
                )
            
            # Validate request headers
            header_validation = await self._validate_headers(request)
            if not header_validation["valid"]:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={
                        "error": "Invalid request headers",
                        "message": header_validation["error"]
                    }
                )
            
            # Process request
            response = await call_next(request)
            
            # Add security headers
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["X-XSS-Protection"] = "1; mode=block"
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            
            # Log request
            await self._log_request(request, response, user_id)
            
            return response
            
        except Exception as e:
            logger.error(f"Security middleware error: {str(e)}")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": "Internal server error",
                    "message": "An error occurred while processing your request"
                }
            )
    
    async def _validate_headers(self, request: Request) -> Dict[str, Any]:
        """Validate request headers for security"""
        try:
            # Check for suspicious headers
            suspicious_headers = [
                "X-Forwarded-Host",
                "X-Forwarded-Proto",
                "X-Forwarded-For"
            ]
            
            for header in suspicious_headers:
                if header in request.headers:
                    value = request.headers[header]
                    if self._contains_suspicious_content(value):
                        return {
                            "valid": False,
                            "error": f"Suspicious content in header {header}"
                        }
            
            # Check Content-Type for file uploads
            if request.method == "POST" and "multipart/form-data" in request.headers.get("content-type", ""):
                content_length = request.headers.get("content-length")
                if content_length and int(content_length) > 100 * 1024 * 1024:  # 100MB
                    return {
                        "valid": False,
                        "error": "Request too large"
                    }
            
            return {"valid": True}
            
        except Exception as e:
            logger.error(f"Error validating headers: {str(e)}")
            return {"valid": True}  # Allow on error
    
    def _contains_suspicious_content(self, value: str) -> bool:
        """Check if header value contains suspicious content"""
        suspicious_patterns = [
            r"<script",
            r"javascript:",
            r"on\w+\s*=",
            r"eval\s*\(",
            r"exec\s*\(",
            r"system\s*\(",
            r"shell_exec\s*\("
        ]
        
        for pattern in suspicious_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                return True
        
        return False
    
    async def _log_request(self, request: Request, response, user_id: str):
        """Log request for security monitoring"""
        try:
            # Extract request details
            request_data = {
                "method": request.method,
                "url": str(request.url),
                "headers": dict(request.headers),
                "status_code": response.status_code,
                "user_id": user_id,
                "timestamp": time.time()
            }
            
            # Check for suspicious activity
            activity_data = {
                "rapid_requests": False,  # This would be determined by rate limiting
                "unusual_hours": self._is_unusual_hours(),
                "failed_logins": 0,  # This would be tracked separately
                "unusual_file_uploads": False  # This would be determined by file analysis
            }
            
            # Detect suspicious activity
            suspicious_result = await self.security_service.detect_suspicious_activity(
                user_id=user_id,
                activity_data=activity_data
            )
            
            if suspicious_result["suspicious"]:
                logger.warning(f"Suspicious activity detected for user {user_id}: {suspicious_result['alerts']}")
            
            # Log request
            await self.security_service.audit_user_activity(
                user_id=user_id,
                action="api_request",
                resource_type="endpoint",
                resource_id=request.url.path,
                details=request_data
            )
            
        except Exception as e:
            logger.error(f"Error logging request: {str(e)}")
    
    def _is_unusual_hours(self) -> bool:
        """Check if request is made during unusual hours"""
        import datetime
        current_hour = datetime.datetime.now().hour
        # Consider 10 PM to 6 AM as unusual hours
        return current_hour < 6 or current_hour > 22

class InputValidationMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.security_service = security_service
    
    async def dispatch(self, request: Request, call_next):
        try:
            # Validate request body for POST/PUT requests
            if request.method in ["POST", "PUT", "PATCH"]:
                # Read request body
                body = await request.body()
                
                if body:
                    # Parse JSON if possible
                    try:
                        json_data = json.loads(body.decode())
                        user_id = getattr(request.state, 'user_id', 'anonymous')
                        
                        # Validate JSON data
                        validation_result = await self.security_service.validate_input(
                            input_data=json_data,
                            input_type="request_body",
                            user_id=user_id
                        )
                        
                        if not validation_result["valid"]:
                            return JSONResponse(
                                status_code=status.HTTP_400_BAD_REQUEST,
                                content={
                                    "error": "Invalid request data",
                                    "message": validation_result["error"]
                                }
                            )
                    
                    except json.JSONDecodeError:
                        # If not JSON, validate as string
                        user_id = getattr(request.state, 'user_id', 'anonymous')
                        validation_result = await self.security_service.validate_input(
                            input_data=body.decode(),
                            input_type="request_body",
                            user_id=user_id
                        )
                        
                        if not validation_result["valid"]:
                            return JSONResponse(
                                status_code=status.HTTP_400_BAD_REQUEST,
                                content={
                                    "error": "Invalid request data",
                                    "message": validation_result["error"]
                                }
                            )
            
            # Process request
            response = await call_next(request)
            return response
            
        except Exception as e:
            logger.error(f"Input validation middleware error: {str(e)}")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": "Internal server error",
                    "message": "An error occurred while validating your request"
                }
            )

# Import re for pattern matching
import re
