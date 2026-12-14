"""Modular AI Provider interface for Personal Replica."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator, Dict, List


@dataclass
class AIProviderConfig:
    """Runtime configuration for an AI provider."""

    api_key: str
    base_url: str
    model: str
    temperature: float = 0.7
    top_p: float = 0.9
    max_tokens: int = 1024
    context_length: int = 8192
    timeout_seconds: float = 60.0


class AIProviderError(RuntimeError):
    """Raised when an AI provider request fails."""


class BaseAIProvider(ABC):
    """Abstract base class so AI providers can be swapped without touching core logic."""

    @abstractmethod
    async def check_connection(self, config: AIProviderConfig) -> Dict[str, object]:
        """Verify connectivity and return status + available models if supported."""

    @abstractmethod
    async def chat_completion(
        self, config: AIProviderConfig, messages: List[Dict[str, str]]
    ) -> str:
        """Generate a non-streaming chat completion."""

    @abstractmethod
    async def stream_chat_completion(
        self, config: AIProviderConfig, messages: List[Dict[str, str]]
    ) -> AsyncIterator[str]:
        """Stream chat completion tokens."""
