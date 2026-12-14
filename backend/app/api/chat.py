"""Chat Session & AI Simulation API endpoints (streaming + non-streaming)."""

import json
from typing import Dict, List
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.settings import get_runtime_ai_config
from app.core.database import get_db
from app.models.entities import ChatMessage, ChatSession, Persona, PersonalityProfile, SessionMessage
from app.schemas.chat import (
    ChatSessionCreate,
    ChatSessionOut,
    EditMessageRequest,
    SendMessageRequest,
    SessionMessageOut,
)
from app.services.ai.base import AIProviderError
from app.services.ai.kobai_provider import kobai_provider
from app.services.memory.manager import get_short_term_context, retrieve_relevant_memories
from app.services.personality.analyzer import build_personality_prompt

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _build_llm_messages(
    db: Session, persona: Persona, session_id: int, user_query: str
) -> tuple[List[Dict[str, str]], List[int]]:
    """Assemble System Prompt (Personality + Grounded Memories) + Short-term History."""
    profile_rec = (
        db.query(PersonalityProfile)
        .filter(PersonalityProfile.persona_id == persona.id)
        .first()
    )
    if profile_rec:
        profile_dict = json.loads(profile_rec.profile_json)
        evidence_dict = json.loads(profile_rec.evidence_json) if profile_rec.evidence_json else None
        sys_prompt = build_personality_prompt(
            persona.name, profile_dict, profile_rec.custom_instructions or "", evidence_dict
        )
    else:
        sys_prompt = (
            f"You ARE {persona.name}, a real human texting in chat. Never sound like an AI assistant. "
            "If you do not have enough information or memories to answer a personal question, say so naturally."
        )

    # Add real dialogue pairs (Other -> Target Persona) so the LLM mimics exact reaction & tone
    recent_msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.persona_id == persona.id)
        .order_by(ChatMessage.id.asc())
        .limit(80)
        .all()
    )
    pairs: List[str] = []
    for i in range(1, len(recent_msgs)):
        prev_m, curr_m = recent_msgs[i - 1], recent_msgs[i]
        if not prev_m.is_target_persona and curr_m.is_target_persona:
            p_txt = prev_m.content.strip().replace("\n", " ")[:120]
            c_txt = curr_m.content.strip().replace("\n", " ")[:120]
            if p_txt and c_txt:
                pairs.append(f'  Friend: "{p_txt}"\n  {persona.name}: "{c_txt}"')
            if len(pairs) >= 6:
                break
    if pairs:
        sys_prompt += "\n\nReal conversation examples (match this exact tone, length, and slang):\n" + "\n---\n".join(pairs)

    memories = retrieve_relevant_memories(db, persona.id, user_query, top_k=5)
    memory_ids = [m["id"] for m in memories]
    if memories:
        mem_lines = "\n".join(f"- [{m['memory_type']}] {m['content']}" for m in memories)
        sys_prompt += f"\n\nRelevant Memories (use only if applicable):\n{mem_lines}"
    else:
        sys_prompt += "\n\nRelevant Memories: None found. Do not fabricate past events."

    history = get_short_term_context(db, session_id, limit=12)
    messages = [{"role": "system", "content": sys_prompt}, *history]
    return messages, memory_ids


@router.get("/sessions", response_model=List[ChatSessionOut])
def list_sessions(persona_id: int, db: Session = Depends(get_db)) -> List[ChatSession]:
    """List chat sessions for a Persona."""
    return (
        db.query(ChatSession)
        .filter(ChatSession.persona_id == persona_id)
        .order_by(ChatSession.updated_at.desc())
        .all()
    )


@router.post("/sessions", response_model=ChatSessionOut, status_code=status.HTTP_201_CREATED)
def create_session(payload: ChatSessionCreate, db: Session = Depends(get_db)) -> ChatSession:
    """Create a new chat session."""
    if not db.query(Persona).filter(Persona.id == payload.persona_id).first():
        raise HTTPException(status_code=404, detail="Persona not found")
    session = ChatSession(persona_id=payload.persona_id, title=payload.title.strip())
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: int, db: Session = Depends(get_db)) -> None:
    """Delete a chat session."""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    db.delete(session)
    db.commit()


@router.get("/sessions/{session_id}/messages", response_model=List[SessionMessageOut])
def list_session_messages(session_id: int, db: Session = Depends(get_db)) -> List[SessionMessage]:
    """List all messages in a chat session."""
    return (
        db.query(SessionMessage)
        .filter(SessionMessage.session_id == session_id)
        .order_by(SessionMessage.created_at.asc(), SessionMessage.id.asc())
        .all()
    )


@router.post("/sessions/{session_id}/send")
async def send_message(
    session_id: int, payload: SendMessageRequest, db: Session = Depends(get_db)
):
    """Send a user message and get the Persona's response (streaming SSE or JSON)."""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    persona = db.query(Persona).filter(Persona.id == session.persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")

    user_msg = SessionMessage(
        session_id=session_id, role="user", content=payload.content.strip()
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    llm_messages, memory_ids = _build_llm_messages(db, persona, session_id, payload.content)
    cfg = get_runtime_ai_config(db)

    if not payload.stream:
        try:
            reply = await kobai_provider.chat_completion(cfg, llm_messages)
        except AIProviderError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        assistant_msg = SessionMessage(
            session_id=session_id,
            role="assistant",
            content=reply,
            memory_ids_json=json.dumps(memory_ids),
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)
        return SessionMessageOut.model_validate(assistant_msg)

    async def event_stream():
        full_reply: List[str] = []
        try:
            async for token in kobai_provider.stream_chat_completion(cfg, llm_messages):
                full_reply.append(token)
                yield f"data: {json.dumps({'token': token}, ensure_ascii=False)}\n\n"
            assistant_msg = SessionMessage(
                session_id=session_id,
                role="assistant",
                content="".join(full_reply),
                memory_ids_json=json.dumps(memory_ids),
            )
            db.add(assistant_msg)
            db.commit()
            db.refresh(assistant_msg)
            yield f"data: {json.dumps({'done': True, 'message_id': assistant_msg.id, 'memory_ids': memory_ids})}\n\n"
        except AIProviderError as exc:
            yield f"data: {json.dumps({'error': str(exc)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.patch("/messages/{message_id}", response_model=SessionMessageOut)
def edit_message(
    message_id: int, payload: EditMessageRequest, db: Session = Depends(get_db)
) -> SessionMessage:
    """Edit a message in a chat session."""
    msg = db.query(SessionMessage).filter(SessionMessage.id == message_id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    msg.content = payload.content.strip()
    db.commit()
    db.refresh(msg)
    return msg
