"""Pydantic schemas for Chat Session & Streaming endpoints."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ChatSessionCreate(BaseModel):
    persona_id: int
    title: str = Field("New Conversation", max_length=200)


class ChatSessionOut(BaseModel):
    id: int
    persona_id: int
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SessionMessageOut(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    memory_ids_json: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SendMessageRequest(BaseModel):
    content: str = Field(..., min_length=1)
    stream: bool = True


class EditMessageRequest(BaseModel):
    content: str = Field(..., min_length=1)
