"""Base classes and data structures for modular chat importers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from typing import List, Optional


@dataclass
class ParsedMessage:
    """Normalized representation of a single imported chat message."""

    sender_name: str
    content: str
    timestamp: Optional[datetime] = None
    conversation_key: str = "default"


def compute_content_hash(
    sender_name: str, content: str, timestamp: Optional[datetime]
) -> str:
    """Compute deterministic SHA-256 hash for duplicate message detection."""
    ts_str = timestamp.astimezone(timezone.utc).isoformat() if timestamp else ""
    raw = f"{sender_name.strip()}|{ts_str}|{content.strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class BaseParser(ABC):
    """Abstract base class for platform-specific and generic chat parsers."""

    platform_name: str = "generic"

    @abstractmethod
    def can_parse(self, filename: str, raw_bytes: bytes) -> bool:
        """Return True if this parser can handle the given file."""

    @abstractmethod
    def parse(self, raw_bytes: bytes, filename: str) -> List[ParsedMessage]:
        """Parse raw bytes into a list of ParsedMessage objects."""
