# Database Migration Notes

## Issue Fixed
Added `metadata_json` column to the `meetings` table to support Zoom integration and pipeline metadata.

## Migration Applied
The migration script `backend/add_metadata_column.py` has been successfully run and added the column.

## Important: Server Restart Required

**⚠️ You must restart the FastAPI server** for SQLAlchemy to pick up the schema changes.

The server process caches the database schema when it starts. Even though the column has been added to the database, the running server process still has the old schema in memory.

### To Fix the 500 Error:

1. **Stop the current server** (Ctrl+C in the terminal where it's running)

2. **Restart the server**:
   ```bash
   cd backend
   python run.py
   # or
   uvicorn app.main:app --reload
   ```

3. **Verify** by making a request to `/api/meetings/`

## Verification

The column has been verified to exist in the database:
- Column name: `metadata_json`
- Type: `TEXT`
- Nullable: `YES`

You can verify it yourself:
```bash
sqlite3 ai_meeting_manager.db "PRAGMA table_info(meetings);"
```

## Additional Fixes Applied

1. Fixed variable shadowing in `backend/app/routes/meetings.py`:
   - Changed parameter name from `status` to `meeting_status` to avoid shadowing the imported `status` module
   - This fixes the `AttributeError: 'NoneType' object has no attribute 'HTTP_500_INTERNAL_SERVER_ERROR'` error

