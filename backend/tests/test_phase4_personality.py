"""Phase 4 tests: Personality Replication Engine."""

import json
from fastapi.testclient import TestClient
from app.main import app


def test_personality_requires_dataset_and_analyzes_thai():
    with TestClient(app) as client:
        pid = client.post("/api/personas", json={"name": "Mint"}).json()["id"]

        # Without dataset -> 400
        empty_res = client.post(f"/api/personality/{pid}/build")
        assert empty_res.status_code == 400

        # Import Thai chat
        chat = (
            "[LINE] Chat\n2026/02/01\n"
            "09:00\tMint\tมอร์นิ่งจ้า วันนี้ไปกินข้าวกันไหม 😊\n"
            "09:01\tFriend\tไปจ้า\n"
            "09:02\tMint\tโอเคเลยจ้า 555 เจอกันนะ\n"
        ).encode("utf-8")
        client.post(
            "/api/datasets/import",
            data={"persona_id": str(pid), "dataset_name": "Mint LINE", "target_senders_json": json.dumps(["Mint"])},
            files={"file": ("mint.txt", chat, "text/plain")},
        )

        # Build profile
        res = client.post(f"/api/personality/{pid}/build")
        assert res.status_code == 200
        data = res.json()
        assert data["profile"]["observed_facts"]["total_analyzed_messages"] == 2
        assert "จ้า" in data["profile"]["vocabulary_and_expressions"]["ending_particles"]
        assert "😊" in data["profile"]["emoji_usage"]["top_emojis"]
        assert "Mint" in data["system_prompt_preview"]

        client.delete(f"/api/personas/{pid}")
