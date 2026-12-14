# Architecture & Coding Standards

## Overview
Personal Replica is a local-first, open-source AI Chat Simulation platform. All user data, raw chat exports, SQLite databases, and ChromaDB vector stores remain on the user's machine.

## Directory Structure
- `backend/`: FastAPI application, SQLAlchemy models, modular services
  - `app/core/`: Configuration, database, security, logging (no PII/API keys in logs)
  - `app/models/`: SQLAlchemy ORM models
  - `app/schemas/`: Pydantic request/response schemas
  - `app/api/`: FastAPI route handlers
  - `app/services/importers/`: Modular chat parsers (ChatGPT, LINE, Discord, Telegram, WhatsApp, Messenger, Generic)
  - `app/services/personality/`: Personality Replication Engine
  - `app/services/memory/`: 3-tier Memory System (Short-term, Long-term, Episodic) + ChromaDB semantic search
  - `app/services/ai/`: Modular AI Provider interface + KobAI (OpenAI-compatible) implementation
- `frontend/`: Next.js (App Router) + React + TypeScript + Tailwind CSS
- `data/`: Local storage for SQLite, ChromaDB, raw uploads, and backups (gitignored)

## Coding Standards
- **Python**: Type hints on all functions, docstrings on modules/classes/functions, modular single-responsibility services, parameterized SQLAlchemy queries, no hardcoded secrets.
- **TypeScript**: Strict mode, explicit interfaces for API payloads, clean component separation.
- **Privacy & Security**: Raw files are never modified; path traversal & ZIP bomb protections on all uploads; API keys are never exposed to frontend or written to logs.
