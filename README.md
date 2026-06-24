# TalentFlow AI

A secure, multi-agent AI recruitment platform that automates and enhances the entire hiring lifecycle using Google Gemini, MCP Servers, and enterprise-grade security.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (Next.js)                       │
│  Dashboard │ Candidates │ Jobs │ Interviews │ HR Copilot        │
└─────────────────────────┬───────────────────────────────────────┘
                          │ REST API (JWT Auth)
┌─────────────────────────▼───────────────────────────────────────┐
│                     BACKEND (FastAPI)                           │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                   11 AI AGENTS (Gemini)                 │   │
│  │  Resume │ Screening │ Categorization │ Summary          │   │
│  │  Communication │ Scheduling │ Assignment │ Readiness    │   │
│  │  Intelligence │ Security │ HR Copilot                   │   │
│  └──────────────────────┬──────────────────────────────────┘   │
│                         │                                       │
│  ┌──────────────────────▼──────────────────────────────────┐   │
│  │                    MCP SERVERS                          │   │
│  │  Candidate MCP │ Resume MCP │ Calendar MCP │ Email MCP  │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  JWT Auth │ RBAC │ Audit Logging │ Role Guards                  │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                    PostgreSQL + Redis                           │
└─────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15, TypeScript, Tailwind CSS, Recharts |
| Backend | Python, FastAPI, SQLAlchemy (async) |
| AI Agents | Google Gemini 1.5 Pro |
| Database | PostgreSQL 16 |
| Cache | Redis 7 |
| Email | Gmail API |
| Calendar | Google Calendar API |
| Auth | JWT + RBAC |
| Container | Docker + Docker Compose |

---

## 11 AI Agents

| Agent | Role |
|-------|------|
| **ResumeAgent** | Parses PDF/DOCX resumes → structured profiles |
| **ScreeningAgent** | Match scores, strengths, gaps vs job descriptions |
| **CategorizationAgent** | Classifies candidates into departments |
| **SummaryAgent** | Generates recruiter-friendly candidate summaries |
| **CommunicationAgent** | Sends personalized emails via Gmail API |
| **SchedulingAgent** | Creates Google Calendar interviews, respects preferences |
| **AssignmentAgent** | Auto-assigns best-fit interviewers by expertise |
| **ReadinessAgent** | Generates interviewer prep briefs + questions |
| **IntelligenceAgent** | Tracks candidate growth across hiring cycles |
| **SecurityAgent** | RBAC enforcement at agent layer |
| **HRCopilotAgent** | Natural language HR query interface |

---

## 4 MCP Servers

| MCP | Responsibility |
|-----|---------------|
| **CandidateMCP** | Candidate profiles, history, preferences, memory |
| **ResumeMCP** | Resume storage, text extraction, parsed data |
| **CalendarMCP** | Google Calendar event creation/management |
| **EmailMCP** | Gmail API email delivery + templates |

---

## Role-Based Access Control

| Role | Access |
|------|--------|
| `admin` | Full platform access |
| `hr` | All candidates, audit logs, job management |
| `recruiter` | Candidate pipeline, email, scheduling |
| `backend_interviewer` | Backend/AI/ML/DevOps candidates only |
| `frontend_interviewer` | Frontend candidates only |

---

## Quick Start

### Prerequisites
- Docker + Docker Compose
- Google Gemini API key ([get one here](https://aistudio.google.com))

### 1. Clone & configure

```bash
git clone https://github.com/your-org/talentflow-ai
cd talentflow-ai

# Backend
cp backend/.env.example backend/.env
# Edit backend/.env and set GOOGLE_API_KEY

# Frontend  
cp frontend/.env.local.example frontend/.env.local
```

### 2. Start all services

```bash
docker-compose up -d
```

### 3. Seed demo data

```bash
docker-compose exec backend python seed.py
```

### 4. Access the platform

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

---

## Demo Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@talentflow.ai | admin123 |
| HR Manager | hr@talentflow.ai | hr123 |
| Recruiter | recruiter@talentflow.ai | rec123 |
| Backend Interviewer | backend@talentflow.ai | back123 |
| Frontend Interviewer | frontend@talentflow.ai | front123 |

---

## Local Development (without Docker)

### Backend

```bash
cd backend

# Create virtual env
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env — set DATABASE_URL, GOOGLE_API_KEY

# Start PostgreSQL (or use local instance)
# Create database: createdb talentflow

# Seed demo data
python seed.py

# Run server
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Configure
cp .env.local.example .env.local

# Run dev server
npm run dev
```

---

## Key Features

### Candidate Intelligence (Reapplication Memory)
When a candidate reapplies, TalentFlow AI automatically:
- Surfaces their full application history
- Shows previous rejection reasons
- Identifies new skills and certifications
- Generates a growth assessment
- Updates the hiring recommendation

### Candidate Memory System
The platform remembers candidate scheduling preferences:
```
Candidate: "I'm unavailable on Tuesdays"
→ System stores preference
→ Future scheduling automatically avoids Tuesdays
```

### HR Copilot (Natural Language)
```
"Show backend candidates with FastAPI experience"
→ Returns filtered list with insights

"Which candidates are waiting for interview feedback?"
→ Returns pipeline status

"Show candidates rejected for weak system design"
→ Historical analysis
```

### Multi-Agent Pipeline
Resume Upload → Parse (ResumeAgent) → Categorize (CategorizationAgent) → Summarize (SummaryAgent) → Screen (ScreeningAgent) → Schedule (SchedulingAgent + AssignmentAgent) → Prepare (ReadinessAgent) → Communicate (CommunicationAgent)

---

## API Documentation

FastAPI auto-generates interactive docs at `/docs` (Swagger UI) and `/redoc`.

### Key Endpoints

```
POST /api/v1/auth/login              — Login
GET  /api/v1/auth/me                 — Current user
GET  /api/v1/candidates              — List candidates
POST /api/v1/candidates/upload       — Upload & parse resume
GET  /api/v1/candidates/{id}         — Candidate profile
POST /api/v1/candidates/{id}/screen  — AI screening
GET  /api/v1/candidates/{id}/history — Application history
GET  /api/v1/jobs                    — List jobs
POST /api/v1/jobs                    — Create job
POST /api/v1/interviews/schedule     — Schedule interview
GET  /api/v1/interviews/{id}/brief   — AI prep brief
POST /api/v1/agents/copilot          — HR Copilot
POST /api/v1/agents/email/send       — Send email
GET  /api/v1/dashboard/stats         — Dashboard stats
GET  /api/v1/dashboard/pipeline      — Kanban pipeline
GET  /api/v1/dashboard/audit-logs    — Audit trail
```

---

## Deployment

### Frontend → Vercel

```bash
cd frontend
npx vercel --prod
# Set env: NEXT_PUBLIC_API_URL=https://your-backend.run.app
```

### Backend → Google Cloud Run

```bash
cd backend
gcloud builds submit --tag gcr.io/PROJECT_ID/talentflow-backend
gcloud run deploy talentflow-backend \
  --image gcr.io/PROJECT_ID/talentflow-backend \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars "DATABASE_URL=...,GOOGLE_API_KEY=..."
```

### Database → Cloud SQL (PostgreSQL)

```bash
gcloud sql instances create talentflow-db \
  --database-version=POSTGRES_16 \
  --tier=db-f1-micro \
  --region=us-central1
```

---

## Security

- JWT tokens with configurable expiry (default 8h)
- RBAC enforced at API and agent layer
- All data access logged to audit trail
- Sensitive fields filtered by role
- File upload type and size validation
- SQL injection prevented via SQLAlchemy ORM
- CORS configured to allowed origins only

---

## Audit Logging

Every significant action is logged:
- `resume_view` — Who viewed which candidate
- `resume_upload` — New resume submissions  
- `candidate_status_update` — Pipeline changes
- `interview_scheduled` — Interview bookings
- `user_login` / `user_register` — Auth events
- `candidate_screened` — AI screening runs

---

## License

MIT
