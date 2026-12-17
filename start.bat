@echo off
echo Starting C2C Recruitment & Outreach Automation System...
start "C2C Backend" cmd /k "cd /d %~dp0backend && call venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"
start "C2C Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"
echo Backend running at http://127.0.0.1:8000 (API docs: /docs)
echo Frontend running at http://localhost:5173
