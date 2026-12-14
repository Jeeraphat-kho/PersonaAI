"""Pydantic schemas for Persona CRUD."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class PersonaCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = None
    avatar_color: str = "#6366f1"


class PersonaUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=120)
    description: Optional[str] = None
    avatar_color: Optional[str] = None


class PersonaOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    avatar_color: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
