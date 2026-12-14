"""Pydantic schemas for Memory System endpoints."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class MemoryCreate(BaseModel):
    memory_type: str = Field(..., pattern="^(short_term|long_term|episodic)$")
    content: str = Field(..., min_length=1)
    confidence: float = Field(1.0, ge=0.0, le=1.0)


class MemoryUpdate(BaseModel):
    content: Optional[str] = Field(None, min_length=1)
    memory_type: Optional[str] = Field(None, pattern="^(short_term|long_term|episodic)$")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)


class MemoryOut(BaseModel):
    id: int
    persona_id: int
    memory_type: str
    content: str
    source_message_id: Optional[int] = None
    source_excerpt: Optional[str] = None
    confidence: float
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MemoryExtractResponse(BaseModel):
    extracted_count: int
