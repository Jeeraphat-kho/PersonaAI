"""Persona management API endpoints."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import Persona
from app.schemas.persona import PersonaCreate, PersonaOut, PersonaUpdate

router = APIRouter(prefix="/api/personas", tags=["personas"])


@router.get("", response_model=List[PersonaOut])
def list_personas(db: Session = Depends(get_db)) -> List[Persona]:
    """List all personas ordered by creation date."""
    return db.query(Persona).order_by(Persona.created_at.desc()).all()


@router.post("", response_model=PersonaOut, status_code=status.HTTP_201_CREATED)
def create_persona(payload: PersonaCreate, db: Session = Depends(get_db)) -> Persona:
    """Create a new Persona."""
    persona = Persona(
        name=payload.name.strip(),
        description=payload.description,
        avatar_color=payload.avatar_color,
    )
    db.add(persona)
    db.commit()
    db.refresh(persona)
    return persona


@router.get("/{persona_id}", response_model=PersonaOut)
def get_persona(persona_id: int, db: Session = Depends(get_db)) -> Persona:
    """Get a single Persona by ID."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    return persona


@router.patch("/{persona_id}", response_model=PersonaOut)
def update_persona(persona_id: int, payload: PersonaUpdate, db: Session = Depends(get_db)) -> Persona:
    """Update a Persona's metadata."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    if payload.name is not None:
        persona.name = payload.name.strip()
    if payload.description is not None:
        persona.description = payload.description
    if payload.avatar_color is not None:
        persona.avatar_color = payload.avatar_color
    db.commit()
    db.refresh(persona)
    return persona


@router.delete("/{persona_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_persona(persona_id: int, db: Session = Depends(get_db)) -> None:
    """Delete a Persona and all isolated datasets, profiles, memories, and sessions."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    db.delete(persona)
    db.commit()
