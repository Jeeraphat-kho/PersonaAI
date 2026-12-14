"""Parser registry and import preview/orchestration."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.services.importers.base import BaseParser, ParsedMessage
from app.services.importers.parsers import (
    ChatGPTParser,
    DiscordParser,
    GenericParser,
    LineParser,
    MessengerParser,
    TelegramParser,
    WhatsAppParser,
)
from app.services.importers.security import safe_extract_zip, validate_upload_bytes


class ParseError(ValueError):
    """Raised when a file cannot be parsed into chat messages."""


class ParserRegistry:
    """Registry of platform-specific and generic chat parsers."""

    def __init__(self) -> None:
        self._parsers: List[BaseParser] = [
            ChatGPTParser(),
            MessengerParser(),
            DiscordParser(),
            TelegramParser(),
            LineParser(),
            WhatsAppParser(),
            GenericParser(),
        ]

    def detect_and_parse(
        self, filename: str, raw_bytes: bytes, preferred_platform: Optional[str] = None
    ) -> Tuple[str, List[ParsedMessage]]:
        """Detect the appropriate parser (or use preferred) and parse messages."""
        if preferred_platform and preferred_platform != "auto":
            for parser in self._parsers:
                if parser.platform_name == preferred_platform:
                    msgs = parser.parse(raw_bytes, filename)
                    return parser.platform_name, msgs

        for parser in self._parsers:
            if parser.can_parse(filename, raw_bytes):
                msgs = parser.parse(raw_bytes, filename)
                if msgs:
                    return parser.platform_name, msgs

        raise ParseError(
            f"Could not parse '{filename}'. Please verify the file format or structure."
        )

    def parse_upload(
        self, filename: str, raw_bytes: bytes, preferred_platform: Optional[str] = None
    ) -> Tuple[str, str, List[ParsedMessage]]:
        """Validate upload (including ZIPs), parse all messages, and sort chronologically."""
        ext = validate_upload_bytes(filename, raw_bytes)
        all_messages: List[ParsedMessage] = []
        detected_platform = "generic"

        if ext == ".zip":
            files = safe_extract_zip(raw_bytes)
            for inner_name, inner_bytes in files:
                platform, msgs = self.detect_and_parse(inner_name, inner_bytes, preferred_platform)
                detected_platform = platform
                all_messages.extend(msgs)
        else:
            detected_platform, all_messages = self.detect_and_parse(
                filename, raw_bytes, preferred_platform
            )

        if not all_messages:
            raise ParseError("No valid chat messages were found in the uploaded file.")

        # Sort chronologically, keeping messages without timestamps in relative order
        all_messages.sort(
            key=lambda m: m.timestamp or datetime.max.replace(tzinfo=timezone.utc)
        )
        return detected_platform, ext.lstrip("."), all_messages


parser_registry = ParserRegistry()
