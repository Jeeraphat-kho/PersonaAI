"""Pydantic schemas for Settings & Dashboard endpoints."""

from typing import List, Optional
from pydantic import BaseModel, Field


class AISettingsOut(BaseModel):
    base_url: str
    model: str
    has_api_key: bool
    api_key_masked: str
    temperature: float
    top_p: float
    max_tokens: int
    context_length: int


class AISettingsUpdate(BaseModel):
    base_url: Optional[str] = None
    model: Optional[str] = None
    api_key: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    top_p: Optional[float] = Field(None, ge=0.0, le=1.0)
    max_tokens: Optional[int] = Field(None, ge=64, le=32768)
    context_length: Optional[int] = Field(None, ge=512, le=131072)


class AITestResponse(BaseModel):
    connected: bool
    models: List[str] = []
    error: Optional[str] = None


class DashboardStatsOut(BaseModel):
    persona_count: int
    dataset_count: int
    message_count: int
    memory_count: int
    database_status: str
    ai_configured: bool
