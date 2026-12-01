# JobSeek

JobSeek is a full-stack job portal that helps people discover opportunities, manage applications, communicate with recruiters, and get personalized career guidance from **SeekBot AI**.

The repository contains three services that run together during development:

| Service | Directory | Technology | Default URL |
| --- | --- | --- | --- |
| Web application | [`frontend/`](./frontend/) | React 19, TypeScript, Vite, Tailwind CSS | http://localhost:5173 |
| System API | [`backend/`](./backend/) | Django 6, Django REST Framework, SQLite | http://127.0.0.1:8000 |
| AI career agent | [`seekbot-ai/`](./seekbot-ai/) | FastAPI, Uvicorn, Hugging Face-compatible chat API | http://127.0.0.1:8001 |

The Django service is the system of record. SeekBot AI does not connect directly to the database; it calls Django over HTTP and forwards the caller's authorization context.

## Features

- Email/password authentication and Google/GitHub OAuth
- Corporate and domestic job listings
- Job search, filtering, saved jobs, viewed jobs, and interaction statistics
- Job applications with status transitions, timelines, notes, interviews, and offers
- Profile, skills, profile-picture, and resume management
- One-to-one messaging over Django Channels/WebSockets
- Persistent SeekBot chat sessions and messages
- AI-assisted resume review, job recommendations, readiness checks, application strategy, skill guidance, project suggestions, and career progress support
- Multi-objective SeekBot agent pipeline with deterministic fast paths and optional LLM planning

## Architecture

```text
Browser (React/Vite)
        |
        | REST, OAuth, media, WebSocket
        v
Django API (users, jobs, applications, messaging, chat persistence)
        |
        | authenticated HTTP calls
        v
SeekBot AI (FastAPI agent and tools)
        |
        v
Hugging Face-compatible model endpoint
```

In development, the frontend calls Django at `http://127.0.0.1:8000/api` and SeekBot AI at `http://127.0.0.1:8001`. In the Vercel build, both use the same public origin through `/api` and `/seekbot`.

## Deploy to Vercel

See [DEPLOYMENT.md](./DEPLOYMENT.md) for the single-project deployment, required private storage, environment variables, database initialization, Preview checks, and rollback steps.

## Prerequisites

- Windows 10/11
- Python 3.13 or a compatible version supported by the installed dependencies
- Node.js and npm
- Git
- A Hugging Face token and model name for AI responses
- OAuth credentials and SMTP credentials only if those features are needed locally

## Quick start on Windows

Clone the repository and create the service environments:

```powershell
git clone https://github.com/abhi-v-10/JobSeek-Rebuild.git
cd JobSeek-Rebuild

cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r django_requirements.txt
python manage.py migrate
cd ..

cd seekbot-ai
py -m venv .aivenv
.\.aivenv\Scripts\Activate.ps1
pip install -r ai_requirements.txt
cd ..

cd frontend
npm install
cd ..
```

If PowerShell blocks activation scripts, either use a shell with the appropriate execution policy or run the environment's Python directly, for example `backend\.venv\Scripts\python.exe`.

### Configure environment variables

Create `backend\.env`:

```dotenv
DJANGO_SECRET_KEY=replace-with-a-development-secret

# Optional OAuth
GOOGLE_OAUTH_CLIENT_ID=
GOOGLE_OAUTH_CLIENT_SECRET=
GITHUB_OAUTH_CLIENT_ID=
GITHUB_OAUTH_CLIENT_SECRET=

# Optional email/password-reset configuration
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
DEFAULT_FROM_EMAIL=JobSeek <jobseek@example.com>
```

Create `seekbot-ai\.env`:

```dotenv
HF_TOKEN=your-hugging-face-token
HF_MODEL=Qwen/Qwen3-14B
DJANGO_API_BASE_URL=http://127.0.0.1:8000/api
DJANGO_INTERNAL_TOKEN=

# Optional agent controls
SEEKBOT_AGENT_MODE=agent
SEEKBOT_AGENT_PLANNER=true
SEEKBOT_AGENT_MAX_WORKERS=4
SEEKBOT_AGENT_MAX_OBJECTIVES=4
SEEKBOT_AGENT_PLANNER_MAX_TOKENS=400
SEEKBOT_AGENT_CONFIRM_WRITES=true
SEEKBOT_AGENT_DEBUG_PLAN=false
```

Never commit real credentials. The frontend uses local API defaults in development; optional public URL overrides are documented in `frontend/.env.example`.

### Start the services

Run each command in a separate terminal:

```powershell
# Terminal 1: Django API
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py runserver
```

```powershell
# Terminal 2: React frontend
cd frontend
npm run dev
```

`npm run dev` is the Vite development script defined in `frontend\package.json`.

```powershell
# Terminal 3: SeekBot AI
cd seekbot-ai
.\.aivenv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8001
```

Alternatively, run [`start-dev.bat`](./start-dev.bat) to open all three services in Windows Terminal tabs. The script assumes the repository is located at `C:\job-seek`; update its paths if the repository is elsewhere.

Open the application at http://localhost:5173.

## Development commands

### Backend

Run migrations, create an administrator, and run tests:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py test
```

The Django admin is available at http://127.0.0.1:8000/admin/.

### Frontend

```powershell
cd frontend
npm run build
npm run lint
npm run preview
```

### SeekBot AI

The SeekBot tests are standalone Python scripts rather than pytest-discovered tests:

```powershell
cd seekbot-ai
.\.aivenv\Scripts\Activate.ps1
python tests\test_agent_planner.py
python tests\test_agent_pipeline.py
python tests\test_routing.py
python tests\test_voice.py
python tests\test_strategy_scoring.py
python tests\test_resume_optimizer.py
```

The FastAPI health and chat routes are exposed at:

- `GET /health`
- `POST /chat`

## Backend API areas

Django routes API functionality under `/api/`:

| Prefix | Responsibility |
| --- | --- |
| `/api/users/` | User profiles, skills, resumes, and authentication-related operations |
| `/api/jobs/` | Job listing, search, saved/viewed jobs, and job interactions |
| `/api/applications/` | Applications, timelines, notes, interviews, and offers |
| `/api/messages/` | Messaging endpoints and WebSocket support |
| `/api/chat/` | SeekBot chat sessions and message persistence |
| `/api/auth/` | Password-reset OTP flow |

OAuth endpoints are under `/accounts/`. Media files are served by Django during local development.

## SeekBot agent pipeline

SeekBot defaults to the objective-driven `agent` mode:

```text
build_plan -> load_context -> execute_plan -> verify -> compose
```

- The planner first handles pending write confirmations and deterministic rules.
- Multiple objectives can execute in dependency waves.
- Context is fetched from Django only when requested by the plan.
- Profile skill synchronization is additive and requires confirmation by default.
- Set `SEEKBOT_AGENT_MODE=legacy` to use the preserved single-intent fallback.
- Set `SEEKBOT_AGENT_DEBUG_PLAN=true` only during development to include internal plan metadata in responses.

## Repository layout

```text
.
├── backend/
│   ├── apps/
│   │   ├── users/
│   │   ├── jobs/
│   │   ├── applications/
│   │   ├── messaging/
│   │   └── ai_chat/
│   ├── config/
│   ├── manage.py
│   └── django_requirements.txt
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.ts
├── seekbot-ai/
│   ├── app/
│   │   ├── agent/
│   │   ├── api/
│   │   ├── services/
│   │   └── tools/
│   ├── tests/
│   └── ai_requirements.txt
└── start-dev.bat
```

## Security notes

- Keep `.env` files, OAuth secrets, SMTP passwords, and model tokens out of source control.
- Use a strong, unique `DJANGO_SECRET_KEY` outside local development.
- Restrict CORS and allowed hosts before deploying.
- The default configuration is intended for local development and uses SQLite plus Django-served media.
- Review and replace any historical credentials in older configuration or prototype documentation before deploying.

## Project status

The current implementation is a self-hosted Django/React/FastAPI stack. [`PROJECT_DOCUMENTATION.md`](./PROJECT_DOCUMENTATION.md) describes an earlier Supabase prototype and is retained as historical reference; it is not the source of truth for the current runtime. The SeekBot product document [`seekbot-ai/seekbot-ai.md`](./seekbot-ai/seekbot-ai.md) includes roadmap ideas in addition to implemented capabilities.
