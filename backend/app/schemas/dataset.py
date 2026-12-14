"""Pydantic schemas for Dataset & Chat Import endpoints."""

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class PreviewMessageOut(BaseModel):
    sender_name: str
    content: str
    timestamp: Optional[datetime] = None
    conversation_key: str = "default"


class ImportPreviewResponse(BaseModel):
    filename: str
    detected_platform: str
    file_format: str
    total_messages: int
    total_conversations: int
    participants: List[str]
    sample_messages: List[PreviewMessageOut]


class DatasetOut(BaseModel):
    id: int
    persona_id: int
    name: str
    source_platform: str
    file_format: str
    message_count: int
    conversation_count: int
    status: str
    error_summary: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ImportConfirmResponse(BaseModel):
    dataset: DatasetOut
    imported_count: int
    duplicate_count: int
    skipped_count: int


class DatasetMergeRequest(BaseModel):
    persona_id: int
    source_dataset_ids: List[int] = Field(..., min_length=2)
    new_name: str = Field(..., min_length=1, max_length=200)
