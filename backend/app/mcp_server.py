"""Read-only FastMCP server exposing MaintSpec AI engineering tools over Streamable HTTP.

Tools exposed (all strictly read-only, idempotent, non-destructive):
1. ``list_sample_manuals()``
2. ``parse_and_extract_manual(manual_id_or_path)``
3. ``get_loto_safety_checklist(manual_id)``
4. ``get_spare_parts_bom(manual_id)``
5. ``query_torque_and_intervals(manual_id, component_query)``

Security guardrail: file paths supplied to ``parse_and_extract_manual`` are strictly
sandboxed inside ``data/sample_manuals/`` to prevent path traversal attacks.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from typing import Any

import mcp.types as mcp_types
from fastmcp import FastMCP

from backend.app.extractor import MaintenanceExtractor
from backend.app.parser import get_document_parser
from backend.app.schemas import ExtractionResponse, SampleManualInfo

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SAMPLE_MANUALS_DIR = (REPO_ROOT / "data" / "sample_manuals").resolve()

READ_ONLY_ANNOTATIONS = mcp_types.ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=False,
)

mcp = FastMCP(
    name="MaintSpec AI",
    instructions=(
        "Read-only Industrial Technical Manual & SOP Document AI server. "
        "Parse synthetic industrial maintenance manuals, retrieve NR-12 / LOTO safety checklists, "
        "spare parts BOMs, torque specs, and preventive maintenance intervals with page-level provenance."
    ),
)

_extractor = MaintenanceExtractor()


def resolve_sample_manual_path(manual_id_or_path: str) -> Path:
    """Resolve a manual ID or relative filename strictly within ``data/sample_manuals/``."""
    raw = (manual_id_or_path or "").strip()
    if not raw:
        raise ValueError("manual_id_or_path must not be empty.")

    # Disallow explicit parent traversal tokens before resolving
    if ".." in Path(raw).parts:
        raise ValueError(f"Access denied: path traversal is not allowed ('{raw}').")

    candidate_names: list[str] = []
    if raw.endswith(".pdf"):
        candidate_names.append(raw)
    else:
        candidate_names.append(f"{raw}.pdf")
        candidate_names.append(raw)

    for candidate in candidate_names:
        cand_path = Path(candidate)
        target = cand_path.resolve() if cand_path.is_absolute() else (SAMPLE_MANUALS_DIR / cand_path).resolve()
        try:
            target.relative_to(SAMPLE_MANUALS_DIR)
        except ValueError as exc:
            raise ValueError(
                f"Access denied: '{raw}' resolves outside the sandboxed sample manuals directory."
            ) from exc
        if target.is_file() and target.suffix.lower() == ".pdf":
            return target

    # Allow matching by filename stem
    for pdf_file in sorted(SAMPLE_MANUALS_DIR.glob("*.pdf")):
        if pdf_file.stem == raw:
            return pdf_file.resolve()

    raise FileNotFoundError(
        f"Sample manual '{raw}' not found. Call list_sample_manuals() for valid IDs."
    )


@lru_cache(maxsize=8)
def _extract_cached_by_path(pdf_path_str: str, mtime_ns: int) -> ExtractionResponse:
    """Cache deterministic extractions keyed by absolute path and mtime."""
    _ = mtime_ns
    parser = get_document_parser()
    parsed = parser.parse_file(pdf_path_str)
    return _extractor.extract(parsed, force_deterministic=True)


def list_sample_manual_infos() -> list[SampleManualInfo]:
    """Enumerate all seeded synthetic manuals in ``data/sample_manuals/``."""
    if not SAMPLE_MANUALS_DIR.exists():
        return []
    infos: list[SampleManualInfo] = []
    for pdf_path in sorted(SAMPLE_MANUALS_DIR.glob("*.pdf")):
        result = _extract_cached_by_path(str(pdf_path.resolve()), pdf_path.stat().st_mtime_ns)
        spec = result.spec
        infos.append(
            SampleManualInfo(
                manual_id=pdf_path.stem,
                filename=pdf_path.name,
                document_id=spec.document_id,
                title=spec.title,
                equipment_model=spec.equipment_model,
                revision=spec.revision,
                applicable_standards=spec.applicable_standards,
                page_count=spec.page_count,
                file_size_bytes=pdf_path.stat().st_size,
            )
        )
    return infos


def _load_extraction(manual_id_or_path: str, *, allow_live_llm: bool = False) -> ExtractionResponse:
    pdf_path = resolve_sample_manual_path(manual_id_or_path)
    if not allow_live_llm:
        return _extract_cached_by_path(str(pdf_path), pdf_path.stat().st_mtime_ns)
    parser = get_document_parser()
    parsed = parser.parse_file(pdf_path)
    return _extractor.extract(parsed, force_deterministic=False)


@mcp.tool(annotations=READ_ONLY_ANNOTATIONS)
def list_sample_manuals() -> list[dict[str, Any]]:
    """List all available synthetic industrial technical manuals ready for inspection."""
    return [info.model_dump() for info in list_sample_manual_infos()]


@mcp.tool(annotations=READ_ONLY_ANNOTATIONS)
def parse_and_extract_manual(manual_id_or_path: str) -> dict[str, Any]:
    """Parse and extract the full validated MaintenanceSpec JSON and telemetry for a sample manual.

    Args:
        manual_id_or_path: Sample manual ID (e.g. ``centrifugal_pump_sop``) or filename inside ``data/sample_manuals/``.
    """
    result = _load_extraction(manual_id_or_path, allow_live_llm=True)
    return result.model_dump()


@mcp.tool(annotations=READ_ONLY_ANNOTATIONS)
def get_loto_safety_checklist(manual_id: str) -> dict[str, Any]:
    """Return the mandatory NR-12 / LOTO zero-energy safety checklist with page citations.

    Args:
        manual_id: Sample manual ID (e.g. ``nr12_loto_procedure``).
    """
    result = _load_extraction(manual_id)
    spec = result.spec
    return {
        "manual_id": resolve_sample_manual_path(manual_id).stem,
        "document_id": spec.document_id,
        "equipment_model": spec.equipment_model,
        "applicable_standards": spec.applicable_standards,
        "total_steps": len(spec.loto_steps),
        "loto_steps": [s.model_dump() for s in spec.loto_steps],
    }


@mcp.tool(annotations=READ_ONLY_ANNOTATIONS)
def get_spare_parts_bom(manual_id: str) -> dict[str, Any]:
    """Return the structured Spare Parts Bill of Materials (BOM) with SKUs and criticality.

    Args:
        manual_id: Sample manual ID (e.g. ``mixproof_valve_maintenance``).
    """
    result = _load_extraction(manual_id)
    spec = result.spec
    return {
        "manual_id": resolve_sample_manual_path(manual_id).stem,
        "document_id": spec.document_id,
        "equipment_model": spec.equipment_model,
        "total_items": len(spec.spare_parts_bom),
        "spare_parts_bom": [p.model_dump() for p in spec.spare_parts_bom],
    }


@mcp.tool(annotations=READ_ONLY_ANNOTATIONS)
def query_torque_and_intervals(manual_id: str, component_query: str = "") -> dict[str, Any]:
    """Search fastener torque specs and preventive maintenance intervals for a component.

    Args:
        manual_id: Sample manual ID (e.g. ``centrifugal_pump_sop``).
        component_query: Optional case-insensitive substring filter (e.g. ``seal``, ``bearing``, ``clamp``).
    """
    result = _load_extraction(manual_id)
    spec = result.spec
    q = (component_query or "").strip().lower()

    if q:
        torque_matches = [
            t.model_dump()
            for t in spec.torque_specs
            if q in t.component.lower() or q in t.fastener.lower() or q in t.notes.lower()
        ]
        interval_matches = [
            m.model_dump()
            for m in spec.maintenance_intervals
            if q in m.component.lower() or q in m.task.lower()
        ]
    else:
        torque_matches = [t.model_dump() for t in spec.torque_specs]
        interval_matches = [m.model_dump() for m in spec.maintenance_intervals]

    return {
        "manual_id": resolve_sample_manual_path(manual_id).stem,
        "document_id": spec.document_id,
        "equipment_model": spec.equipment_model,
        "query": component_query,
        "torque_specs": torque_matches,
        "maintenance_intervals": interval_matches,
    }
