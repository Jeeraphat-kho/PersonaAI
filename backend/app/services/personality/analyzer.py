"""Personality Replication Engine: evidence-backed linguistic & style analysis."""

from collections import Counter
import json
import re
from typing import Any, Dict, List, Tuple

from sqlalchemy.orm import Session

from app.models.entities import ChatMessage, PersonalityProfile


class InsufficientDataError(ValueError):
    """Raised when a Persona has no target messages to analyze."""


_THAI_PARTICLES = [
    "ค่ะ", "ครับ", "จ้า", "นะ", "นะคะ", "นะครับ", "อ่ะ", "อ้ะ",
    "เลย", "สิ", "เนอะ", "เนาะ", "งับ", "ฮะ", "จ้ะ", "ว่ะ", "เว้ย",
]
_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001F9FF\U00002700-\U000027BF\U0001FA00-\U0001FAFF]+"
)
_ELONGATED_RE = re.compile(r"([^\s])\1{2,}")
_LAUGH_RE = re.compile(r"(5{2,}|ฮ่า+|haha+|lol+|lmao+)", re.IGNORECASE)


def analyze_persona_messages(db: Session, persona_id: int) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Analyze real target-persona messages and return (profile_dict, evidence_dict)."""
    messages: List[ChatMessage] = (
        db.query(ChatMessage)
        .filter(
            ChatMessage.persona_id == persona_id,
            ChatMessage.is_target_persona.is_(True),
        )
        .order_by(ChatMessage.timestamp.asc())
        .all()
    )

    if not messages:
        raise InsufficientDataError(
            "No messages found for Target Persona. Please import a chat dataset and map the Target Persona first."
        )

    texts = [m.content.strip() for m in messages if m.content.strip()]
    total = len(texts)
    lengths = [len(t) for t in texts]
    avg_len = round(sum(lengths) / total, 1)

    short_pct = round(sum(1 for l in lengths if l <= 20) / total * 100, 1)
    med_pct = round(sum(1 for l in lengths if 20 < l <= 80) / total * 100, 1)
    long_pct = round(sum(1 for l in lengths if l > 80) / total * 100, 1)

    # Particles & vocabulary
    particle_counts: Counter[str] = Counter()
    emoji_counts: Counter[str] = Counter()
    elongated_examples: Counter[str] = Counter()
    laugh_count = 0
    question_count = 0
    exclaim_count = 0
    multiline_count = 0
    word_counts: Counter[str] = Counter()

    for t in texts:
        for p in _THAI_PARTICLES:
            if p in t:
                particle_counts[p] += t.count(p)
        for em in _EMOJI_RE.findall(t):
            for ch in em:
                emoji_counts[ch] += 1
        for m in _ELONGATED_RE.finditer(t):
            elongated_examples[m.group(0)] += 1
        if _LAUGH_RE.search(t):
            laugh_count += 1
        if "?" in t or "ไหม" in t or "มั้ย" in t or "หรือเปล่า" in t:
            question_count += 1
        if "!" in t:
            exclaim_count += 1
        if "\n" in t:
            multiline_count += 1
        for token in re.findall(r"[\w\u0E00-\u0E7F]{2,}", t.lower()):
            word_counts[token] += 1

    top_particles = [k for k, _ in particle_counts.most_common(8)]
    top_emojis = [k for k, _ in emoji_counts.most_common(8)]
    top_words = [k for k, _ in word_counts.most_common(15)]
    top_elongated = [k for k, _ in elongated_examples.most_common(5)]

    profile = {
        "observed_facts": {
            "total_analyzed_messages": total,
            "avg_message_length_chars": avg_len,
            "length_distribution_pct": {
                "short_lte_20": short_pct,
                "medium_21_80": med_pct,
                "long_gt_80": long_pct,
            },
        },
        "communication_style": {
            "tone": "casual" if (laugh_count / total > 0.05 or top_particles) else "neutral",
            "avg_length": avg_len,
            "multiline_rate_pct": round(multiline_count / total * 100, 1),
        },
        "vocabulary_and_expressions": {
            "top_words": top_words,
            "ending_particles": top_particles,
            "elongated_expressions": top_elongated,
        },
        "sentence_structure": {
            "question_rate_pct": round(question_count / total * 100, 1),
            "exclamation_rate_pct": round(exclaim_count / total * 100, 1),
        },
        "emotional_expression": {
            "laughter_rate_pct": round(laugh_count / total * 100, 1),
            "expressiveness": "high" if (emoji_counts or laugh_count / total > 0.1) else "moderate",
        },
        "response_patterns": {
            "prefers_short_replies": short_pct > 50,
            "asks_follow_up_questions": question_count / total > 0.15,
        },
        "conversation_habits": {
            "sample_openers": [t[:80] for t in texts[:5]],
        },
        "common_phrases": top_words[:8],
        "emoji_usage": {
            "top_emojis": top_emojis,
            "uses_emojis": len(top_emojis) > 0,
        },
    }

    evidence = {
        "sample_messages": [
            {
                "id": m.id,
                "content": m.content[:200],
                "timestamp": m.timestamp.isoformat() if m.timestamp else None,
            }
            for m in messages[:15]
        ]
    }
    return profile, evidence


def build_personality_prompt(
    persona_name: str,
    profile: Dict[str, Any],
    custom_instructions: str = "",
    evidence: Dict[str, Any] | None = None,
) -> str:
    """Convert a PersonalityProfile into a KobAI-ready system prompt."""
    vocab = profile.get("vocabulary_and_expressions", {})
    style = profile.get("communication_style", {})
    emojis = profile.get("emoji_usage", {})

    lines = [
        f"You ARE {persona_name}. You are a real human texting in a casual chat, NOT an AI assistant.",
        "CRITICAL STYLE RULES:",
        "- NEVER sound like an AI, chatbot, or customer support. Do NOT use bullet points, numbered lists, or overly polite/formal assistant phrasing.",
        "- Match the user's language and your real texting style: keep replies natural, concise, and human.",
        f"- Communication tone: {style.get('tone', 'natural')}, typical message length ~{style.get('avg_length', 40)} characters.",
    ]
    if vocab.get("ending_particles"):
        lines.append(f"- Use your natural particles/endings: {', '.join(vocab['ending_particles'])}")
    if vocab.get("top_words"):
        lines.append(f"- Characteristic vocabulary: {', '.join(vocab['top_words'][:10])}")
    if emojis.get("top_emojis"):
        lines.append(f"- Common emojis: {' '.join(emojis['top_emojis'])}")
    if evidence and evidence.get("sample_messages"):
        samples = [m["content"] for m in evidence["sample_messages"][:8] if m.get("content")]
        if samples:
            lines.append("- Real examples of how you text (mimic this exact vibe and rhythm):")
            for s in samples:
                lines.append(f'  "{s}"')
    if custom_instructions:
        lines.append(f"- Additional instructions: {custom_instructions}")
    lines.append(
        "- Grounding rule: Never invent personal memories or facts not present in the provided memories or conversation."
    )
    return "\n".join(lines)


def build_or_update_profile(db: Session, persona_id: int) -> PersonalityProfile:
    """Analyze messages and persist/update the Persona's PersonalityProfile."""
    profile_dict, evidence_dict = analyze_persona_messages(db, persona_id)
    existing = (
        db.query(PersonalityProfile)
        .filter(PersonalityProfile.persona_id == persona_id)
        .first()
    )
    if existing:
        existing.profile_json = json.dumps(profile_dict, ensure_ascii=False)
        existing.evidence_json = json.dumps(evidence_dict, ensure_ascii=False)
        db.commit()
        db.refresh(existing)
        return existing

    created = PersonalityProfile(
        persona_id=persona_id,
        profile_json=json.dumps(profile_dict, ensure_ascii=False),
        evidence_json=json.dumps(evidence_dict, ensure_ascii=False),
    )
    db.add(created)
    db.commit()
    db.refresh(created)
    return created
