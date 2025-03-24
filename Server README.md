# AI Interview Assistant - Server

The backend server for the AI Interview Assistant SaaS platform, built with FastAPI, SQLAlchemy, and OpenAI GPT.

## Features

- User authentication and API key management
- Interview session management
- Audio transcription with Whisper
- Response generation with GPT
- User profiles and system prompts
- Subscription and usage tracking

## Getting Started

### Prerequisites

- Python 3.10+
- OpenAI API key
- Whisper Model

### Setup

1. Clone the repository:

```bash
git clone [repo-url]
cd ai-interview-assistant/server
```

2. Create a virtual environment and install dependencies:

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. Create a `.env` file with your configuration:

```
OPENAI_API_KEY=your_openai_api_key
DATABASE_URL=sqlite:///./ai_interview.db
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=secure_password
```

4. Initialize the database:

```bash
python init_data.py
```

### Running the Server

```bash
uvicorn main:app --reload
```

The server will be available at http://localhost:8000.

## API Endpoints

### Authentication

- `POST /users/register` - Register a new user
- `POST /users/token` - Get an access token
- `GET /users/me` - Get current user info
- `POST /users/api-keys` - Create a new API key
- `GET /users/api-keys` - List API keys
- `DELETE /users/api-keys/{key_id}` - Revoke an API key

### User Profiles

- `GET /profiles/` - Get user profile
- `POST /profiles/update` - Update user profile

### Interview Sessions

- `POST /interviews/sessions` - Create a new session
- `GET /interviews/sessions` - List all sessions
- `GET /interviews/sessions/{session_id}` - Get session details
- `DELETE /interviews/sessions/{session_id}` - Delete a session
- `POST /interviews/sessions/{session_id}/messages` - Add a message
- `GET /interviews/sessions/{session_id}/messages` - List messages
- `POST /interviews/transcribe` - Transcribe audio
- `POST /interviews/generate` - Generate AI response

## Project Structure

```
server/
├── auth.py              # Authentication and authorization
├── database.py          # Database connection
├── init_data.py         # Initial data setup
├── main.py              # FastAPI application
├── models.py            # SQLAlchemy models
├── requirements.txt     # Dependencies
└── routes/              # API routes
    ├── __init__.py
    ├── interviews.py    # Interview session endpoints
    ├── profiles.py      # User profile endpoints
    └── users.py         # User auth endpoints
```

## Authentication Methods

The API supports two authentication methods:

1. **OAuth2 Bearer Tokens** - For web applications and sessions
2. **API Keys** - For programmatic access and desktop/mobile clients

## Administrator Access

Initial admin credentials are set via environment variables:
- `ADMIN_EMAIL` (default: admin@example.com)
- `ADMIN_PASSWORD` (default: adminpassword)

Admin users can:
- Create other admin users
- View all users
- Access admin-only endpoints

## Deployment

For production deployment:

1. Use a proper database (PostgreSQL recommended)
2. Set a secure `SECRET_KEY` for JWT tokens
3. Configure CORS with specific origins
4. Use HTTPS with proper certificates
5. Set up proper logging

### Docker Deployment

```bash
docker build -t ai-interview-assistant-server .
docker run -p 8000:8000 --env-file .env ai-interview-assistant-server
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.