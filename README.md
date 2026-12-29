# AI Meeting Manager

A comprehensive AI-powered meeting management system with automatic transcription, summarization, and intelligent insights.

## Features

- 🎤 **Smart Transcription** - Convert speech to text with high accuracy using OpenAI Whisper
- 📝 **AI Summaries** - Get concise summaries and key takeaways from meetings
- ✅ **Action Items** - Automatically extract and track action items with assignees
- 📊 **Analytics & Reports** - Generate detailed reports and insights
- 🔍 **Smart Search** - Find information across all meetings with semantic search
- 👥 **Meeting Management** - Organize and manage meetings in one platform
- 💳 **Billing & Invoicing** - Track usage and generate invoices

## Tech Stack

### Frontend
- **Next.js 14** with App Router
- **TypeScript** for type safety
- **Tailwind CSS** for styling
- **React Hook Form** for form handling
- **Axios** for API calls

### Backend
- **Node.js** with **Express.js**
- **TypeScript** for type safety
- **PostgreSQL** for data storage
- **JWT** for authentication
- **OpenAI API** for AI features
- **BullMQ** with Redis for background jobs

### AI & ML
- **OpenAI Whisper** for speech-to-text
- **OpenAI GPT** for summarization and insights
- **Vector embeddings** for semantic search

## Quick Start

### Prerequisites

- Node.js 18+ 
- PostgreSQL 15+
- Redis (optional, for background jobs)
- OpenAI API key

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd ai-meeting-manager
   ```

2. **Install dependencies**
   ```bash
   npm install
   cd frontend && npm install
   cd ../backend && npm install
   ```

3. **Set up environment variables**
   
   Backend (`.env`):
   ```env
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=ai_meeting_manager
   DB_USER=postgres
   DB_PASSWORD=password
   JWT_SECRET=your-super-secret-jwt-key
   OPENAI_API_KEY=your-openai-api-key
   FRONTEND_URL=http://localhost:3000
   ```

   Frontend (`.env.local`):
   ```env
   NEXT_PUBLIC_API_URL=http://localhost:3001/api
   ```

4. **Set up the database**
   ```bash
   # Create PostgreSQL database
   createdb ai_meeting_manager
   
   # Run the schema
   psql ai_meeting_manager < backend/src/database/schema.sql
   ```

5. **Start the development servers**
   ```bash
   # Start both frontend and backend
   npm run dev
   
   # Or start individually
   npm run dev:frontend  # Frontend on http://localhost:3000
   npm run dev:backend   # Backend on http://localhost:3001
   ```

### Docker Setup

1. **Using Docker Compose**
   ```bash
   # Set your OpenAI API key
   export OPENAI_API_KEY=your-openai-api-key
   
   # Start all services
   docker-compose up -d
   ```

2. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:3001
   - Database: localhost:5432

## Usage

### Demo Credentials
- Email: `admin@example.com`
- Password: `admin123`

### Key Features

1. **Create Meetings** - Schedule meetings with participants
2. **Upload Recordings** - Upload audio files for transcription
3. **AI Processing** - Automatically transcribe and summarize
4. **View Insights** - Browse transcripts, summaries, and action items
5. **Generate Reports** - Create PDF/CSV reports
6. **Manage Billing** - Track usage and invoices

## API Documentation

### Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/register` - User registration
- `GET /api/auth/me` - Get current user

### Meetings
- `GET /api/meetings` - List meetings
- `POST /api/meetings` - Create meeting
- `GET /api/meetings/:id` - Get meeting details
- `PUT /api/meetings/:id` - Update meeting
- `DELETE /api/meetings/:id` - Delete meeting

### AI Processing
- `POST /api/ai/meetings/:id/upload` - Upload recording
- `POST /api/ai/meetings/:id/transcribe` - Start transcription
- `POST /api/ai/meetings/:id/summarize` - Generate summary
- `POST /api/search` - Search meetings

### Reports & Billing
- `POST /api/reports` - Generate report
- `GET /api/billing/invoices` - List invoices
- `POST /api/billing/estimate` - Generate cost estimate

## Development

### Running Tests
```bash
cd backend
npm test
```

### Code Structure
```
├── frontend/                 # Next.js frontend
│   ├── app/                 # App router pages
│   ├── components/          # React components
│   └── lib/                 # Utilities and API client
├── backend/                 # Express.js backend
│   ├── src/
│   │   ├── routes/          # API routes
│   │   ├── services/        # Business logic
│   │   ├── middleware/      # Express middleware
│   │   ├── database/        # Database connection
│   │   └── types/           # TypeScript types
│   └── tests/               # Test files
└── docker-compose.yml       # Docker configuration
```

## Deployment

### Vercel (Frontend)
1. Connect your GitHub repository to Vercel
2. Set environment variables in Vercel dashboard
3. Deploy automatically on push to main branch

### Railway/Render (Backend)
1. Connect your GitHub repository
2. Set environment variables
3. Deploy with automatic builds

### Environment Variables for Production
```env
# Database
DATABASE_URL=postgresql://user:password@host:port/database

# Security
JWT_SECRET=your-production-secret-key

# OpenAI
OPENAI_API_KEY=your-openai-api-key

# CORS
FRONTEND_URL=https://your-frontend-domain.com
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new features
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue in the GitHub repository
- Check the documentation
- Review the API endpoints

## Roadmap

- [ ] Real-time meeting transcription
- [ ] Video meeting integration
- [ ] Advanced analytics dashboard
- [ ] Mobile app
- [ ] Multi-language support
- [ ] Custom AI models
- [ ] Integration with calendar apps
- [ ] Team collaboration features
