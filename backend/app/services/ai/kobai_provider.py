"""OpenAI-compatible AI Provider (KobAI / KoboldAI primary backend)."""

import json
from typing import AsyncIterator, Dict, List
import httpx

from app.core.logging import logger
from app.services.ai.base import AIProviderConfig, AIProviderError, BaseAIProvider


class OpenAICompatibleProvider(BaseAIProvider):
    """Client for KobAI and other OpenAI-compatible /v1 endpoints."""

    def _headers(self, api_key: str) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    async def check_connection(self, config: AIProviderConfig) -> Dict[str, object]:
        url = f"{config.base_url.rstrip('/')}/models"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(url, headers=self._headers(config.api_key))
                if resp.status_code == 200:
                    data = resp.json()
                    models = [m.get("id") for m in data.get("data", []) if isinstance(m, dict) and m.get("id")]
                    return {"connected": True, "models": models, "error": None}
                return {
                    "connected": False,
                    "models": [],
                    "error": f"HTTP {resp.status_code}: {resp.text[:200]}",
                }
        except Exception as exc:
            logger.warning("AI connection check failed: %s", str(exc))
            return {"connected": False, "models": [], "error": str(exc)}

    async def chat_completion(
        self, config: AIProviderConfig, messages: List[Dict[str, str]]
    ) -> str:
        url = f"{config.base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": config.model,
            "messages": messages,
            "temperature": config.temperature,
            "top_p": config.top_p,
            "max_tokens": config.max_tokens,
            "stream": False,
        }
        try:
            async with httpx.AsyncClient(timeout=config.timeout_seconds) as client:
                resp = await client.post(url, headers=self._headers(config.api_key), json=payload)
                if resp.status_code != 200:
                    raise AIProviderError(f"AI API error ({resp.status_code}): {resp.text[:300]}")
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException as exc:
            raise AIProviderError("AI API request timed out") from exc
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(f"AI API request failed: {exc}") from exc

    async def stream_chat_completion(
        self, config: AIProviderConfig, messages: List[Dict[str, str]]
    ) -> AsyncIterator[str]:
        url = f"{config.base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": config.model,
            "messages": messages,
            "temperature": config.temperature,
            "top_p": config.top_p,
            "max_tokens": config.max_tokens,
            "stream": True,
        }
        try:
            async with httpx.AsyncClient(timeout=config.timeout_seconds) as client:
                async with client.stream(
                    "POST", url, headers=self._headers(config.api_key), json=payload
                ) as resp:
                    if resp.status_code != 200:
                        body = await resp.aread()
                        raise AIProviderError(
                            f"AI API stream error ({resp.status_code}): {body.decode('utf-8', errors='replace')[:300]}"
                        )
                    async for line in resp.aiter_lines():
                        if not line or not line.startswith("data: "):
                            continue
                        data_str = line[6:].strip()
                        if data_str == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                            delta = chunk["choices"][0].get("delta", {})
                            token = delta.get("content")
                            if token:
                                yield token
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue
        except httpx.TimeoutException as exc:
            raise AIProviderError("AI API stream timed out") from exc
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(f"AI API stream failed: {exc}") from exc


kobai_provider = OpenAICompatibleProvider()
