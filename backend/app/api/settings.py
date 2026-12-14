"""Settings, Dashboard, and Backup/Restore API endpoints."""

from pathlib import Path
import shutil
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.entities import AppSetting, ChatMessage, Dataset, MemoryItem, Persona
from app.schemas.settings import (
    AISettingsOut,
    AISettingsUpdate,
    AITestResponse,
    DashboardStatsOut,
)
from app.services.ai.base import AIProviderConfig
from app.services.ai.kobai_provider import kobai_provider

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _get_setting(db: Session, key: str, default: str = "") -> str:
    row = db.query(AppSetting).filter(AppSetting.key == key).first()
    return row.value if row else default


def _set_setting(db: Session, key: str, value: str, is_secret: bool = False) -> None:
    row = db.query(AppSetting).filter(AppSetting.key == key).first()
    if row:
        row.value = value
        row.is_secret = is_secret
    else:
        db.add(AppSetting(key=key, value=value, is_secret=is_secret))


def get_runtime_ai_config(db: Session) -> AIProviderConfig:
    """Build AIProviderConfig from DB settings, falling back to .env."""
    api_key = _get_setting(db, "openai_api_key", settings.OPENAI_API_KEY)
    base_url = _get_setting(db, "openai_base_url", settings.OPENAI_BASE_URL)
    model = _get_setting(db, "openai_model", settings.OPENAI_MODEL)
    temp = float(_get_setting(db, "temperature", "0.7"))
    top_p = float(_get_setting(db, "top_p", "0.9"))
    max_tokens = int(_get_setting(db, "max_tokens", "1024"))
    ctx_len = int(_get_setting(db, "context_length", "8192"))
    return AIProviderConfig(
        api_key=api_key,
        base_url=base_url,
        model=model,
        temperature=temp,
        top_p=top_p,
        max_tokens=max_tokens,
        context_length=ctx_len,
    )


def _mask_key(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 8:
        return "*" * len(key)
    return f"{key[:4]}...{key[-4:]}"


@router.get("", response_model=AISettingsOut)
def get_settings(db: Session = Depends(get_db)) -> AISettingsOut:
    """Return AI settings with masked API key (never exposes raw secret)."""
    cfg = get_runtime_ai_config(db)
    return AISettingsOut(
        base_url=cfg.base_url,
        model=cfg.model,
        has_api_key=bool(cfg.api_key),
        api_key_masked=_mask_key(cfg.api_key),
        temperature=cfg.temperature,
        top_p=cfg.top_p,
        max_tokens=cfg.max_tokens,
        context_length=cfg.context_length,
    )


@router.put("", response_model=AISettingsOut)
def update_settings(payload: AISettingsUpdate, db: Session = Depends(get_db)) -> AISettingsOut:
    """Update AI provider & generation parameters."""
    if payload.base_url is not None:
        _set_setting(db, "openai_base_url", payload.base_url.strip())
    if payload.model is not None:
        _set_setting(db, "openai_model", payload.model.strip())
    if payload.api_key is not None and payload.api_key.strip():
        _set_setting(db, "openai_api_key", payload.api_key.strip(), is_secret=True)
    if payload.temperature is not None:
        _set_setting(db, "temperature", str(payload.temperature))
    if payload.top_p is not None:
        _set_setting(db, "top_p", str(payload.top_p))
    if payload.max_tokens is not None:
        _set_setting(db, "max_tokens", str(payload.max_tokens))
    if payload.context_length is not None:
        _set_setting(db, "context_length", str(payload.context_length))
    db.commit()
    return get_settings(db)


@router.post("/test-ai", response_model=AITestResponse)
async def test_ai_connection(db: Session = Depends(get_db)) -> AITestResponse:
    """Test connection to the configured KobAI / OpenAI-compatible endpoint."""
    cfg = get_runtime_ai_config(db)
    res = await kobai_provider.check_connection(cfg)
    return AITestResponse(**res)


@router.get("/dashboard", response_model=DashboardStatsOut)
def get_dashboard_stats(db: Session = Depends(get_db)) -> DashboardStatsOut:
    """Return summary counts for the Dashboard."""
    cfg = get_runtime_ai_config(db)
    return DashboardStatsOut(
        persona_count=db.query(Persona).count(),
        dataset_count=db.query(Dataset).count(),
        message_count=db.query(ChatMessage).count(),
        memory_count=db.query(MemoryItem).count(),
        database_status="connected",
        ai_configured=bool(cfg.api_key and cfg.base_url),
    )


@router.post("/backup")
def create_local_backup() -> dict:
    """Create a local ZIP backup of the SQLite database and ChromaDB."""
    settings.ensure_directories()
    backup_path = settings.backups_dir / "personal_replica_backup"
    archive = shutil.make_archive(str(backup_path), "zip", str(settings.DATA_DIR))
    return {"backup_path": str(Path(archive).name), "status": "created"}
