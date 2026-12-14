"""Platform-specific and generic chat parsers."""

import csv
from datetime import datetime, timezone
from io import StringIO
import json
from pathlib import Path
import re
from typing import Any, List, Optional
from bs4 import BeautifulSoup
from dateutil import parser as date_parser

from app.services.importers.base import BaseParser, ParsedMessage


def _decode_text(raw_bytes: bytes) -> str:
    """Decode bytes supporting UTF-8 (with BOM) and Thai/Unicode fallbacks."""
    for encoding in ("utf-8-sig", "utf-8", "cp874", "tis-620", "latin-1"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw_bytes.decode("utf-8", errors="replace")


def _parse_timestamp(value: Any) -> Optional[datetime]:
    """Parse epoch seconds/ms or ISO/human date strings into UTC datetime."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        ts = float(value)
        if ts > 1e12:
            ts /= 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    if isinstance(value, str):
        try:
            dt = date_parser.parse(value)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            return None
    return None


class ChatGPTParser(BaseParser):
    """Parser for ChatGPT conversations.json exports."""

    platform_name = "chatgpt"

    def can_parse(self, filename: str, raw_bytes: bytes) -> bool:
        if Path(filename).suffix.lower() != ".json":
            return False
        try:
            data = json.loads(_decode_text(raw_bytes))
            if isinstance(data, list) and data and isinstance(data[0], dict) and "mapping" in data[0]:
                return True
            if isinstance(data, dict) and "mapping" in data:
                return True
        except Exception:
            return False
        return False

    def parse(self, raw_bytes: bytes, filename: str) -> List[ParsedMessage]:
        data = json.loads(_decode_text(raw_bytes))
        conversations = data if isinstance(data, list) else [data]
        results: List[ParsedMessage] = []

        for idx, conv in enumerate(conversations):
            conv_key = str(conv.get("id") or conv.get("title") or f"chatgpt_{idx}")
            mapping = conv.get("mapping", {})
            for node in mapping.values():
                msg = node.get("message") if isinstance(node, dict) else None
                if not msg:
                    continue
                author = msg.get("author", {}).get("role", "unknown")
                if author == "system":
                    continue
                content_obj = msg.get("content", {})
                parts = content_obj.get("parts", []) if isinstance(content_obj, dict) else []
                text = "\n".join(str(p) for p in parts if isinstance(p, str)).strip()
                if not text:
                    continue
                ts = _parse_timestamp(msg.get("create_time"))
                results.append(
                    ParsedMessage(
                        sender_name=author,
                        content=text,
                        timestamp=ts,
                        conversation_key=conv_key,
                    )
                )
        return results


def _fix_messenger_mojibake(text: str) -> str:
    """Fix Facebook Messenger JSON UTF-8-as-Latin-1 mojibake (e.g. \\u00e0\\u00b8...)."""
    try:
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


class MessengerParser(BaseParser):
    """Parser for Facebook Messenger JSON exports."""

    platform_name = "messenger"

    def can_parse(self, filename: str, raw_bytes: bytes) -> bool:
        if Path(filename).suffix.lower() != ".json":
            return False
        try:
            data = json.loads(_decode_text(raw_bytes))
            return (
                isinstance(data, dict)
                and "messages" in data
                and "participants" in data
                and isinstance(data["messages"], list)
            )
        except Exception:
            return False

    def parse(self, raw_bytes: bytes, filename: str) -> List[ParsedMessage]:
        data = json.loads(_decode_text(raw_bytes))
        conv_key = str(data.get("thread_path") or Path(filename).stem)
        results: List[ParsedMessage] = []
        for msg in data.get("messages", []):
            sender = msg.get("sender_name")
            content = msg.get("content")
            if not sender or not content:
                continue
            ts = _parse_timestamp(msg.get("timestamp_ms"))
            results.append(
                ParsedMessage(
                    sender_name=_fix_messenger_mojibake(str(sender)).strip(),
                    content=_fix_messenger_mojibake(str(content)).strip(),
                    timestamp=ts,
                    conversation_key=conv_key,
                )
            )
        return results


class DiscordParser(BaseParser):
    """Parser for DiscordChatExporter JSON format."""

    platform_name = "discord"

    def can_parse(self, filename: str, raw_bytes: bytes) -> bool:
        if Path(filename).suffix.lower() != ".json":
            return False
        try:
            data = json.loads(_decode_text(raw_bytes))
            msgs = data.get("messages") if isinstance(data, dict) else None
            return bool(isinstance(msgs, list) and msgs and isinstance(msgs[0], dict) and "author" in msgs[0])
        except Exception:
            return False

    def parse(self, raw_bytes: bytes, filename: str) -> List[ParsedMessage]:
        data = json.loads(_decode_text(raw_bytes))
        conv_key = str(data.get("channel", {}).get("name") or Path(filename).stem)
        results: List[ParsedMessage] = []
        for msg in data.get("messages", []):
            author = msg.get("author", {})
            sender = author.get("nickname") or author.get("name") or "unknown"
            content = str(msg.get("content") or "").strip()
            if not content:
                continue
            ts = _parse_timestamp(msg.get("timestamp"))
            results.append(
                ParsedMessage(
                    sender_name=str(sender),
                    content=content,
                    timestamp=ts,
                    conversation_key=conv_key,
                )
            )
        return results


class TelegramParser(BaseParser):
    """Parser for Telegram Desktop JSON exports (result.json)."""

    platform_name = "telegram"

    def can_parse(self, filename: str, raw_bytes: bytes) -> bool:
        if Path(filename).suffix.lower() != ".json":
            return False
        try:
            data = json.loads(_decode_text(raw_bytes))
            msgs = data.get("messages") if isinstance(data, dict) else None
            return bool(
                isinstance(msgs, list)
                and msgs
                and isinstance(msgs[0], dict)
                and ("from" in msgs[0] or "from_id" in msgs[0])
            )
        except Exception:
            return False

    def parse(self, raw_bytes: bytes, filename: str) -> List[ParsedMessage]:
        data = json.loads(_decode_text(raw_bytes))
        conv_key = str(data.get("name") or Path(filename).stem)
        results: List[ParsedMessage] = []
        for msg in data.get("messages", []):
            if msg.get("type") != "message":
                continue
            sender = msg.get("from") or msg.get("from_id") or "unknown"
            raw_text = msg.get("text", "")
            if isinstance(raw_text, list):
                content = "".join(
                    part if isinstance(part, str) else str(part.get("text", ""))
                    for part in raw_text
                ).strip()
            else:
                content = str(raw_text).strip()
            if not content:
                continue
            ts = _parse_timestamp(msg.get("date"))
            results.append(
                ParsedMessage(
                    sender_name=str(sender),
                    content=content,
                    timestamp=ts,
                    conversation_key=conv_key,
                )
            )
        return results


class LineParser(BaseParser):
    """Parser for LINE TXT chat history exports."""

    platform_name = "line"
    _DATE_RE = re.compile(r"^(?:\w{3},\s+)?(\d{2}/\d{2}/\d{4}|\d{4}/\d{2}/\d{2})")
    _MSG_RE = re.compile(r"^(\d{1,2}:\d{2})\t([^\t]+)\t(.+)$")

    def can_parse(self, filename: str, raw_bytes: bytes) -> bool:
        if Path(filename).suffix.lower() != ".txt":
            return False
        text = _decode_text(raw_bytes[:2048])
        return "[LINE]" in text or bool(self._MSG_RE.search(text))

    def parse(self, raw_bytes: bytes, filename: str) -> List[ParsedMessage]:
        text = _decode_text(raw_bytes)
        conv_key = Path(filename).stem
        current_date = ""
        results: List[ParsedMessage] = []

        for line in text.splitlines():
            line = line.rstrip("\r\n")
            if not line:
                continue
            date_match = self._DATE_RE.match(line)
            if date_match and "\t" not in line:
                current_date = date_match.group(1)
                continue
            msg_match = self._MSG_RE.match(line)
            if msg_match:
                time_str, sender, content = msg_match.groups()
                ts = _parse_timestamp(f"{current_date} {time_str}".strip()) if current_date else None
                results.append(
                    ParsedMessage(
                        sender_name=sender.strip(),
                        content=content.strip(),
                        timestamp=ts,
                        conversation_key=conv_key,
                    )
                )
        return results


class WhatsAppParser(BaseParser):
    """Parser for WhatsApp TXT chat exports."""

    platform_name = "whatsapp"
    _WA_RE = re.compile(
        r"^\[?(\d{1,2}/\d{1,2}/\d{2,4},?\s+\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap][Mm])?)\]?\s*[-–]?\s*([^:]+):\s*(.+)$"
    )

    def can_parse(self, filename: str, raw_bytes: bytes) -> bool:
        if Path(filename).suffix.lower() != ".txt":
            return False
        text = _decode_text(raw_bytes[:2048])
        return any(self._WA_RE.match(line.strip()) for line in text.splitlines()[:15] if line.strip())

    def parse(self, raw_bytes: bytes, filename: str) -> List[ParsedMessage]:
        text = _decode_text(raw_bytes)
        conv_key = Path(filename).stem
        results: List[ParsedMessage] = []
        for line in text.splitlines():
            m = self._WA_RE.match(line.strip())
            if m:
                dt_str, sender, content = m.groups()
                results.append(
                    ParsedMessage(
                        sender_name=sender.strip(),
                        content=content.strip(),
                        timestamp=_parse_timestamp(dt_str),
                        conversation_key=conv_key,
                    )
                )
        return results


class GenericParser(BaseParser):
    """Fallback parser for JSON, JSONL, CSV, TXT, and HTML chat files."""

    platform_name = "generic"

    def can_parse(self, filename: str, raw_bytes: bytes) -> bool:
        return Path(filename).suffix.lower() in {".json", ".jsonl", ".csv", ".txt", ".html", ".htm"}

    def parse(self, raw_bytes: bytes, filename: str) -> List[ParsedMessage]:
        ext = Path(filename).suffix.lower()
        text = _decode_text(raw_bytes)
        conv_key = Path(filename).stem

        if ext == ".jsonl":
            return self._parse_jsonl(text, conv_key)
        if ext == ".json":
            return self._parse_json(text, conv_key)
        if ext == ".csv":
            return self._parse_csv(text, conv_key)
        if ext in {".html", ".htm"}:
            return self._parse_html(text, conv_key)
        return self._parse_txt(text, conv_key)

    def _row_to_msg(self, row: dict, conv_key: str) -> Optional[ParsedMessage]:
        sender = row.get("sender") or row.get("sender_name") or row.get("author") or row.get("role") or row.get("name")
        content = row.get("content") or row.get("message") or row.get("text") or row.get("body")
        if not sender or not content:
            return None
        ts = _parse_timestamp(row.get("timestamp") or row.get("created_at") or row.get("date") or row.get("time"))
        return ParsedMessage(
            sender_name=str(sender).strip(),
            content=str(content).strip(),
            timestamp=ts,
            conversation_key=str(row.get("conversation_id") or conv_key),
        )

    def _parse_jsonl(self, text: str, conv_key: str) -> List[ParsedMessage]:
        results: List[ParsedMessage] = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if isinstance(obj, dict):
                msg = self._row_to_msg(obj, conv_key)
                if msg:
                    results.append(msg)
        return results

    def _parse_json(self, text: str, conv_key: str) -> List[ParsedMessage]:
        data = json.loads(text)
        items = data if isinstance(data, list) else data.get("messages", [])
        results: List[ParsedMessage] = []
        for item in items:
            if isinstance(item, dict):
                msg = self._row_to_msg(item, conv_key)
                if msg:
                    results.append(msg)
        return results

    def _parse_csv(self, text: str, conv_key: str) -> List[ParsedMessage]:
        reader = csv.DictReader(StringIO(text))
        results: List[ParsedMessage] = []
        for row in reader:
            normalized = {k.strip().lower(): v for k, v in row.items() if k}
            msg = self._row_to_msg(normalized, conv_key)
            if msg:
                results.append(msg)
        return results

    def _parse_html(self, text: str, conv_key: str) -> List[ParsedMessage]:
        soup = BeautifulSoup(text, "lxml")
        results: List[ParsedMessage] = []
        for line in soup.get_text("\n").splitlines():
            line = line.strip()
            if ":" in line:
                sender, content = line.split(":", 1)
                if sender.strip() and content.strip():
                    results.append(
                        ParsedMessage(sender_name=sender.strip(), content=content.strip(), conversation_key=conv_key)
                    )
        return results

    def _parse_txt(self, text: str, conv_key: str) -> List[ParsedMessage]:
        results: List[ParsedMessage] = []
        for line in text.splitlines():
            line = line.strip()
            if not line or ":" not in line:
                continue
            sender, content = line.split(":", 1)
            if sender.strip() and content.strip():
                results.append(
                    ParsedMessage(sender_name=sender.strip(), content=content.strip(), conversation_key=conv_key)
                )
        return results
