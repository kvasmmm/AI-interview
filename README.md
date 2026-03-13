# AI Interview Assistant — Server

## Your intelligent backend for real-time AI-powered interview coaching.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.95-green?logo=fastapi&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)

---

## What is it?

**AI Interview Assistant Server** is the backend API powering a SaaS platform that helps candidates prepare for and excel in job interviews using AI. It solves the problem of unstructured, low-feedback interview practice by providing real-time speech transcription, GPT-generated coaching responses, and persistent session management — all through a clean REST API.

---

## Demo

> [[[[[INSERT VIDEO HERE]]]]]

---

## Features

- **JWT + API Key authentication** — flexible auth for web clients and programmatic access
- **Interview session management** — create, organize, and replay multi-turn interview conversations
- **Speech-to-text transcription** — powered by OpenAI Whisper (`base` model, upgradeable)
- **AI response generation** — GPT-4/3.5 responses contextualized by custom system prompts
- **User profiles & system prompts** — each user can define their own interview persona or role context
- **Subscription tiers** — free / basic / premium plans with configurable monthly token quotas
- **Usage logging** — per-user, per-API-key token and endpoint tracking
- **Demo request pipeline** — capture and process inbound demo leads with Telegram notifications
- **Admin bootstrap** — auto-creates an admin account on first startup via environment variables

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Framework** | FastAPI 0.95 |
| **ORM** | SQLAlchemy 2.0 |
| **Database** | SQLite (default) / any SQLAlchemy-compatible DB |
| **AI — Speech** | OpenAI Whisper |
| **AI — Text** | OpenAI GPT (via `openai` SDK 1.6) |
| **Auth** | JWT (`python-jose`) + bcrypt (`passlib`) |
| **Runtime** | Uvicorn, Python 3.10+ |
| **Notifications** | Telegram Bot API |

---

## Installation

### For Users (running the server as-is)

1. Ensure **Python 3.10+** is installed.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the project root:

```env
# Required
OPENAI_API_KEY=your_openai_api_key
SECRET_KEY=your-random-256-bit-secret-key
ADMIN_PASSWORD=choose_a_strong_password
DEMO_PASSWORD=choose_a_demo_password

# Optional
DATABASE_URL=sqlite:///./ai_interview.db
ADMIN_EMAIL=admin@example.com
DEMO_EMAIL=demo@example.com

# Notifications (optional)
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_telegram_chat_id
EMAIL_SENDER=your@email.com
EMAIL_PASSWORD=your_email_password
```

4. Initialize the database with seed data:

```bash
python init_data.py
```

5. Start the server:

```bash
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

---

### For Contributors (development setup)

```bash
# 1. Clone the repository
git clone https://github.com/your-org/ai-interview-assistant.git
cd ai-interview-assistant/server

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

# 3. Install all dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your keys

# 5. Seed the database
python init_data.py

# 6. Run with hot-reload
uvicorn main:app --reload
```

---

## Usage & Configuration

### Basic API Usage

**Register a user:**
```bash
curl -X POST http://localhost:8000/users/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "secret", "full_name": "Jane Doe"}'
```

**Obtain a token:**
```bash
curl -X POST http://localhost:8000/users/token \
  -d "username=user@example.com&password=secret"
```

**Create an interview session:**
```bash
curl -X POST http://localhost:8000/interviews/sessions \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"title": "Backend Engineer Mock", "assistant_prompt": "Act as a senior interviewer..."}'
```

**Transcribe audio:**
```bash
curl -X POST http://localhost:8000/interviews/transcribe \
  -H "Authorization: Bearer <token>" \
  -F "file=@recording.wav"
```

**Generate an AI response:**
```bash
curl -X POST http://localhost:8000/interviews/generate \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "<id>", "user_message": "Tell me about yourself."}'
```

---

### Configuration Reference

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | **Yes** | Your OpenAI secret key |
| `SECRET_KEY` | **Yes** | Random secret used to sign JWTs — generate with `openssl rand -hex 32` |
| `ADMIN_PASSWORD` | **Yes** | Password for the auto-created admin account |
| `DEMO_PASSWORD` | **Yes** | Password for the auto-created demo account |
| `DATABASE_URL` | No | SQLAlchemy DB URL (default: SQLite) |
| `ADMIN_EMAIL` | No | Email for the auto-created admin account (default: `admin@example.com`) |
| `DEMO_EMAIL` | No | Email for the auto-created demo account (default: `demo@example.com`) |
| `TELEGRAM_BOT_TOKEN` | No | Telegram bot token for lead notifications |
| `TELEGRAM_CHAT_ID` | No | Telegram chat ID to receive notifications |
| `EMAIL_SENDER` | No | SMTP sender address (Zoho) |
| `EMAIL_PASSWORD` | No | SMTP password for the sender account |

**Q: How do I switch from SQLite to PostgreSQL?**  
Set `DATABASE_URL=postgresql://user:password@host:5432/dbname` in `.env`. All other code remains unchanged.

**Q: Can I use a larger Whisper model for better accuracy?**  
Yes. In `main.py` and `routes/interviews.py`, change `whisper.load_model("base")` to `"small"`, `"medium"`, or `"large"`.

**Q: How do I create an API key for programmatic access?**  
After registering and obtaining a JWT token, call `POST /users/api-keys`. Pass the returned key as `X-API-Key` header on subsequent requests.

---

## API Reference

<details>
<summary><strong>Authentication & Users</strong></summary>

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/users/register` | Register a new user |
| `POST` | `/users/token` | Obtain a JWT access token |
| `GET` | `/users/me` | Get current user info |
| `POST` | `/users/api-keys` | Create a new API key |
| `GET` | `/users/api-keys` | List all API keys |
| `DELETE` | `/users/api-keys/{key_id}` | Revoke an API key |

</details>

<details>
<summary><strong>Profiles</strong></summary>

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/profiles/` | Get user profile & system prompt |
| `POST` | `/profiles/update` | Update profile and/or system prompt |

</details>

<details>
<summary><strong>Interview Sessions</strong></summary>

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/interviews/sessions` | Create a new session |
| `GET` | `/interviews/sessions` | List all sessions |
| `GET` | `/interviews/sessions/{session_id}` | Get session details |
| `DELETE` | `/interviews/sessions/{session_id}` | Delete a session |
| `POST` | `/interviews/sessions/{session_id}/messages` | Add a message |
| `GET` | `/interviews/sessions/{session_id}/messages` | List messages |
| `POST` | `/interviews/transcribe` | Transcribe an audio file |
| `POST` | `/interviews/generate` | Generate an AI response |

</details>

---

## Project Structure

```
server/
├── auth.py              # JWT & API key authentication logic
├── database.py          # Database engine & session factory
├── db.py                # SQLAlchemy Base declaration
├── init_data.py         # Database seed / migration helper
├── main.py              # FastAPI app, lifespan, middleware
├── models.py            # SQLAlchemy ORM models
├── requirements.txt     # Pinned dependencies
├── start.bat            # Windows quick-start script
└── routes/
    ├── __init__.py
    ├── demo_requests.py # Demo lead capture endpoints
    ├── interviews.py    # Session & AI endpoints
    ├── profiles.py      # User profile endpoints
    └── users.py         # Auth & API key endpoints
└── utils/
    ├── email_sender.py       # Transactional email helper
    └── telegram_notifier.py  # Telegram notification helper
```

---

## Roadmap & Known Issues

- [ ] **PostgreSQL migration guide** — document production-grade DB setup
- [ ] **Streaming responses** — stream GPT tokens to the client via SSE for lower perceived latency
- [ ] **Refresh token support** — JWT refresh flow is not yet implemented
- [ ] **Rate limiting** — no per-IP or per-key rate limiter in place yet
- [ ] **Test suite** — unit and integration tests are not yet written
- [ ] **Docker / docker-compose** — containerization for easier deployment

> Found a bug? Please [open an issue](../../issues) with steps to reproduce.

---

## Contributing

Contributions are welcome and appreciated!

1. **Fork** the repository and create a feature branch: `git checkout -b feat/your-feature`
2. **Write clear, focused commits** — one logical change per commit.
3. **Keep PRs small** — large PRs are harder to review. Split when possible.
4. **Open a PR** against `main` with a description of what and why.
5. For significant changes, **open an issue first** to discuss the approach.

Please follow the existing code style and ensure the server starts without errors before submitting.

---
