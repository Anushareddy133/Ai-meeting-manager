"""
Test script to verify meetings query works with metadata_json column
"""
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from app.database.connection import get_db_context
from app.models.meeting import Meeting
from app.models.user import User

def test_meetings_query():
    """Test querying meetings"""
    try:
        with get_db_context() as db:
            # Test simple query
            print("Testing meetings query...")
            meetings = db.query(Meeting).limit(5).all()
            print(f"Found {len(meetings)} meetings")
            
            for meeting in meetings:
                print(f"  - {meeting.title} (ID: {meeting.id})")
                print(f"    metadata_json: {meeting.metadata_json}")
                print(f"    status: {meeting.status}")
            
            # Test count
            total = db.query(Meeting).count()
            print(f"\nTotal meetings: {total}")
            
            # Test with filters
            if meetings:
                first_meeting = meetings[0]
                filtered = db.query(Meeting).filter(
                    Meeting.client_id == first_meeting.client_id
                ).count()
                print(f"Meetings for client {first_meeting.client_id}: {filtered}")
            
            print("\n✅ All queries successful!")
            return True
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_meetings_query()
    sys.exit(0 if success else 1)

