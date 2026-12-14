#!/usr/bin/env bash
set -e

echo "==================================================="
echo " Personal Replica - Localhost AI Chat Simulation"
echo "==================================================="

if [ ! -f ".env" ]; then
  echo "Creating .env from .env.example..."
  cp .env.example .env
fi

echo "Starting Backend (FastAPI on http://127.0.0.1:8000)..."
(cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000) &
BACKEND_PID=$!

echo "Starting Frontend (Next.js on http://localhost:3000)..."
(cd frontend && npm run dev) &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
echo "Open http://localhost:3000 in your browser."
wait
