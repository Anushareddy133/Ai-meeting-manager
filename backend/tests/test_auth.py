"""
Unit tests for authentication service
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import patch
from app.services.auth import AuthService
from app.types.schemas import LoginRequest, RegisterRequest, UserRole
from app.types.schemas import JWTPayload
from app.models.user import User
from app.models.client import Client
from tests.factories import TestDataFactory

class TestAuthService:
    """Test authentication service functionality"""
    
    def test_hash_password(self):
        """Test password hashing"""
        password = "testpassword"
        hashed_password = AuthService.hash_password(password)
        assert isinstance(hashed_password, str)
        assert hashed_password != password
    
    def test_verify_password(self):
        """Test password verification"""
        password = "testpassword"
        hashed_password = AuthService.hash_password(password)
        assert AuthService.verify_password(password, hashed_password) == True
        assert AuthService.verify_password("wrongpassword", hashed_password) == False
    
    def test_create_access_token(self):
        """Test access token creation"""
        data = {
            "user_id": "test-user-id", 
            "email": "test@example.com", 
            "role": "customer", 
            "client_id": "test-client-id"
        }
        token = AuthService.create_access_token(data)
        assert isinstance(token, str)
        
        # Decode to check payload
        import jwt
        decoded_payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        assert decoded_payload["user_id"] == data["user_id"]
        assert decoded_payload["email"] == data["email"]
        assert decoded_payload["role"] == data["role"]
        assert decoded_payload["client_id"] == data["client_id"]
        assert "iat" in decoded_payload
        assert "exp" in decoded_payload
    
    def test_verify_token(self):
        """Test token verification"""
        data = {
            "user_id": "test-user-id", 
            "email": "test@example.com", 
            "role": "customer", 
            "client_id": "test-client-id"
        }
        token = AuthService.create_access_token(data)
        payload = AuthService.verify_token(token)
        assert payload is not None
        assert payload.user_id == data["user_id"]
        assert payload.email == data["email"]
        assert payload.role == data["role"]
        assert payload.client_id == data["client_id"]
    
    def test_verify_invalid_token(self):
        """Test verification of invalid token"""
        invalid_token = "invalid.jwt.token"
        payload = AuthService.verify_token(invalid_token)
        assert payload is None
    
    @pytest.mark.asyncio
    async def test_login_success(self, db_session):
        """Test successful user login"""
        # Setup: Create a client and a user
        client = TestDataFactory.create_client(db_session)
        hashed_password = AuthService.hash_password("password123")
        user = User(
            name="Test User",
            email="login@example.com",
            password_hash=hashed_password,
            role="customer",
            client_id=client.id
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        # Mock the get_user_by_email to return our test user
        with patch('app.services.auth.AuthService.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = user
            
            result = await AuthService.login(LoginRequest(email="login@example.com", password="password123"))
            token = result["token"]
            assert token is not None
            assert isinstance(token, str)
            
            payload = AuthService.verify_token(token)
            assert payload.user_id == user.id
            assert payload.email == user.email
    
    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, db_session):
        """Test login with invalid credentials"""
        # Setup: Create a client and a user
        client = TestDataFactory.create_client(db_session)
        hashed_password = AuthService.hash_password("password123")
        user = User(
            name="Test User 2",
            email="login2@example.com",
            password_hash=hashed_password,
            role="customer",
            client_id=client.id
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        # Mock the get_user_by_email to return our test user
        with patch('app.services.auth.AuthService.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = user
            
            with pytest.raises(ValueError):
                await AuthService.login(LoginRequest(email="login2@example.com", password="wrongpassword"))
            
        # Test with non-existent user
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            with pytest.raises(ValueError):
                await AuthService.login(LoginRequest(email="nonexistent@example.com", password="password123"))

    @pytest.mark.asyncio
    async def test_register_success(self, db_session):
        """Test successful user registration"""
        # Mock the get_user_by_email to return None (user does not exist)
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            
            user_data = {
                "name": "New User",
                "email": "newuser@example.com",
                "password": "newpassword123",
                "role": UserRole.CUSTOMER,
                "client_id": None  # Will be assigned by service or left null
            }
            
            result = await AuthService.register(RegisterRequest(
                name=user_data["name"],
                email=user_data["email"],
                password=user_data["password"],
                role=user_data["role"],
                client_id=user_data["client_id"]
            ))
            user = result["user"]
            
            assert user is not None
            assert user.email == user_data["email"]
            assert AuthService.verify_password(user_data["password"], user.password_hash)
            assert user.role == user_data["role"].value
    
    @pytest.mark.asyncio
    async def test_register_existing_user(self, db_session):
        """Test registration with existing user"""
        # Setup: Create a client and a user
        client = TestDataFactory.create_client(db_session)
        hashed_password = AuthService.hash_password("password123")
        existing_user = User(
            name="Existing User",
            email="existing@example.com",
            password_hash=hashed_password,
            role="customer",
            client_id=client.id
        )
        db_session.add(existing_user)
        db_session.commit()
        db_session.refresh(existing_user)

        # Mock the get_user_by_email to return the existing user
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = existing_user
            
            user_data = {
                "name": "Another User",
                "email": "existing@example.com",
                "password": "anotherpassword",
                "role": "customer",
                "client_id": None
            }
            
            user = await AuthService.register_user(
                user_data["name"],
                user_data["email"],
                user_data["password"],
                user_data["role"],
                user_data["client_id"]
            )
            
            assert user is None
    
    @pytest.mark.asyncio
    async def test_register_with_client(self, db_session):
        """Test registration with client assignment"""
        # Create a client
        client = TestDataFactory.create_client(db_session)
        
        # Mock the get_user_by_email to return None (user does not exist)
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            
            user_data = {
                "name": "Client User",
                "email": "clientuser@example.com",
                "password": "clientpassword123",
                "role": "customer",
                "client_id": client.id
            }
            
            user = await AuthService.register_user(
                user_data["name"],
                user_data["email"],
                user_data["password"],
                user_data["role"],
                user_data["client_id"]
            )
            
            assert user is not None
            assert user.email == user_data["email"]
            assert user.client_id == client.id
            assert user.role == user_data["role"]
    
    @pytest.mark.asyncio
    async def test_register_organizer(self, db_session):
        """Test registration of organizer user"""
        # Create a client
        client = TestDataFactory.create_client(db_session)
        
        # Mock the get_user_by_email to return None (user does not exist)
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            
            user_data = {
                "name": "Organizer User",
                "email": "organizer@example.com",
                "password": "organizerpassword123",
                "role": "organizer",
                "client_id": client.id
            }
            
            user = await AuthService.register_user(
                user_data["name"],
                user_data["email"],
                user_data["password"],
                user_data["role"],
                user_data["client_id"]
            )
            
            assert user is not None
            assert user.email == user_data["email"]
            assert user.client_id == client.id
            assert user.role == user_data["role"]
    
    @pytest.mark.asyncio
    async def test_register_admin(self, db_session):
        """Test registration of admin user"""
        # Create a client
        client = TestDataFactory.create_client(db_session)
        
        # Mock the get_user_by_email to return None (user does not exist)
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            
            user_data = {
                "name": "Admin User",
                "email": "admin@example.com",
                "password": "adminpassword123",
                "role": "admin",
                "client_id": client.id
            }
            
            user = await AuthService.register_user(
                user_data["name"],
                user_data["email"],
                user_data["password"],
                user_data["role"],
                user_data["client_id"]
            )
            
            assert user is not None
            assert user.email == user_data["email"]
            assert user.client_id == client.id
            assert user.role == user_data["role"]
    
    @pytest.mark.asyncio
    async def test_register_invalid_email(self, db_session):
        """Test registration with invalid email"""
        # Mock the get_user_by_email to return None (user does not exist)
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            
            user_data = {
                "name": "Invalid Email User",
                "email": "invalid-email",
                "password": "password123",
                "role": "customer",
                "client_id": None
            }
            
            user = await AuthService.register_user(
                user_data["name"],
                user_data["email"],
                user_data["password"],
                user_data["role"],
                user_data["client_id"]
            )
            
            assert user is None
    
    @pytest.mark.asyncio
    async def test_register_weak_password(self, db_session):
        """Test registration with weak password"""
        # Mock the get_user_by_email to return None (user does not exist)
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            
            user_data = {
                "name": "Weak Password User",
                "email": "weak@example.com",
                "password": "123",  # Weak password
                "role": "customer",
                "client_id": None
            }
            
            user = await AuthService.register_user(
                user_data["name"],
                user_data["email"],
                user_data["password"],
                user_data["role"],
                user_data["client_id"]
            )
            
            assert user is None
    
    @pytest.mark.asyncio
    async def test_register_invalid_role(self, db_session):
        """Test registration with invalid role"""
        # Mock the get_user_by_email to return None (user does not exist)
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            
            user_data = {
                "name": "Invalid Role User",
                "email": "invalidrole@example.com",
                "password": "password123",
                "role": "invalid_role",
                "client_id": None
            }
            
            user = await AuthService.register_user(
                user_data["name"],
                user_data["email"],
                user_data["password"],
                user_data["role"],
                user_data["client_id"]
            )
            
            assert user is None
    
    @pytest.mark.asyncio
    async def test_register_missing_required_fields(self, db_session):
        """Test registration with missing required fields"""
        # Mock the get_user_by_email to return None (user does not exist)
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            
            user_data = {
                "name": "",  # Empty name
                "email": "missing@example.com",
                "password": "password123",
                "role": "customer",
                "client_id": None
            }
            
            user = await AuthService.register_user(
                user_data["name"],
                user_data["email"],
                user_data["password"],
                user_data["role"],
                user_data["client_id"]
            )
            
            assert user is None
    
    @pytest.mark.asyncio
    async def test_register_database_error(self, db_session):
        """Test registration with database error"""
        # Mock the get_user_by_email to return None (user does not exist)
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            
            # Mock database error
            with patch('app.services.auth.db_session') as mock_db:
                mock_db.add.side_effect = Exception("Database error")
                
                user_data = {
                    "name": "Database Error User",
                    "email": "dberror@example.com",
                    "password": "password123",
                    "role": "customer",
                    "client_id": None
                }
                
                user = await AuthService.register_user(
                    user_data["name"],
                    user_data["email"],
                    user_data["password"],
                    user_data["role"],
                    user_data["client_id"]
                )
                
                assert user is None
    
    @pytest.mark.asyncio
    async def test_login_database_error(self, db_session):
        """Test login with database error"""
        # Mock database error
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.side_effect = Exception("Database error")
            
            token = await AuthService.login_user("error@example.com", "password123")
            assert token is None
    
    @pytest.mark.asyncio
    async def test_register_database_error(self, db_session):
        """Test registration with database error"""
        # Mock the get_user_by_email to return None (user does not exist)
        with patch('app.services.auth.get_user_by_email') as mock_get_user:
            mock_get_user.return_value = None
            
            # Mock database error
            with patch('app.services.auth.db_session') as mock_db:
                mock_db.add.side_effect = Exception("Database error")
                
                user_data = {
                    "name": "Database Error User",
                    "email": "dberror@example.com",
                    "password": "password123",
                    "role": "customer",
                    "client_id": None
                }
                
                user = await AuthService.register_user(
                    user_data["name"],
                    user_data["email"],
                    user_data["password"],
                    user_data["role"],
                    user_data["client_id"]
                )
                
                assert user is None