# Contributing to Personal Replica

Thank you for your interest in contributing!

## Development Setup
1. Follow the installation steps in `README.md`.
2. Run backend tests before submitting a PR:
   ```bash
   cd backend
   .venv/Scripts/python -m pytest tests/ -v
   ```
3. Verify the frontend builds cleanly:
   ```bash
   cd frontend
   npm run build
   ```

## Adding a New Chat Parser
1. Subclass `BaseParser` in `backend/app/services/importers/parsers.py`.
2. Implement `can_parse()` and `parse()`.
3. Register the parser in `ParserRegistry` (`backend/app/services/importers/registry.py`).
4. Add unit tests in `backend/tests/`.
