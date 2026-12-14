# Personal Replica — Open-source Localhost AI Chat Simulation

An open-source, privacy-first localhost web application for creating and chatting with **AI Personal Replicas** built from your real chat history. Powered by **FastAPI**, **Next.js**, **SQLite**, **ChromaDB**, and **KobAI** (OpenAI-compatible API).

## Features
- **Multi-format Chat Import**: JSON, JSONL, CSV, TXT, HTML, and ZIP exports from LINE, ChatGPT, Discord, Telegram, WhatsApp, Messenger, and Generic formats.
- **Personality Replication Engine**: Analyzes real messages (including Thai & Unicode, particles, emojis, and sentence structure) with evidence-backed profiles.
- **3-Tier Memory System**: Short-term, Long-term, and Episodic memories with ChromaDB semantic search, source tracking, and false-memory prevention.
- **Multi-Persona Isolation**: Each Persona has isolated datasets, personality profiles, and vector collections.
- **KobAI Integration**: Configurable OpenAI-compatible API, streaming SSE responses, and generation parameters.
- **100% Local Storage**: Raw uploads, SQLite DB, and ChromaDB remain on your machine.

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+

### 1. Setup Environment
```bash
cp .env.example .env
```
Edit `.env` or configure your KobAI API key later in the **Settings** page.

### 2. Install Dependencies
**Backend:**
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\pip install -r requirements.txt
# Linux/macOS:
.venv/bin/pip install -r requirements.txt
```

**Frontend:**
```bash
cd frontend
npm install
```

### 3. Run Locally
- **Windows:** Double-click `start.bat` or run `.\start.bat`
- **Linux/macOS:** `chmod +x start.sh && ./start.sh`

Open **http://localhost:3000** in your browser.

## Backup & Restore
- **Backup**: Click **Create Local Backup** in the **Settings** page (or copy the `./data` folder).
- **Restore**: Replace `./data` with your backed-up folder while the server is stopped.
