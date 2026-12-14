"""3-Tier Memory System manager with source tracking, deduplication, and grounding."""

import json
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.models.entities import ChatMessage, MemoryItem, SessionMessage
from app.services.memory.vector_store import vector_store


def create_memory(
    db: Session,
    persona_id: int,
    memory_type: str,
    content: str,
    source_message_id: Optional[int] = None,
    source_excerpt: Optional[str] = None,
    confidence: float = 1.0,
    metadata: Optional[Dict[str, Any]] = None,
) -> MemoryItem:
    """Create a memory item with deduplication and ChromaDB indexing."""
    cleaned = content.strip()
    existing = (
        db.query(MemoryItem)
        .filter(
            MemoryItem.persona_id == persona_id,
            MemoryItem.memory_type == memory_type,
            MemoryItem.content == cleaned,
        )
        .first()
    )
    if existing:
        return existing

    item = MemoryItem(
        persona_id=persona_id,
        memory_type=memory_type,
        content=cleaned,
        source_message_id=source_message_id,
        source_excerpt=source_excerpt or cleaned[:200],
        confidence=confidence,
        metadata_json=json.dumps(metadata or {}, ensure_ascii=False),
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    vector_store.upsert_memory(persona_id, item.id, item.content, item.memory_type)
    return item


def extract_memories_from_dataset(
    db: Session, persona_id: int, limit: int = 200
) -> int:
    """Extract episodic and long-term memories from imported ChatMessages."""
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.persona_id == persona_id)
        .order_by(ChatMessage.timestamp.asc())
        .limit(limit)
        .all()
    )
    created_count = 0
    for msg in messages:
        text = msg.content.strip()
        if len(text) < 15:
            continue
        mem_type = "episodic" if msg.timestamp is not None else "long_term"
        ts_label = msg.timestamp.strftime("%Y-%m-%d") if msg.timestamp else "undated"
        formatted = f"[{ts_label}] {msg.sender_name}: {text}"
        before = (
            db.query(MemoryItem)
            .filter(
                MemoryItem.persona_id == persona_id,
                MemoryItem.memory_type == mem_type,
                MemoryItem.content == formatted,
            )
            .first()
        )
        if not before:
            create_memory(
                db=db,
                persona_id=persona_id,
                memory_type=mem_type,
                content=formatted,
                source_message_id=msg.id,
                source_excerpt=text[:200],
                confidence=0.9,
                metadata={"conversation_key": msg.conversation_key},
            )
            created_count += 1
    return created_count


def retrieve_relevant_memories(
    db: Session,
    persona_id: int,
    query_text: str,
    top_k: int = 5,
    min_similarity: float = 0.15,
) -> List[Dict[str, Any]]:
    """Retrieve and rank grounded memories for a query. Returns empty if none match."""
    matches = vector_store.query_memories(persona_id, query_text, n_results=top_k)
    if not matches:
        return []

    filtered = [m for m in matches if m["similarity"] >= min_similarity]
    if not filtered:
        return []

    ids = [m["memory_id"] for m in filtered]
    sim_map = {m["memory_id"]: m["similarity"] for m in filtered}
    items = db.query(MemoryItem).filter(MemoryItem.id.in_(ids)).all()

    results = []
    for item in items:
        sim = sim_map.get(item.id, 0.0)
        score = round(sim * 0.7 + item.confidence * 0.3, 4)
        results.append(
            {
                "id": item.id,
                "memory_type": item.memory_type,
                "content": item.content,
                "source_message_id": item.source_message_id,
                "source_excerpt": item.source_excerpt,
                "confidence": item.confidence,
                "similarity": sim,
                "rank_score": score,
            }
        )
    results.sort(key=lambda x: x["rank_score"], reverse=True)
    return results


def get_short_term_context(
    db: Session, session_id: int, limit: int = 12
) -> List[Dict[str, str]]:
    """Fetch recent messages from a ChatSession for short-term memory."""
    msgs = (
        db.query(SessionMessage)
        .filter(SessionMessage.session_id == session_id)
        .order_by(SessionMessage.created_at.desc())
        .limit(limit)
        .all()
    )
    msgs.reverse()
    return [{"role": m.role, "content": m.content} for m in msgs]
