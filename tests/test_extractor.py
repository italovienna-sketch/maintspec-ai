"""Tests for deterministic extractor, LLM provider routing, and fallback behavior."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from backend.app.extractor import MaintenanceExtractor, resolve_execution_mode
from backend.app.parser import DocumentParser
from backend.app.schemas import MaintenanceSpec, SafetyLotoStep

MANUALS_DIR = Path(__file__).resolve().parent.parent / "data" / "sample_manuals"


def test_resolve_execution_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert resolve_execution_mode() == ("deterministic", None)

    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    mode, model = resolve_execution_mode()
    assert mode == "llm_gemini"
    assert model == "gemini-helium"

    assert resolve_execution_mode(force_deterministic=True) == ("deterministic", None)

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "fake-openai")
    mode_oai, model_oai = resolve_execution_mode()
    assert mode_oai == "llm_openai"
    assert model_oai == "gpt-4o-mini"


def test_deterministic_extraction_all_seed_manuals(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAINT_PARSER_BACKEND", "pdfplumber")
    parser = DocumentParser()
    extractor = MaintenanceExtractor()

    pump_doc = parser.parse_file(MANUALS_DIR / "centrifugal_pump_sop.pdf")
    res = extractor.extract(pump_doc, force_deterministic=True)
    assert res.telemetry.execution_mode == "deterministic"
    assert res.telemetry.schema_valid is True
    assert res.spec.document_id == "SOP-CP400-REV4"
    assert len(res.spec.loto_steps) == 6
    assert len(res.spec.torque_specs) == 5
    assert len(res.spec.maintenance_intervals) == 4
    assert len(res.spec.spare_parts_bom) == 6
    assert len(res.spec.troubleshooting_rules) == 4
    assert len(res.spec.citations) == 25


def test_prose_only_custom_pdf_extraction(monkeypatch: pytest.MonkeyPatch) -> None:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.drawString(50, 780, "SOP-CUSTOM-01 Custom Conveyor Motor Manual")
    c.drawString(50, 750, "Step 1: Lockout and disconnect 480 VAC breaker before service.")
    c.drawString(50, 725, "Tighten Drive Pulley Hub Bolts to 84 Nm using calibrated wrench.")
    c.drawString(50, 700, "Inspect drive belt tension every 1000 hours of operation.")
    c.save()

    monkeypatch.setenv("MAINT_PARSER_BACKEND", "pdfplumber")
    parsed = DocumentParser().parse_bytes(buf.getvalue(), source_name="custom.pdf")
    res = MaintenanceExtractor().extract(parsed, force_deterministic=True)
    assert res.spec.document_id == "SOP-CUSTOM-01"
    assert len(res.spec.loto_steps) >= 1
    assert any(abs(t.torque_value - 84.0) < 0.01 for t in res.spec.torque_specs)
    assert any(abs(m.interval_value - 1000.0) < 0.01 for m in res.spec.maintenance_intervals)


def test_llm_failure_gracefully_falls_back_to_deterministic(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "invalid-test-key")
    monkeypatch.setenv("MAINT_PARSER_BACKEND", "pdfplumber")
    parsed = DocumentParser().parse_file(MANUALS_DIR / "nr12_loto_procedure.pdf")
    extractor = MaintenanceExtractor()

    def _boom(*_args, **_kwargs):
        raise RuntimeError("upstream LLM timeout")

    monkeypatch.setattr(extractor, "_extract_with_gemini", _boom)
    res = extractor.extract(parsed)
    assert res.telemetry.execution_mode == "deterministic"
    assert res.telemetry.warning is not None
    assert "fell back to deterministic" in res.telemetry.warning.lower()
    assert res.spec.document_id == "LOTO-PKG09-REV5"


def test_llm_success_path_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "mock-key")
    monkeypatch.setenv("MAINT_PARSER_BACKEND", "pdfplumber")
    parsed = DocumentParser().parse_file(MANUALS_DIR / "mixproof_valve_maintenance.pdf")
    extractor = MaintenanceExtractor()

    fake_spec = MaintenanceSpec(
        document_id="PM-MV33-REV2",
        title="Mocked Valve Spec",
        equipment_model="Series MV-33",
        source_filename="mixproof_valve_maintenance.pdf",
        page_count=4,
        loto_steps=[
            SafetyLotoStep(
                step_number=1,
                action="Isolate 6.0 bar compressed air supply valve AV-33.",
                energy_source="Pneumatic",
                required_ppe="Safety glasses",
                verification_method="Gauge 0.0 bar",
                source_page=1,
                source_quote="Isolate 6.0 bar compressed air header valve AV-33",
            )
        ],
    )
    monkeypatch.setattr(extractor, "_extract_with_gemini", lambda *_a, **_kw: (fake_spec, 1))
    res = extractor.extract(parsed)
    assert res.telemetry.execution_mode == "llm_gemini"
    assert res.telemetry.model_name == "gemini-helium"
    assert res.telemetry.retries_used == 1
    assert res.spec.document_id == "PM-MV33-REV2"
