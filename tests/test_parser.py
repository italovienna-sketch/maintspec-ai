"""Tests for DocumentParser singleton behavior, graceful fallbacks, and real seed PDF parsing."""

from __future__ import annotations

import logging
import sys
import types
from pathlib import Path

import pytest

from backend.app.parser import DocumentParser, get_document_parser

MANUALS_DIR = Path(__file__).resolve().parent.parent / "data" / "sample_manuals"


def test_get_document_parser_returns_singleton() -> None:
    p1 = get_document_parser()
    p2 = get_document_parser()
    assert p1 is p2


def test_docling_converter_initialized_once(monkeypatch: pytest.MonkeyPatch) -> None:
    init_calls = 0

    class FakeTextItem:
        def __init__(self, text: str, page_no: int) -> None:
            self.text = text
            self.prov = [types.SimpleNamespace(page_no=page_no)]

    class FakeDoc:
        texts = [FakeTextItem("Model CP-400 Casing Cover Bolts 68 Nm", 1)]
        tables: list[object] = []

        @staticmethod
        def export_to_markdown() -> str:
            return "Model CP-400 Casing Cover Bolts 68 Nm"

    class FakeConverter:
        def __init__(self) -> None:
            nonlocal init_calls
            init_calls += 1

        def convert(self, path: str) -> object:
            return types.SimpleNamespace(document=FakeDoc())

    fake_dc_mod = types.ModuleType("docling.document_converter")
    fake_dc_mod.DocumentConverter = FakeConverter  # type: ignore[attr-defined]
    fake_docling_pkg = types.ModuleType("docling")
    monkeypatch.setitem(sys.modules, "docling", fake_docling_pkg)
    monkeypatch.setitem(sys.modules, "docling.document_converter", fake_dc_mod)
    monkeypatch.setenv("MAINT_PARSER_BACKEND", "auto")

    parser = DocumentParser()
    pdf_bytes = (MANUALS_DIR / "centrifugal_pump_sop.pdf").read_bytes()
    d1 = parser.parse_bytes(pdf_bytes, "a.pdf")
    d2 = parser.parse_bytes(pdf_bytes, "b.pdf")
    assert d1.backend_used == "docling"
    assert d2.backend_used == "docling"
    assert init_calls == 1
    assert parser.docling_init_count == 1


def test_fallback_to_pdfplumber_when_docling_fails(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    class BrokenConverter:
        def __init__(self) -> None:
            raise RuntimeError("offline model download blocked")

    fake_dc_mod = types.ModuleType("docling.document_converter")
    fake_dc_mod.DocumentConverter = BrokenConverter  # type: ignore[attr-defined]
    fake_docling_pkg = types.ModuleType("docling")
    monkeypatch.setitem(sys.modules, "docling", fake_docling_pkg)
    monkeypatch.setitem(sys.modules, "docling.document_converter", fake_dc_mod)
    monkeypatch.setenv("MAINT_PARSER_BACKEND", "auto")

    caplog.set_level(logging.INFO)
    parser = DocumentParser()
    parsed = parser.parse_file(MANUALS_DIR / "mixproof_valve_maintenance.pdf")
    assert parsed.backend_used == "pdfplumber"
    assert parsed.page_count == 4
    assert any("falling back" in rec.message.lower() for rec in caplog.records)


def test_parse_all_seed_manuals_pdfplumber_and_pypdf(monkeypatch: pytest.MonkeyPatch) -> None:
    pdf_files = sorted(MANUALS_DIR.glob("*.pdf"))
    assert len(pdf_files) == 3

    parser = DocumentParser()
    monkeypatch.setenv("MAINT_PARSER_BACKEND", "pdfplumber")
    for pdf in pdf_files:
        doc = parser.parse_file(pdf)
        assert doc.page_count == 4
        assert doc.backend_used == "pdfplumber"
        assert sum(len(p.tables) for p in doc.pages) >= 5

    monkeypatch.setenv("MAINT_PARSER_BACKEND", "pypdf")
    doc_pypdf = parser.parse_file(pdf_files[0])
    assert doc_pypdf.backend_used == "pypdf"
    assert doc_pypdf.page_count == 4


def test_reject_invalid_pdf_header() -> None:
    parser = DocumentParser()
    with pytest.raises(ValueError, match="magic header"):
        parser.parse_bytes(b"NOT_A_PDF", source_name="fake.pdf")
