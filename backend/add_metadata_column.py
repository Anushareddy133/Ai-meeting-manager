"""
Migration script to add metadata_json column to meetings table
Run this script to update the database schema
"""
import sqlite3
import os
from pathlib import Path

# Get database path - check multiple possible locations
possible_paths = [
    Path(__file__).parent / "ai_meeting_manager.db",  # backend/ai_meeting_manager.db
    Path(__file__).parent.parent / "ai_meeting_manager.db",  # root/ai_meeting_manager.db
]

db_path = None
for path in possible_paths:
    if path.exists():
        db_path = path
        break

if not db_path:
    print("Database not found in any of the expected locations:")
    for path in possible_paths:
        print(f"  - {path}")
    exit(1)

print(f"Connecting to database: {db_path}")

conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

try:
    # Check if column already exists
    cursor.execute("PRAGMA table_info(meetings)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'metadata_json' in columns:
        print("Column 'metadata_json' already exists in meetings table")
    else:
        print("Adding 'metadata_json' column to meetings table...")
        cursor.execute("ALTER TABLE meetings ADD COLUMN metadata_json TEXT")
        conn.commit()
        print("Successfully added 'metadata_json' column")
    
    # Verify
    cursor.execute("PRAGMA table_info(meetings)")
    columns = cursor.fetchall()
    print("\nCurrent meetings table schema:")
    for col in columns:
        print(f"  - {col[1]} ({col[2]})")
    
except sqlite3.Error as e:
    print(f"Error: {e}")
    conn.rollback()
finally:
    conn.close()

print("\nMigration completed!")

