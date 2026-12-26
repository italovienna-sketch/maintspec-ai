"""Integration tests for FastAPI REST endpoints and upload guardrails."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import MAX_UPLOAD_BYTES, app

MANUALS_DIR = Path(__file__).resolve().parent.parent / "data" / "sample_manuals"


def test_health_and_samples_endpoints() -> None:
    with TestClient(app) as client:
        h = client.get("/health")
        assert h.status_code == 200
        body = h.json()
        assert body["status"] == "ok"
        assert body["mcp_endpoint"] == "/mcp"

        s = client.get("/api/samples")
        assert s.status_code == 200
        samples = s.json()
        assert len(samples) == 3
        ids = {item["manual_id"] for item in samples}
        assert ids == {
            "centrifugal_pump_sop",
            "mixproof_valve_maintenance",
            "nr12_loto_procedure",
        }


def test_download_sample_pdf_and_traversal_blocked() -> None:
    with TestClient(app) as client:
        ok = client.get("/api/samples/centrifugal_pump_sop/pdf")
        assert ok.status_code == 200
        assert ok.headers["content-type"] == "application/pdf"
        assert ok.content.startswith(b"%PDF-")

        missing = client.get("/api/samples/does_not_exist/pdf")
        assert missing.status_code == 404

        traversal = client.get("/api/samples/..%2F..%2Fetc%2Fpasswd/pdf")
        assert traversal.status_code in {400, 404}


def test_extract_sample_and_upload_and_guardrails() -> None:
    pdf_bytes = (MANUALS_DIR / "mixproof_valve_maintenance.pdf").read_bytes()
    with TestClient(app) as client:
        sample_res = client.post("/api/extract/sample/mixproof_valve_maintenance")
        assert sample_res.status_code == 200
        data = sample_res.json()
        assert data["spec"]["document_id"] == "PM-MV33-REV2"
        assert data["telemetry"]["schema_valid"] is True

        upload_res = client.post(
            "/api/extract",
            files={"file": ("uploaded_valve.pdf", pdf_bytes, "application/pdf")},
        )
        assert upload_res.status_code == 200
        assert upload_res.json()["spec"]["source_filename"] == "uploaded_valve.pdf"

        bad_ext = client.post(
            "/api/extract",
            files={"file": ("notes.txt", b"hello world", "text/plain")},
        )
        assert bad_ext.status_code == 415

        bad_magic = client.post(
            "/api/extract",
            files={"file": ("spoof.pdf", b"not a real pdf header", "application/pdf")},
        )
        assert bad_magic.status_code == 400

        oversized = b"%PDF-1.4\n" + (b"0" * (MAX_UPLOAD_BYTES + 1024))
        too_big = client.post(
            "/api/extract",
            files={"file": ("huge.pdf", oversized, "application/pdf")},
        )
        assert too_big.status_code == 413


def test_export_pdf_and_telemetry_endpoints() -> None:
    with TestClient(app) as client:
        ext = client.post("/api/extract/sample/nr12_loto_procedure")
        assert ext.status_code == 200
        spec = ext.json()["spec"]

        exp = client.post(
            "/api/export-pdf",
            json={"spec": spec, "lang": "pt-BR", "checked_steps": [1, 2, 4]},
        )
        assert exp.status_code == 200
        assert exp.headers["content-type"] == "application/pdf"
        assert exp.content.startswith(b"%PDF-")

        tel = client.get("/api/telemetry")
        assert tel.status_code == 200
        tel_json = tel.json()
        assert tel_json["latency"]["total_runs"] >= 1
