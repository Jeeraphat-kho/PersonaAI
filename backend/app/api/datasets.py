"""Dataset management and multi-format chat import API endpoints."""

import json
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import ChatMessage, Dataset, Persona
from app.schemas.dataset import (
    DatasetMergeRequest,
    DatasetOut,
    ImportConfirmResponse,
    ImportPreviewResponse,
    PreviewMessageOut,
)
from app.services.importers.base import compute_content_hash
from app.services.importers.registry import ParseError, parser_registry
from app.services.importers.security import UploadSecurityError, save_raw_upload

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


@router.get("", response_model=List[DatasetOut])
def list_datasets(
    persona_id: Optional[int] = None, db: Session = Depends(get_db)
) -> List[Dataset]:
    """List datasets, optionally filtered by persona_id."""
    query = db.query(Dataset)
    if persona_id is not None:
        query = query.filter(Dataset.persona_id == persona_id)
    return query.order_by(Dataset.created_at.desc()).all()


@router.post("/preview", response_model=ImportPreviewResponse)
async def preview_import(
    file: UploadFile = File(...),
    preferred_platform: str = Form("auto"),
) -> ImportPreviewResponse:
    """Validate and preview an uploaded chat file or ZIP before importing."""
    raw_bytes = await file.read()
    filename = file.filename or "upload.txt"
    try:
        platform, file_format, messages = parser_registry.parse_upload(
            filename, raw_bytes, preferred_platform=preferred_platform
        )
    except (UploadSecurityError, ParseError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    participants = sorted({m.sender_name for m in messages})
    conversations = {m.conversation_key for m in messages}
    sample = [
        PreviewMessageOut(
            sender_name=m.sender_name,
            content=m.content,
            timestamp=m.timestamp,
            conversation_key=m.conversation_key,
        )
        for m in messages[:20]
    ]
    return ImportPreviewResponse(
        filename=filename,
        detected_platform=platform,
        file_format=file_format,
        total_messages=len(messages),
        total_conversations=len(conversations),
        participants=participants,
        sample_messages=sample,
    )


@router.post("/import", response_model=ImportConfirmResponse, status_code=status.HTTP_201_CREATED)
async def confirm_import(
    persona_id: int = Form(...),
    dataset_name: str = Form(...),
    target_senders_json: str = Form("[]"),
    sender_mapping_json: str = Form("{}"),
    preferred_platform: str = Form("auto"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ImportConfirmResponse:
    """Import a validated chat file into a Persona's isolated dataset."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")

    raw_bytes = await file.read()
    filename = file.filename or "upload.txt"

    try:
        target_senders = set(json.loads(target_senders_json))
        sender_mapping = json.loads(sender_mapping_json)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON in mapping fields") from exc

    try:
        platform, file_format, messages = parser_registry.parse_upload(
            filename, raw_bytes, preferred_platform=preferred_platform
        )
    except (UploadSecurityError, ParseError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    raw_path = save_raw_upload(persona_id, filename, raw_bytes)

    existing_hashes = {
        row[0]
        for row in db.query(ChatMessage.content_hash)
        .filter(ChatMessage.persona_id == persona_id)
        .all()
    }

    dataset = Dataset(
        persona_id=persona_id,
        name=dataset_name.strip() or filename,
        source_platform=platform,
        file_format=file_format,
        raw_file_path=raw_path,
        status="processing",
    )
    db.add(dataset)
    db.flush()

    imported_count = 0
    duplicate_count = 0
    skipped_count = 0
    conversations = set()
    to_insert: List[ChatMessage] = []

    for msg in messages:
        if not msg.content.strip():
            skipped_count += 1
            continue
        mapped_sender = sender_mapping.get(msg.sender_name, msg.sender_name)
        is_target = (msg.sender_name in target_senders) or (mapped_sender in target_senders)
        c_hash = compute_content_hash(mapped_sender, msg.content, msg.timestamp)
        if c_hash in existing_hashes:
            duplicate_count += 1
            continue
        existing_hashes.add(c_hash)
        conversations.add(msg.conversation_key)
        to_insert.append(
            ChatMessage(
                dataset_id=dataset.id,
                persona_id=persona_id,
                conversation_key=msg.conversation_key,
                sender_name=mapped_sender,
                is_target_persona=is_target,
                content=msg.content,
                timestamp=msg.timestamp,
                content_hash=c_hash,
            )
        )
        imported_count += 1

    db.bulk_save_objects(to_insert)
    dataset.message_count = imported_count
    dataset.conversation_count = len(conversations)
    dataset.status = "completed"
    db.commit()
    db.refresh(dataset)

    return ImportConfirmResponse(
        dataset=DatasetOut.model_validate(dataset),
        imported_count=imported_count,
        duplicate_count=duplicate_count,
        skipped_count=skipped_count,
    )


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(dataset_id: int, db: Session = Depends(get_db)) -> None:
    """Delete a dataset and its messages without affecting other datasets."""
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    db.delete(dataset)
    db.commit()


@router.post("/merge", response_model=DatasetOut)
def merge_datasets(payload: DatasetMergeRequest, db: Session = Depends(get_db)) -> Dataset:
    """Merge multiple datasets belonging to the same Persona into a new dataset."""
    datasets = (
        db.query(Dataset)
        .filter(
            Dataset.id.in_(payload.source_dataset_ids),
            Dataset.persona_id == payload.persona_id,
        )
        .all()
    )
    if len(datasets) < 2:
        raise HTTPException(status_code=400, detail="At least 2 valid datasets are required to merge")

    merged = Dataset(
        persona_id=payload.persona_id,
        name=payload.new_name.strip(),
        source_platform="merged",
        file_format="merged",
        raw_file_path=datasets[0].raw_file_path,
        status="completed",
    )
    db.add(merged)
    db.flush()

    total_msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.dataset_id.in_([d.id for d in datasets]))
        .update({ChatMessage.dataset_id: merged.id}, synchronize_session=False)
    )
    merged.message_count = total_msgs
    merged.conversation_count = sum(d.conversation_count for d in datasets)
    for d in datasets:
        db.delete(d)
    db.commit()
    db.refresh(merged)
    return merged
