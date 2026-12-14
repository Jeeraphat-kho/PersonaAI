"""Privacy-preserving logging configuration."""

import logging
import re


class SecretMaskingFilter(logging.Filter):
    """Mask API keys and bearer tokens from log records."""

    _KEY_PATTERN = re.compile(r"(kob_[A-Za-z0-9\-_]+|sk-[A-Za-z0-9\-_]+|Bearer\s+[A-Za-z0-9\-_.]+)")

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self._KEY_PATTERN.sub("[REDACTED_KEY]", record.msg)
        if record.args:
            record.args = tuple(
                self._KEY_PATTERN.sub("[REDACTED_KEY]", arg) if isinstance(arg, str) else arg
                for arg in record.args
            )
        return True


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure application logger with secret masking."""
    logger = logging.getLogger("personal_replica")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        handler.addFilter(SecretMaskingFilter())
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger


logger = setup_logging()
