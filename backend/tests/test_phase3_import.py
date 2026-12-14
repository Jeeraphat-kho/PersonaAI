"""Phase 3 tests: Multi-format chat import, Thai Unicode, deduplication, and security."""

import io
import json
import zipfile
from fastapi.testclient import TestClient

from app.main import app


def test_line_thai_import_and_deduplication():
    line_txt = (
        "[LINE] Chat history with เพื่อนรัก\n"
        "2026/01/15\n"
        "10:30\tAlice\tสวัสดีจ้า วันนี้เป็นไงบ้าง\n"
        "10:31\tBob\tสบายดีครับ กำลังทำงานอยู่เลย\n"
    ).encode("utf-8")

    with TestClient(app) as client:
        p = client.post("/api/personas", json={"name": "Alice Replica"}).json()
        pid = p["id"]

        # Preview
        prev = client.post(
            "/api/datasets/preview",
            files={"file": ("line_chat.txt", line_txt, "text/plain")},
        )
        assert prev.status_code == 200
        pdata = prev.json()
        assert pdata["detected_platform"] == "line"
        assert pdata["total_messages"] == 2
        assert "Alice" in pdata["participants"]

        # Confirm import
        imp1 = client.post(
            "/api/datasets/import",
            data={
                "persona_id": str(pid),
                "dataset_name": "LINE Chat 1",
                "target_senders_json": json.dumps(["Alice"]),
            },
            files={"file": ("line_chat.txt", line_txt, "text/plain")},
        )
        assert imp1.status_code == 201
        assert imp1.json()["imported_count"] == 2
        assert imp1.json()["duplicate_count"] == 0

        # Re-import same file -> should deduplicate
        imp2 = client.post(
            "/api/datasets/import",
            data={
                "persona_id": str(pid),
                "dataset_name": "LINE Chat Duplicate",
                "target_senders_json": json.dumps(["Alice"]),
            },
            files={"file": ("line_chat.txt", line_txt, "text/plain")},
        )
        assert imp2.status_code == 201
        assert imp2.json()["imported_count"] == 0
        assert imp2.json()["duplicate_count"] == 2

        # Cleanup
        client.delete(f"/api/personas/{pid}")


def test_zip_import_and_security_rejection():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("chat.csv", "sender,content,timestamp\nMe,Hello world,2026-01-01T12:00:00Z\n")
    buf.seek(0)

    with TestClient(app) as client:
        prev = client.post(
            "/api/datasets/preview",
            files={"file": ("export.zip", buf.getvalue(), "application/zip")},
        )
        assert prev.status_code == 200
        assert prev.json()["total_messages"] == 1

        # Reject unsupported extension
        bad = client.post(
            "/api/datasets/preview",
            files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        )
        assert bad.status_code == 400


def test_messenger_thai_mojibake_fix():
    # Facebook Messenger exports UTF-8 bytes as Latin-1 escaped \u00XX
    thai_text = "สวัสดีครับ"
    mojibake = thai_text.encode("utf-8").decode("latin-1")
    payload = json.dumps(
        {
            "participants": [{"name": mojibake}],
            "messages": [
                {
                    "sender_name": mojibake,
                    "timestamp_ms": 1700000000000,
                    "content": mojibake,
                }
            ],
        },
        ensure_ascii=True,
    ).encode("utf-8")

    with TestClient(app) as client:
        prev = client.post(
            "/api/datasets/preview",
            files={"file": ("message_1.json", payload, "application/json")},
        )
        assert prev.status_code == 200
        data = prev.json()
        assert data["detected_platform"] == "messenger"
        assert data["participants"] == ["สวัสดีครับ"]
        assert data["sample_messages"][0]["content"] == "สวัสดีครับ"
