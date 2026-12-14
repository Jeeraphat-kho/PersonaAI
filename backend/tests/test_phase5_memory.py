"""Phase 5 tests: 3-tier Memory System, ChromaDB semantic search, and Persona isolation."""

import json
from fastapi.testclient import TestClient
from app.main import app


def test_memory_extraction_semantic_search_and_isolation():
    with TestClient(app) as client:
        p1 = client.post("/api/personas", json={"name": "Persona One"}).json()["id"]
        p2 = client.post("/api/personas", json={"name": "Persona Two"}).json()["id"]

        # Import chat for Persona One
        chat = (
            "[LINE] Chat\n2026/03/10\n"
            "18:00\tPersona One\tเมื่อวานไปกินชาบูที่สยามกับเพื่อน อร่อยมากเลย\n"
        ).encode("utf-8")
        client.post(
            "/api/datasets/import",
            data={"persona_id": str(p1), "dataset_name": "P1 Chat", "target_senders_json": json.dumps(["Persona One"])},
            files={"file": ("p1.txt", chat, "text/plain")},
        )

        # Extract memories
        ext = client.post(f"/api/memories/{p1}/extract")
        assert ext.status_code == 200
        assert ext.json()["extracted_count"] == 1

        # Semantic search on Persona One
        search_p1 = client.get(f"/api/memories/{p1}", params={"q": "ชาบู สยาม"})
        assert search_p1.status_code == 200
        assert len(search_p1.json()) == 1

        # Persona Two must have 0 memories (strict isolation)
        search_p2 = client.get(f"/api/memories/{p2}", params={"q": "ชาบู สยาม"})
        assert search_p2.status_code == 200
        assert len(search_p2.json()) == 0

        client.delete(f"/api/personas/{p1}")
        client.delete(f"/api/personas/{p2}")
