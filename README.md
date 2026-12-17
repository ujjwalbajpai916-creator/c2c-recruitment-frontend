# C2C Pulse — AI-Powered C2C Recruitment & Outreach Automation System

A modular, full-stack platform for managing USA-based Corp-to-Corp (C2C) contract opportunities with multi-candidate support, AI resume customization, human-approved Gmail/SMTP outreach, threaded follow-ups, IMAP reply detection, and analytics.

## Key Features
- **Candidate Management**: Multi-candidate profiles, skills, work authorization, relocation/availability, and DOCX/PDF resume ingestion.
- **Recruiter & Job Discovery**: Manual lead entry, CSV import with interactive pre-commit review screen, email validation, duplicate detection, configurable role/location/exclusion rules, and authorized URL/API ingestion.
- **AI Resume Customization Engine**: Transparent JD keyword extraction & skill match scoring, Gemini / Groq / OpenRouter integration with automatic fallback, strict anti-fabrication validation, formatting-preserving DOCX generation, PDF export, side-by-side comparison, and human approval gate.
- **Personalized Email Campaigns**: AI-drafted outreach emails, inline editor, regenerate/approve/reject workflow, and safe Gmail OAuth 2.0 or SMTP dispatch with PDF attachments.
- **Follow-up Automation & IMAP Reply Detection**: Configurable follow-up interval (default 7 days), RFC 5322 email threading (`Message-ID`, `In-Reply-To`, `References`), automatic reply & opt-out detection via IMAP, and reply inbox.
- **Analytics & Reporting**: Live KPIs, Recharts outreach & reply-rate visualizations, candidate-wise & role-wise tables, and downloadable CSV / HTML reports.
- **Security & Compliance**: Encrypted credential storage, optional JWT authentication & RBAC, configurable daily/hourly rate limits, audit logging, and database backup support.

## Project Structure
```text
c2c-recruitment-automation/
├── backend/
│   ├── app/
│   │   ├── ai/            # Gemini, Groq, OpenRouter, Mock providers + AIService
│   │   ├── analytics/     # KPI engine & CSV/HTML report generator
│   │   ├── automation/    # Compliant Playwright helper
│   │   ├── email/         # Gmail OAuth, SMTP, IMAP sync, rate limits & opt-out guards
│   │   ├── integrations/  # CSV & authorized JSON feed connectors
│   │   ├── models/        # SQLAlchemy ORM models
│   │   ├── repositories/  # Settings & audit repositories
│   │   ├── resume/        # DOCX/PDF parser, matcher, validator, generator, PDF converter
│   │   ├── routes/        # FastAPI REST routers
│   │   ├── schemas/       # Pydantic v2 schemas
│   │   ├── services/      # Business orchestration services
│   │   └── utils/         # Crypto, security/JWT, validators, logger
│   ├── alembic/           # Database migrations (SQLite & PostgreSQL)
│   ├── tests/             # Pytest unit & integration tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/              # React + Vite + Tailwind + Lucide + Recharts
├── storage/               # Uploaded resumes, customized DOCX/PDF, reports, backups
├── docs/                  # Architecture & compliance docs
├── scripts/               # CLI helpers (demo seeder, DB backup)
├── docker-compose.yml
├── start.bat
└── start.ps1
```

## Quick Start (Windows / Local Development)

### 1. Backend Setup
```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```
Edit `backend\.env` with your AI keys (`GEMINI_API_KEY`, `GROQ_API_KEY`, or `OPENROUTER_API_KEY`) and Gmail/SMTP/IMAP settings (or configure them in the UI under **AI Settings** and **Application Settings**).

Run database migrations (optional — tables auto-initialize on startup):
```powershell
alembic upgrade head
```

Start the FastAPI backend:
```powershell
uvicorn app.main:app --reload
```
Backend API docs will be available at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 3. One-Click Windows Startup
After completing initial installation (`pip install` and `npm install`), run:
- `start.bat` or `.\start.ps1`

### 4. Docker Compose (PostgreSQL + Backend + Frontend)
```bash
docker-compose up --build
```

## Running Automated Tests
Tests mock external AI and email transports and require no live API keys:
```powershell
cd backend
venv\Scripts\activate
pytest -v
```

## Required Environment Variables
See `backend/.env.example` for the full reference:
- `SECRET_KEY`: Random secret used for JWT signing and encrypting stored API keys.
- `DATABASE_URL`: `sqlite:///./c2c_recruitment.db` (local) or PostgreSQL connection string.
- `GEMINI_API_KEY` / `GROQ_API_KEY` / `OPENROUTER_API_KEY`: AI provider keys.
- `EMAIL_TRANSPORT_MODE`: `smtp`, `gmail_oauth`, or `mock`.
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` (e.g., Gmail App Password).
- `IMAP_HOST`, `IMAP_PORT`, `IMAP_USERNAME`, `IMAP_PASSWORD`.
- `GMAIL_CREDENTIALS_FILE`, `GMAIL_TOKEN_FILE` (when using Gmail OAuth 2.0).

## Documentation
- [Architecture Overview](docs/ARCHITECTURE.md)
- [Compliance & Security](docs/COMPLIANCE_AND_SECURITY.md)
