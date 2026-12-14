"""Memory System API endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import MemoryItem, Persona
from app.schemas.memory import (
    MemoryCreate,
    MemoryExtractResponse,
    MemoryOut,
    MemoryUpdate,
)
from app.services.memory.manager import (
    create_memory,
    extract_memories_from_dataset,
    retrieve_relevant_memories,
)
from app.services.memory.vector_store import vector_store

router = APIRouter(prefix="/api/memories", tags=["memories"])


@router.get("/{persona_id}", response_model=List[MemoryOut])
def list_memories(
    persona_id: int,
    memory_type: Optional[str] = None,
    q: Optional[str] = None,
    db: Session = Depends(get_db),
) -> List[MemoryItem]:
    """List or search memories for a Persona."""
    if q and q.strip():
        ranked = retrieve_relevant_memories(db, persona_id, q.strip(), top_k=20)
        ids = [r["id"] for r in ranked]
        if not ids:
            return []
        items = db.query(MemoryItem).filter(MemoryItem.id.in_(ids)).all()
        item_map = {i.id: i for i in items}
        ordered = [item_map[i] for i in ids if i in item_map]
        if memory_type:
            ordered = [i for i in ordered if i.memory_type == memory_type]
        return ordered

    query = db.query(MemoryItem).filter(MemoryItem.persona_id == persona_id)
    if memory_type:
        query = query.filter(MemoryItem.memory_type == memory_type)
    return query.order_by(MemoryItem.created_at.desc()).limit(100).all()


@router.post("/{persona_id}", response_model=MemoryOut, status_code=status.HTTP_201_CREATED)
def add_memory(
    persona_id: int, payload: MemoryCreate, db: Session = Depends(get_db)
) -> MemoryItem:
    """Manually add a memory item for a Persona."""
    if not db.query(Persona).filter(Persona.id == persona_id).first():
        raise HTTPException(status_code=404, detail="Persona not found")
    return create_memory(
        db=db,
        persona_id=persona_id,
        memory_type=payload.memory_type,
        content=payload.content,
        confidence=payload.confidence,
    )


@router.post("/{persona_id}/extract", response_model=MemoryExtractResponse)
def extract_memories(persona_id: int, db: Session = Depends(get_db)) -> MemoryExtractResponse:
    """Extract episodic and long-term memories from imported datasets."""
    if not db.query(Persona).filter(Persona.id == persona_id).first():
        raise HTTPException(status_code=404, detail="Persona not found")
    count = extract_memories_from_dataset(db, persona_id)
    return MemoryExtractResponse(extracted_count=count)


@router.patch("/item/{memory_id}", response_model=MemoryOut)
def update_memory(
    memory_id: int, payload: MemoryUpdate, db: Session = Depends(get_db)
) -> MemoryItem:
    """Update a memory item and re-index it in ChromaDB."""
    item = db.query(MemoryItem).filter(MemoryItem.id == memory_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Memory not found")
    if payload.content is not None:
        item.content = payload.content.strip()
    if payload.memory_type is not None:
        item.memory_type = payload.memory_type
    if payload.confidence is not None:
        item.confidence = payload.confidence
    db.commit()
    db.refresh(item)
    vector_store.upsert_memory(item.persona_id, item.id, item.content, item.memory_type)
    return item


@router.delete("/item/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(memory_id: int, db: Session = Depends(get_db)) -> None:
    """Delete a memory item from SQLite and ChromaDB."""
    item = db.query(MemoryItem).filter(MemoryItem.id == memory_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Memory not found")
    pid = item.persona_id
    mid = item.id
    db.delete(item)
    db.commit()
    vector_store.delete_memory(pid, mid)
