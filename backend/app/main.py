"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.chat import router as chat_router
from app.api.datasets import router as datasets_router
from app.api.memory import router as memory_router
from app.api.personality import router as personality_router
from app.api.personas import router as personas_router
from app.api.settings import router as settings_router
from app.core.config import settings
from app.core.database import Base, engine, get_db
from app.core.logging import logger


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize local directories and database schema on startup."""
    settings.ensure_directories()
    Base.metadata.create_all(bind=engine)
    logger.info("Personal Replica backend initialized")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(personas_router)
app.include_router(datasets_router)
app.include_router(personality_router)
app.include_router(memory_router)
app.include_router(settings_router)
app.include_router(chat_router)


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)) -> dict:
    """Check backend and SQLite database health."""
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "database": "connected",
    }
