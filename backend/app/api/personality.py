"""Personality Profile API endpoints."""

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import Persona, PersonalityProfile
from app.schemas.personality import PersonalityProfileOut, PersonalityProfileUpdate
from app.services.personality.analyzer import (
    InsufficientDataError,
    build_or_update_profile,
    build_personality_prompt,
)

router = APIRouter(prefix="/api/personality", tags=["personality"])


def _to_out(persona: Persona, record: PersonalityProfile) -> PersonalityProfileOut:
    profile = json.loads(record.profile_json)
    evidence = json.loads(record.evidence_json)
    prompt = build_personality_prompt(
        persona.name, profile, record.custom_instructions or "", evidence
    )
    return PersonalityProfileOut(
        id=record.id,
        persona_id=record.persona_id,
        profile=profile,
        evidence=evidence,
        custom_instructions=record.custom_instructions,
        system_prompt_preview=prompt,
        updated_at=record.updated_at,
    )


@router.get("/{persona_id}", response_model=PersonalityProfileOut)
def get_personality(persona_id: int, db: Session = Depends(get_db)) -> PersonalityProfileOut:
    """Get a Persona's Personality Profile."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    record = db.query(PersonalityProfile).filter(PersonalityProfile.persona_id == persona_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Personality profile not built yet")
    return _to_out(persona, record)


@router.post("/{persona_id}/build", response_model=PersonalityProfileOut)
def build_personality(persona_id: int, db: Session = Depends(get_db)) -> PersonalityProfileOut:
    """Build or rebuild Personality Profile from the Persona's imported datasets."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    try:
        record = build_or_update_profile(db, persona_id)
    except InsufficientDataError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _to_out(persona, record)


@router.patch("/{persona_id}", response_model=PersonalityProfileOut)
def update_personality(
    persona_id: int, payload: PersonalityProfileUpdate, db: Session = Depends(get_db)
) -> PersonalityProfileOut:
    """Update a Persona's Personality Profile or custom instructions."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    record = db.query(PersonalityProfile).filter(PersonalityProfile.persona_id == persona_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Personality profile not built yet")
    if payload.profile is not None:
        record.profile_json = json.dumps(payload.profile, ensure_ascii=False)
    if payload.custom_instructions is not None:
        record.custom_instructions = payload.custom_instructions
    db.commit()
    db.refresh(record)
    return _to_out(persona, record)
