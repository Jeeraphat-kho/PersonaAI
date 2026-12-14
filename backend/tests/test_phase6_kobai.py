"""Phase 6 tests: Settings API key masking, Dashboard stats, and Chat Session CRUD."""

from fastapi.testclient import TestClient
from app.main import app


def test_settings_masking_dashboard_and_chat_sessions():
    with TestClient(app) as client:
        # Update settings with a dummy key
        upd = client.put(
            "/api/settings",
            json={
                "base_url": "https://kob-ai.dev/v1",
                "model": "glm-5.3-flash",
                "api_key": "kob_test_secret_12345678",
                "temperature": 0.8,
            },
        )
        assert upd.status_code == 200
        data = upd.json()
        assert data["has_api_key"] is True
        assert "kob_test_secret_12345678" not in data["api_key_masked"]
        assert data["api_key_masked"].startswith("kob_")

        # Dashboard stats
        dash = client.get("/api/settings/dashboard")
        assert dash.status_code == 200
        assert dash.json()["database_status"] == "connected"

        # Chat session CRUD
        pid = client.post("/api/personas", json={"name": "Chat Test"}).json()["id"]
        sess = client.post("/api/chat/sessions", json={"persona_id": pid, "title": "Test Chat"})
        assert sess.status_code == 201
        sid = sess.json()["id"]

        listed = client.get("/api/chat/sessions", params={"persona_id": pid})
        assert listed.status_code == 200
        assert any(s["id"] == sid for s in listed.json())

        client.delete(f"/api/chat/sessions/{sid}")
        client.delete(f"/api/personas/{pid}")
