"""Pydantic schemas for Personality Profile endpoints."""

from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel


class PersonalityProfileOut(BaseModel):
    id: int
    persona_id: int
    profile: Dict[str, Any]
    evidence: Dict[str, Any]
    custom_instructions: Optional[str] = None
    system_prompt_preview: str
    updated_at: datetime


class PersonalityProfileUpdate(BaseModel):
    profile: Optional[Dict[str, Any]] = None
    custom_instructions: Optional[str] = None
