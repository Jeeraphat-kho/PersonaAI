@echo off
echo ===================================================
echo  Personal Replica - Localhost AI Chat Simulation
echo ===================================================

if not exist ".env" (
    echo Creating .env from .env.example...
    copy .env.example .env >nul
)

echo Starting Backend (FastAPI on http://127.0.0.1:8000)...
start "Personal Replica Backend" cmd /k "cd backend && .venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000"

echo Starting Frontend (Next.js on http://localhost:3000)...
start "Personal Replica Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo Open http://localhost:3000 in your browser.
