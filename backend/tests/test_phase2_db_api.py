"""Phase 2 tests: Database schema, Persona CRUD, and health check."""

from fastapi.testclient import TestClient
from app.main import app


def test_health_and_persona_crud():
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"
        assert res.json()["database"] == "connected"

        # Create Persona
        create_res = client.post(
            "/api/personas",
            json={"name": "ทดสอบ Persona", "description": "Thai Unicode test", "avatar_color": "#10b981"},
        )
        assert create_res.status_code == 201
        persona = create_res.json()
        assert persona["name"] == "ทดสอบ Persona"
        pid = persona["id"]

        # List Personas
        list_res = client.get("/api/personas")
        assert list_res.status_code == 200
        assert any(p["id"] == pid for p in list_res.json())

        # Update Persona
        patch_res = client.patch(f"/api/personas/{pid}", json={"name": "Updated Persona"})
        assert patch_res.status_code == 200
        assert patch_res.json()["name"] == "Updated Persona"

        # Delete Persona
        del_res = client.delete(f"/api/personas/{pid}")
        assert del_res.status_code == 204
