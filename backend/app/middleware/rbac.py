from functools import wraps
from fastapi import HTTPException, Depends, status
from typing import List, Optional
from ..middleware.auth import get_current_user, JWTPayload

class Role:
    CUSTOMER = "customer"
    ORGANIZER = "organizer"
    ADMIN = "admin"

class Permission:
    # Meeting permissions
    VIEW_OWN_MEETINGS = "view_own_meetings"
    VIEW_ALL_MEETINGS = "view_all_meetings"
    CREATE_MEETINGS = "create_meetings"
    EDIT_MEETINGS = "edit_meetings"
    DELETE_MEETINGS = "delete_meetings"
    
    # Report permissions
    GENERATE_OWN_REPORTS = "generate_own_reports"
    GENERATE_ALL_REPORTS = "generate_all_reports"
    
    # Billing permissions
    VIEW_OWN_BILLING = "view_own_billing"
    VIEW_ALL_BILLING = "view_all_billing"
    
    # Admin permissions
    MANAGE_USERS = "manage_users"
    MANAGE_CLIENTS = "manage_clients"
    MANAGE_SYSTEM = "manage_system"

# Role-based permissions mapping
ROLE_PERMISSIONS = {
    Role.CUSTOMER: [
        Permission.VIEW_OWN_MEETINGS,
        Permission.GENERATE_OWN_REPORTS,
        Permission.VIEW_OWN_BILLING,
    ],
    Role.ORGANIZER: [
        Permission.VIEW_OWN_MEETINGS,
        Permission.CREATE_MEETINGS,
        Permission.EDIT_MEETINGS,
        Permission.GENERATE_OWN_REPORTS,
        Permission.VIEW_OWN_BILLING,
    ],
    Role.ADMIN: [
        Permission.VIEW_ALL_MEETINGS,
        Permission.CREATE_MEETINGS,
        Permission.EDIT_MEETINGS,
        Permission.DELETE_MEETINGS,
        Permission.GENERATE_ALL_REPORTS,
        Permission.VIEW_ALL_BILLING,
        Permission.MANAGE_USERS,
        Permission.MANAGE_CLIENTS,
        Permission.MANAGE_SYSTEM,
    ]
}

def require_permission(permission: str):
    """Decorator to require specific permission"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get current user from kwargs
            current_user = None
            for key, value in kwargs.items():
                if isinstance(value, JWTPayload):
                    current_user = value
                    break
            
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required"
                )
            
            # Check if user has required permission
            user_permissions = ROLE_PERMISSIONS.get(current_user.role, [])
            if permission not in user_permissions:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission '{permission}' required"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator

def require_role(roles: List[str]):
    """Decorator to require specific role(s)"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get current user from kwargs
            current_user = None
            for key, value in kwargs.items():
                if isinstance(value, JWTPayload):
                    current_user = value
                    break
            
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required"
                )
            
            if current_user.role not in roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Role required: {', '.join(roles)}"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator

def require_admin(func):
    """Decorator to require admin role"""
    return require_role([Role.ADMIN])(func)

def require_organizer_or_admin(func):
    """Decorator to require organizer or admin role"""
    return require_role([Role.ORGANIZER, Role.ADMIN])(func)

def require_customer_or_admin(func):
    """Decorator to require customer or admin role"""
    return require_role([Role.CUSTOMER, Role.ADMIN])(func)

def check_meeting_access(meeting_client_id: str, user: JWTPayload) -> bool:
    """Check if user has access to a specific meeting"""
    if user.role == Role.ADMIN:
        return True
    return user.client_id == meeting_client_id

def check_department_access(department_id: str, user: JWTPayload) -> bool:
    """Check if user has access to a specific department"""
    if user.role == Role.ADMIN:
        return True
    return user.department_id == department_id

def filter_by_client_access(user: JWTPayload, query, model_class):
    """Filter query based on user's client access"""
    if user.role == Role.ADMIN:
        return query
    return query.filter(model_class.client_id == user.client_id)

def filter_by_organizer_access(user: JWTPayload, query, model_class):
    """Filter query based on user's organizer access"""
    if user.role == Role.ADMIN:
        return query
    return query.filter(model_class.organizer_id == user.user_id)

def filter_by_department_access(user: JWTPayload, query, model_class):
    """Filter query based on user's department access"""
    if user.role == Role.ADMIN:
        return query
    return query.filter(model_class.department_id == user.department_id)
