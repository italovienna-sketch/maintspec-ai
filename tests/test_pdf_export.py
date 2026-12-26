"""Tests for Work Order & NR-12/LOTO PDF export in EN and PT-BR."""

from __future__ import annotations

from pathlib import Path

from backend.app.extractor import MaintenanceExtractor
from backend.app.parser import DocumentParser
from backend.app.pdf_export import generate_work_order_pdf

MANUALS_DIR = Path(__file__).resolve().parent.parent / "data" / "sample_manuals"


def test_export_work_order_pdf_en_and_pt_br() -> None:
    parsed = DocumentParser().parse_file(MANUALS_DIR / "centrifugal_pump_sop.pdf")
    spec = MaintenanceExtractor().extract(parsed, force_deterministic=True).spec

    pdf_en = generate_work_order_pdf(
        spec=spec,
        lang="en",
        checked_steps=[1, 2, 3],
        technician_name="A. Silva",
        work_order_ref="WO-2026-042",
    )
    assert pdf_en.startswith(b"%PDF-")
    assert len(pdf_en) > 2000

    pdf_pt = generate_work_order_pdf(
        spec=spec,
        lang="pt-BR",
        checked_steps=[1, 2, 3, 4, 5, 6],
        technician_name="M. Oliveira",
    )
    assert pdf_pt.startswith(b"%PDF-")
    assert len(pdf_pt) > 2000
