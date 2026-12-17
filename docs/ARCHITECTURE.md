# System Architecture — C2C Recruitment & Outreach Automation

## 1. Overview
The platform follows a clean layered architecture separating HTTP routing, business services, database models/repositories, AI provider adapters, document processing, and email transports.

## 2. Backend Layers (`backend/app/`)
- **`routes/`**: FastAPI REST endpoints with Pydantic v2 validation and optional JWT/RBAC enforcement.
- **`services/`**: Orchestration layer (`lead_service.py`, `resume_service.py`, `outreach_service.py`, `followup_service.py`, `backup_service.py`, `demo_service.py`).
- **`models/` & `repositories/`**: SQLAlchemy 2.0 ORM entities (`User`, `Candidate`, `Resume`, `Recruiter`, `JobPost`, `Outreach`, `FollowUp`, `EmailReply`, `AIUsageLog`, `AuditLog`, `AppSetting`, `FilterRule`) supporting SQLite and PostgreSQL via Alembic migrations.
- **`ai/`**: Unified `BaseAIProvider` interface with `GeminiProvider`, `GroqProvider`, `OpenRouterProvider`, and offline `MockAIProvider`, managed by `AIService` with retries, timeouts, automatic fallback, JSON parsing, and token usage logging.
- **`resume/`**: DOCX/PDF parser (`python-docx`, `pypdf`), transparent keyword/experience matcher, anti-fabrication validator, formatting-preserving DOCX customizer, and PDF converter (`docx2pdf` on Windows + ReportLab fallback).
- **`email/`**: `GmailOAuthSender` (Gmail API OAuth 2.0), `SMTPSender`, `MockEmailTransport`, `IMAPReplySync`, and safety guards (rate limits, consent/suppression checks, opt-out intent detection).
- **`analytics/`**: Real-time KPI computation (`Reply Rate = (Replies / Sent) * 100`), candidate/role breakdowns, CSV and HTML report exports.

## 3. Frontend (`frontend/src/`)
- React 18 + Vite + Tailwind CSS + Lucide icons + Recharts.
- Dark SaaS dashboard with 11 dedicated views connected to the FastAPI backend via Axios (`/api/*` proxied to `127.0.0.1:8000` in development).
