"""Security utilities for file upload validation, path traversal, and ZIP bomb protection."""

from io import BytesIO
from pathlib import Path
import re
from typing import List, Tuple
import uuid
import zipfile

from app.core.config import settings

MAX_ZIP_FILES = 500
MAX_ZIP_RATIO = 100
ALLOWED_EXTENSIONS = {".json", ".jsonl", ".csv", ".txt", ".html", ".htm", ".zip"}


class UploadSecurityError(ValueError):
    """Raised when an uploaded file fails security validation."""


def sanitize_filename(filename: str) -> str:
    """Strip directory components and unsafe characters from a filename."""
    base = Path(filename).name
    cleaned = re.sub(r"[^A-Za-z0-9._\-\u0E00-\u0E7F ]+", "_", base).strip()
    if not cleaned:
        return "upload.txt"
    return cleaned


def validate_upload_bytes(filename: str, data: bytes) -> str:
    """Validate file extension and size limit. Returns normalized extension."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise UploadSecurityError(f"Unsupported file format: {ext or 'unknown'}")
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(data) > max_bytes:
        raise UploadSecurityError(
            f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB"
        )
    if len(data) == 0:
        raise UploadSecurityError("Uploaded file is empty")
    return ext


def safe_extract_zip(data: bytes) -> List[Tuple[str, bytes]]:
    """Safely extract supported files from a ZIP archive with ZIP bomb & path traversal checks."""
    max_uncompressed = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024 * 5
    extracted: List[Tuple[str, bytes]] = []
    total_uncompressed = 0

    try:
        with zipfile.ZipFile(BytesIO(data), "r") as zf:
            infos = zf.infolist()
            if len(infos) > MAX_ZIP_FILES:
                raise UploadSecurityError(f"ZIP contains too many files (max {MAX_ZIP_FILES})")

            for info in infos:
                if info.is_dir():
                    continue
                if ".." in Path(info.filename).parts or info.filename.startswith(("/", "\\")):
                    raise UploadSecurityError(f"Unsafe path in ZIP: {info.filename}")

                ext = Path(info.filename).suffix.lower()
                if ext not in ALLOWED_EXTENSIONS or ext == ".zip":
                    continue

                if info.compress_size > 0 and (info.file_size / info.compress_size) > MAX_ZIP_RATIO:
                    raise UploadSecurityError("ZIP bomb detected (excessive compression ratio)")

                total_uncompressed += info.file_size
                if total_uncompressed > max_uncompressed:
                    raise UploadSecurityError("ZIP uncompressed size exceeds safety limit")

                content = zf.read(info.filename)
                extracted.append((sanitize_filename(info.filename), content))
    except zipfile.BadZipFile as exc:
        raise UploadSecurityError("Invalid or corrupted ZIP archive") from exc

    if not extracted:
        raise UploadSecurityError("No supported chat files found inside ZIP archive")
    return extracted


def save_raw_upload(persona_id: int, filename: str, data: bytes) -> str:
    """Persist an immutable copy of the raw uploaded file."""
    settings.ensure_directories()
    safe_name = sanitize_filename(filename)
    persona_dir = settings.raw_uploads_dir / f"persona_{persona_id}"
    persona_dir.mkdir(parents=True, exist_ok=True)
    target_path = persona_dir / f"{uuid.uuid4().hex}_{safe_name}"
    target_path.write_bytes(data)
    return str(target_path)
