import pytest
import asyncio
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import Mock, patch
import os
import tempfile
import shutil

# Set test environment
os.environ["TESTING"] = "true"
os.environ["DATABASE_URL"] = "sqlite:///./test_ai_meeting_manager.db"
os.environ["OPENAI_API_KEY"] = "test-api-key-for-testing"

from app.main import app
from app.database.connection import Base, get_db_context
from app.models import user, client, meeting, participant, recording, transcript, summary, tag, invoice, audit_log, notification, department, usage_tracking

# Create test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_ai_meeting_manager.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database for each test."""
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Create session
    session = TestingSessionLocal()
    
    yield session
    
    # Clean up
    session.close()
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client_app(db_session):
    """Create test client with database session."""
    def override_get_db():
        try:
            yield db_session
        finally:
            db_session.close()
    
    app.dependency_overrides[get_db_context] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()

@pytest.fixture
def test_user_data():
    """Sample user data for testing."""
    return {
        "name": "Test User",
        "email": "test@example.com",
        "password": "testpassword123",
        "role": "customer"
    }

@pytest.fixture
def test_client_data():
    """Sample client data for testing."""
    return {
        "name": "Test Client",
        "contact_email": "client@example.com",
        "billing_info": '{"address": "123 Test St", "city": "Test City", "state": "TS", "zip": "12345"}'
    }

@pytest.fixture
def test_meeting_data():
    """Sample meeting data for testing."""
    return {
        "title": "Test Meeting",
        "description": "A test meeting",
        "start_time": "2024-01-01T10:00:00Z",
        "end_time": "2024-01-01T11:00:00Z",
        "platform_link": "https://meet.example.com/test"
    }

@pytest.fixture
def test_department_data():
    """Sample department data for testing."""
    return {
        "name": "Test Department",
        "description": "A test department"
    }

@pytest.fixture
def mock_openai():
    """Mock OpenAI API calls."""
    with patch('app.services.ai_services.openai.OpenAI') as mock:
        mock_instance = Mock()
        mock.return_value = mock_instance
        
        # Mock transcription response
        mock_transcription = Mock()
        mock_transcription.text = "This is a test transcription."
        mock_transcription.segments = [
            {
                "start": 0.0,
                "end": 5.0,
                "text": "This is a test transcription.",
                "speaker": "Speaker_1",
                "avg_logprob": -0.5
            }
        ]
        mock_instance.audio.transcriptions.create.return_value = mock_transcription
        
        # Mock chat completion response
        mock_chat_response = Mock()
        mock_chat_response.choices = [Mock()]
        mock_chat_response.choices[0].message.content = "This is a test summary."
        mock_instance.chat.completions.create.return_value = mock_chat_response
        
        yield mock_instance

@pytest.fixture
def temp_upload_dir():
    """Create temporary upload directory for testing."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)

@pytest.fixture
def auth_headers():
    """Mock authentication headers."""
    return {
        "Authorization": "Bearer test-token"
    }

@pytest.fixture
def mock_jwt_payload():
    """Mock JWT payload for testing."""
    return {
        "user_id": "test-user-id",
        "email": "test@example.com",
        "role": "customer",
        "client_id": "test-client-id"
    }
