from fastapi import APIRouter, HTTPException, Depends, status
from ..services.auth import AuthService
from ..types.schemas import LoginRequest, RegisterRequest, User as UserSchema
from ..middleware.auth import get_current_user, JWTPayload
from ..services.security import log_audit_event
from sqlalchemy.orm import Session
from ..database.connection import get_db
from ..models.user import User

router = APIRouter()

@router.post("/login", response_model=dict)
async def login(credentials: LoginRequest):
    """Login user and return token"""
    try:
        print(f"DEBUG: Login attempt for {credentials.email}")
        print(f"DEBUG: Credentials object: {credentials}")
        print(f"DEBUG: Email: {credentials.email}")
        print(f"DEBUG: Password: {credentials.password}")
        
        result = await AuthService.login(credentials)
        print(f"DEBUG: Login successful for {credentials.email}")
        
        # Log successful login
        if result.get("user"):
            await log_audit_event(
                user_id=result["user"].id,
                action="login",
                resource_type="auth",
                details={"email": credentials.email, "success": True},
                success=True
            )
        
        return result
    except ValueError as e:
        print(f"DEBUG: Login failed for {credentials.email}: {e}")
        # Log failed login attempt
        await log_audit_event(
            user_id=None,
            action="login_failed",
            resource_type="auth",
            details={"email": credentials.email, "error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except Exception as e:
        print(f"DEBUG: Login error for {credentials.email}: {e}")
        import traceback
        traceback.print_exc()
        # Log login error
        await log_audit_event(
            user_id=None,
            action="login_error",
            resource_type="auth",
            details={"email": credentials.email, "error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )

@router.post("/register", response_model=dict)
async def register(user_data: RegisterRequest):
    """Register a new user"""
    try:
        result = await AuthService.register(user_data)
        
        # Log successful registration
        if result.get("user"):
            await log_audit_event(
                user_id=result["user"].id,
                action="register",
                resource_type="auth",
                details={"email": user_data.email, "role": user_data.role.value if hasattr(user_data.role, 'value') else user_data.role},
                success=True
            )
        
        return result
    except ValueError as e:
        # Log failed registration
        await log_audit_event(
            user_id=None,
            action="register_failed",
            resource_type="auth",
            details={"email": user_data.email, "error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        await log_audit_event(
            user_id=None,
            action="register_error",
            resource_type="auth",
            details={"email": user_data.email, "error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )

@router.get("/me", response_model=dict)
async def get_current_user_info(current_user: JWTPayload = Depends(get_current_user)):
    """Get current user information"""
    try:
        user = await AuthService.get_user_by_id(current_user.user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        return {"user": user}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user information"
        )

@router.put("/profile", response_model=dict)
async def update_profile(
    updates: dict,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Update user profile"""
    try:
        user = await AuthService.update_user(current_user.user_id, updates)
        
        # Log profile update
        await log_audit_event(
            user_id=current_user.user_id,
            action="update_profile",
            resource_type="user",
            resource_id=current_user.user_id,
            details={"updated_fields": list(updates.keys())},
            success=True
        )
        
        return {"user": user}
    except ValueError as e:
        await log_audit_event(
            user_id=current_user.user_id,
            action="update_profile_failed",
            resource_type="user",
            resource_id=current_user.user_id,
            details={"error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        await log_audit_event(
            user_id=current_user.user_id,
            action="update_profile_error",
            resource_type="user",
            resource_id=current_user.user_id,
            details={"error": str(e)},
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile"
        )
@router.get("/participants")
async def get_registered_participants(
    current_user: JWTPayload = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get registered organizers and customers for meeting participants"""

    users = db.query(User).filter(
        User.is_active == True,
        User.role.in_(["customer", "organizer"])
    ).all()

    return {
        "participants": [
            {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "role": user.role
            }
            for user in users
        ]
    }