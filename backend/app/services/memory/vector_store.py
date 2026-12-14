"""ChromaDB vector store wrapper with strict per-Persona collection isolation."""

from typing import Any, Dict, List
import chromadb

from app.core.config import settings


class MemoryVectorStore:
    """Manages per-persona ChromaDB collections for semantic memory search."""

    def __init__(self) -> None:
        settings.ensure_directories()
        self._client = chromadb.PersistentClient(path=str(settings.CHROMA_PERSIST_DIR))

    def _collection(self, persona_id: int):
        return self._client.get_or_create_collection(
            name=f"persona_{persona_id}_memories",
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_memory(
        self, persona_id: int, memory_id: int, content: str, memory_type: str
    ) -> None:
        """Index or update a memory item in the Persona's ChromaDB collection."""
        col = self._collection(persona_id)
        col.upsert(
            ids=[str(memory_id)],
            documents=[content],
            metadatas=[{"memory_type": memory_type, "memory_id": memory_id}],
        )

    def query_memories(
        self, persona_id: int, query_text: str, n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """Semantic search over a Persona's memories. Returns ranked matches."""
        col = self._collection(persona_id)
        count = col.count()
        if count == 0 or not query_text.strip():
            return []
        res = col.query(
            query_texts=[query_text],
            n_results=min(n_results, count),
        )
        ids = res.get("ids", [[]])[0]
        distances = res.get("distances", [[]])[0]
        matches: List[Dict[str, Any]] = []
        for mid, dist in zip(ids, distances):
            similarity = max(0.0, 1.0 - float(dist))
            matches.append({"memory_id": int(mid), "similarity": round(similarity, 4)})
        return matches

    def delete_memory(self, persona_id: int, memory_id: int) -> None:
        """Remove a single memory from ChromaDB."""
        col = self._collection(persona_id)
        try:
            col.delete(ids=[str(memory_id)])
        except Exception:
            pass

    def delete_persona_collection(self, persona_id: int) -> None:
        """Delete the entire ChromaDB collection for a Persona."""
        try:
            self._client.delete_collection(name=f"persona_{persona_id}_memories")
        except Exception:
            pass


vector_store = MemoryVectorStore()
