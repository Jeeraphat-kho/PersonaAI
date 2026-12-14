"""Application configuration loaded from environment variables."""

from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings. Never hardcode secrets here."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Personal Replica API"
    APP_VERSION: str = "0.1.0"

    # Server
    BACKEND_HOST: str = "127.0.0.1"
    BACKEND_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Storage & Database
    DATA_DIR: Path = Path("./data")
    DATABASE_URL: str = "sqlite:///./data/replica.db"
    CHROMA_PERSIST_DIR: Path = Path("./data/chroma_db")
    MAX_UPLOAD_SIZE_MB: int = 100

    # AI Provider (configurable via .env or Settings UI)
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://kob-ai.dev/v1"
    OPENAI_MODEL: str = "glm-5.3-flash"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def raw_uploads_dir(self) -> Path:
        """Directory for immutable raw uploaded chat files."""
        return self.DATA_DIR / "raw_uploads"

    @property
    def backups_dir(self) -> Path:
        """Directory for local backup archives."""
        return self.DATA_DIR / "backups"

    def ensure_directories(self) -> None:
        """Create required local storage directories if they do not exist."""
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.raw_uploads_dir.mkdir(parents=True, exist_ok=True)
        self.backups_dir.mkdir(parents=True, exist_ok=True)
        self.CHROMA_PERSIST_DIR.mkdir(parents=True, exist_ok=True)


settings = Settings()
