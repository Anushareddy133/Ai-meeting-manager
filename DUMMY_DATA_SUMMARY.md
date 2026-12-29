# AI Meeting Manager - Dummy Data Summary

## 🎯 Overview
This document contains all the dummy data created for testing the AI Meeting Manager application. The data includes test accounts, meetings, files, and associated records.

## 🔑 Test Accounts

### Admin Accounts
- **admin@example.com** / password123 (admin)
- **user3@test.com** / password123 (admin)  
- **user6@test.com** / password123 (admin)
- **user9@test.com** / password123 (admin)

### Customer Accounts
- **user1@test.com** / password123 (customer)
- **user4@test.com** / password123 (customer)
- **user7@test.com** / password123 (customer)
- **user10@test.com** / password123 (customer)

### Organizer Accounts
- **user2@test.com** / password123 (organizer)
- **user5@test.com** / password123 (organizer)
- **user8@test.com** / password123 (organizer)

## 🏢 Test Companies
1. **Test Company 1** - contact1@testcompany1.com
2. **Test Company 2** - contact2@testcompany2.com
3. **Test Company 3** - contact3@testcompany3.com

## 🏬 Departments
1. **Department 1** - Description for Department 1
2. **Department 2** - Description for Department 2
3. **Department 3** - Description for Department 3
4. **Department 4** - Description for Department 4
5. **Department 5** - Description for Department 5

## 📅 Test Meetings (15 total)
Each meeting includes:
- Title and description
- Start/end times (mix of past and future dates)
- Organizer and client assignments
- Platform links (Zoom)
- Status (scheduled, completed, in_progress)

### Sample Meetings:
1. **Meeting 1: Project Discussion** - Test Company 1
2. **Meeting 2: Team Standup** - Test Company 2
3. **Meeting 3: Client Review** - Test Company 3
4. **Meeting 4: Strategy Planning** - Test Company 1
5. **Meeting 5: Technical Review** - Test Company 2
... and 10 more meetings

## 👥 Participants
- Each meeting has 2-8 participants
- Mix of speakers and non-speakers
- Random duration tracking

## 📝 Transcripts
- 8 meetings have transcript data
- Multiple segments per meeting
- Speaker identification
- Confidence scores
- Time-stamped segments

## 📊 Summaries
- 6 meetings have AI-generated summaries
- Short and long format summaries
- GPT-4 model version

## 🏷️ Tags
- 10 meetings have tags
- Categories: project, technology, business, strategy, technical, meeting, discussion, planning, review, decision
- Mix of manual and auto-generated tags
- Confidence scores

## 🎥 Recordings
- 5 meetings have video recordings
- Files located in `uploads/video/`
- Duration: 30 minutes to 2 hours
- File sizes: 1MB to 50MB

## 📱 Notifications
- 20 notifications created
- Various channels: email, sms, push
- Different priorities: low, medium, high
- Mix of read/unread status

## 💰 Usage Tracking
- 30 usage records
- Types: transcription, summary, report, tag_generation
- Cost tracking per unit and total
- Various quantities and time periods

## 🧾 Invoices
- 3 invoices (one per client)
- Amounts: $100-$1000
- Status: pending, paid, overdue
- Monthly billing periods

## 🔍 Audit Logs
- 50 audit log entries
- Actions: login, create_meeting, update_meeting, delete_meeting, view_transcript
- Resource types: meeting, user, transcript, summary
- Timestamps over the last 25 days

## 📁 File Structure
```
uploads/
├── video/
│   ├── meeting_1_recording.mp4
│   ├── meeting_2_recording.mp4
│   ├── meeting_3_recording.mp4
│   ├── meeting_4_recording.mp4
│   └── meeting_5_recording.mp4
├── audio/
│   └── audio.m4a (existing)
└── documents/
    ├── sample_meeting_agenda.txt (existing)
    └── sample_meeting_minutes.txt (existing)
```

## 🚀 How to Use

### 1. Start the Application
```bash
# Backend (Terminal 1)
cd backend
source .venv/bin/activate
python3 main.py

# Frontend (Terminal 2)
cd frontend
npm run dev
```

### 2. Access the Application
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

### 3. Login with Test Accounts
Use any of the test credentials above to log in and explore the application with realistic data.

### 4. Test Features
- View meetings and their details
- Check transcripts and summaries
- Browse tags and recordings
- Test notifications
- Review usage tracking and billing

## 📊 Data Statistics
- **Total Users**: 11 (3 admins, 4 customers, 4 organizers)
- **Total Meetings**: 15
- **Total Participants**: ~60
- **Total Transcripts**: ~80 segments
- **Total Summaries**: 6
- **Total Tags**: ~40
- **Total Recordings**: 5
- **Total Notifications**: 20
- **Total Usage Records**: 30
- **Total Invoices**: 3
- **Total Audit Logs**: 50

## 🔧 Technical Notes
- All data is stored in SQLite database
- Passwords are hashed using bcrypt
- File paths are relative to the backend directory
- All timestamps are in UTC
- JSON fields are properly serialized
- Foreign key relationships are maintained

## 📝 Next Steps
1. Test the frontend with different user roles
2. Verify file upload functionality
3. Test AI features (transcription, summarization)
4. Check notification delivery
5. Validate billing calculations
6. Test search and filtering capabilities

---
*Generated on: $(date)*
*Database: ai_meeting_manager.db*
*Backend: FastAPI + SQLAlchemy*
*Frontend: Next.js + React*
