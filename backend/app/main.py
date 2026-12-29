from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Set specific loggers to DEBUG for more detailed error information
logging.getLogger("app.routes.meetings").setLevel(logging.DEBUG)
logging.getLogger("app.services.meetings").setLevel(logging.DEBUG)

# Load environment variables from .env file
load_dotenv()

from app.database.connection import init_db
from app.routes import auth, meetings, ai, tags, reports, billing, admin, notifications, file_upload, jobs, semantic_search, calendar, data_processing, security, email
from app.middleware.security import SecurityMiddleware, InputValidationMiddleware

app = FastAPI(
    title="AI Meeting Manager API",
    description="Backend API for AI Meeting Manager",
    version="1.0.0"
)
@app.get("/")
async def root():
    return {
        "message": "AI Meeting Manager Backend is running!",
        "status": "success",
        "docs": "/docs"
    }

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:3000")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create uploads directory if it doesn't exist
uploads_dir = Path("uploads")
uploads_dir.mkdir(exist_ok=True)

# Serve uploaded files
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(meetings.router, prefix="/api/meetings", tags=["meetings"])
app.include_router(ai.router, prefix="/api/ai", tags=["ai"])
app.include_router(tags.router, prefix="/api", tags=["tags"])
app.include_router(reports.router, prefix="/api/reports", tags=["reports"])
app.include_router(billing.router, prefix="/api/billing", tags=["billing"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["notifications"])
app.include_router(file_upload.router, prefix="/api/files", tags=["file-upload"])
app.include_router(jobs.router, prefix="/api/jobs", tags=["jobs"])
app.include_router(semantic_search.router, prefix="/api/search", tags=["semantic-search"])
app.include_router(calendar.router, prefix="/api/calendar", tags=["calendar"])
app.include_router(data_processing.router, prefix="/api/processing", tags=["data-processing"])
app.include_router(security.router, prefix="/api/security", tags=["security"])
app.include_router(email.router, prefix="/api/email", tags=["email"])
app.include_router(ai.router, prefix="/api/ai", tags=["ai"])

# Add security middleware (temporarily disabled for testing)
# app.add_middleware(SecurityMiddleware)
# app.add_middleware(InputValidationMiddleware)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Test database connection
        from app.database.connection import get_db_context
        with get_db_context() as db:
            # Simple query to test connection
            from sqlalchemy import text
            db.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "database": "connected"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database connection failed: {str(e)}")

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    await init_db()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
