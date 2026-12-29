from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional
import os
from sqlalchemy.orm import Session

from ..database.connection import get_db_context
from ..models.user import User
from ..types.schemas import LoginRequest, RegisterRequest, User as UserSchema, JWTPayload

# Password hashing - Use a simpler approach to avoid bcrypt issues
import hashlib
import secrets

def simple_hash_password(password: str) -> str:
    """Simple password hashing using SHA256 with salt"""
    salt = secrets.token_hex(16)
    return f"{salt}:{hashlib.sha256((password + salt).encode()).hexdigest()}"

def simple_verify_password(password: str, hashed: str) -> bool:
    """Simple password verification"""
    try:
        salt, hash_part = hashed.split(":", 1)
        return hashlib.sha256((password + salt).encode()).hexdigest() == hash_part
    except:
        return False

# Use simple hashing instead of bcrypt
pwd_context = None

# JWT settings
SECRET_KEY = os.getenv("JWT_SECRET", "your-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 24 * 60  # 24 hours

class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password"""
        return simple_hash_password(password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        # Try simple verification first
        if ":" in hashed_password:
            result = simple_verify_password(plain_password, hashed_password)
            print(f"DEBUG: Simple password verification result: {result}")
            return result
        
        # Fallback for old bcrypt hashes
        try:
            if pwd_context:
                result = pwd_context.verify(plain_password, hashed_password)
                print(f"DEBUG: Bcrypt password verification result: {result}")
                return result
        except Exception as e:
            print(f"DEBUG: Bcrypt verification error: {e}")
        
        # Final fallback
        import hashlib
        fallback_result = hashlib.sha256(plain_password.encode()).hexdigest() == hashed_password
        print(f"DEBUG: Fallback verification result: {fallback_result}")
        return fallback_result
    
    @staticmethod
    def create_access_token(data: dict) -> str:
        """Create a JWT access token"""
        to_encode = data.copy()
        now = datetime.utcnow()
        expire = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode.update({
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp())
        })
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt
    
    @staticmethod
    def verify_token(token: str) -> Optional[JWTPayload]:
        """Verify and decode a JWT token"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return JWTPayload(**payload)
        except JWTError:
            return None
    
    @staticmethod
    async def login(credentials: LoginRequest) -> dict:
        """Authenticate user and return token"""
        with get_db_context() as db:
            user = db.query(User).filter(User.email == credentials.email).first()
            
            if not user or not AuthService.verify_password(credentials.password, user.password_hash):
                raise ValueError("Invalid credentials")
            
            token = AuthService.create_access_token({
                "user_id": user.id,
                "email": user.email,
                "role": user.role,
                "client_id": user.client_id
            })
            
            return {
                "token": token,
                "user": UserSchema.model_validate(user)
            }
    
    @staticmethod
    async def register(user_data: RegisterRequest) -> dict:
        """Register a new user"""
        with get_db_context() as db:
            # Check if user already exists
            existing_user = db.query(User).filter(User.email == user_data.email).first()
            if existing_user:
                raise ValueError("User already exists")
            
            # Create new user
            hashed_password = AuthService.hash_password(user_data.password)
            user = User(
                name=user_data.name,
                email=user_data.email,
                password_hash=hashed_password,
                role=user_data.role.value,
                client_id=user_data.client_id
            )
            
            db.add(user)
            db.commit()
            db.refresh(user)
            
            token = AuthService.create_access_token({
                "user_id": user.id,
                "email": user.email,
                "role": user.role,
                "client_id": user.client_id
            })
            
            return {
                "token": token,
                "user": UserSchema.model_validate(user)
            }
    
    @staticmethod
    async def get_user_by_id(user_id: str) -> Optional[UserSchema]:
        """Get user by ID"""
        with get_db_context() as db:
            user = db.query(User).filter(User.id == user_id).first()
            return UserSchema.model_validate(user) if user else None
    
    @staticmethod
    async def get_user_by_email(email: str) -> Optional[UserSchema]:
        """Get user by email"""
        with get_db_context() as db:
            user = db.query(User).filter(User.email == email).first()
            return UserSchema.model_validate(user) if user else None
    
    @staticmethod
    async def update_user(user_id: str, updates: dict) -> UserSchema:
        """Update user information"""
        with get_db_context() as db:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError("User not found")
            
            for key, value in updates.items():
                if hasattr(user, key) and value is not None:
                    setattr(user, key, value)
            
            user.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(user)
            
            return UserSchema.model_validate(user)
    
    @staticmethod
    async def delete_user(user_id: str) -> bool:
        """Delete a user"""
        with get_db_context() as db:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return False
            
            db.delete(user)
            db.commit()
            return True
