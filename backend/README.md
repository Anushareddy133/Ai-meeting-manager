# AI Meeting Manager Backend

Python FastAPI backend for the AI Meeting Manager application.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set environment variables:
```bash
export DATABASE_URL="sqlite:///./ai_meeting_manager.db"
export JWT_SECRET="your-super-secret-jwt-key"
export FRONTEND_URL="http://localhost:3000"
```

3. Run the application:
```bash
python -m app.main
```

Or with uvicorn:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Database

The application uses SQLite by default. The database file will be created automatically at `ai_meeting_manager.db`.

## Features

- User authentication and authorization
- Meeting management
- Participant management
- AI processing (placeholder)
- Reporting (placeholder)
- Billing (placeholder)
- Admin functions (placeholder)

## Default Admin User

- Email: admin@example.com
- Password: admin123
