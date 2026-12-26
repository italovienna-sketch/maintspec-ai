#!/usr/bin/env python3
"""Automated evaluation gate for MaintSpec AI.

Measures across the 3 synthetic seed manuals:
1. Pydantic Schema Pass Rate (%)
2. Torque & Interval Exact-Match (%)
3. Mandatory Safety-Step Recall (%)
4. Page-Citation Faithfulness (%) — verifies verbatim quote existence on source_page
5. Spare Parts BOM SKU Recall (%)
6. Latency p50 / p95 (ms)

Writes ``evals/report.json`` and exits non-zero if any core metric falls below 90%.
"""

from __future__ import annotations

import json
import math
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.extractor import MaintenanceExtractor  # noqa: E402
from backend.app.parser import get_document_parser  # noqa: E402
from backend.app.schemas import MaintenanceSpec  # noqa: E402

GOLDEN_PATH = REPO_ROOT / "evals" / "golden_dataset.json"
MANUALS_DIR = REPO_ROOT / "data" / "sample_manuals"
REPORT_PATH = REPO_ROOT / "evals" / "report.json"
THRESHOLD_PCT = 90.0


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, math.ceil((pct / 100.0) * len(ordered)) - 1)
    return round(ordered[idx], 2)


def run_evaluation() -> dict[str, Any]:
    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    parser = get_document_parser()
    extractor = MaintenanceExtractor()

    manuals_total = len(golden["manuals"])
    schema_passes = 0

    ti_matched = 0
    ti_total = 0

    loto_matched = 0
    loto_total = 0

    sku_matched = 0
    sku_total = 0

    fault_matched = 0
    fault_total = 0

    cit_faithful = 0
    cit_total = 0

    latencies_ms: list[float] = []
    per_manual_results: list[dict[str, Any]] = []
    execution_mode = "deterministic"
    parser_backend = "pdfplumber"

    for entry in golden["manuals"]:
        pdf_path = MANUALS_DIR / entry["filename"]
        if not pdf_path.is_file():
            raise FileNotFoundError(
                f"Seed manual missing: {pdf_path}. Run scripts/generate_seed_manuals.py first."
            )

        parsed = parser.parse_file(pdf_path)
        response = extractor.extract(parsed)
        execution_mode = response.telemetry.execution_mode
        parser_backend = response.telemetry.parser_backend
        latencies_ms.append(response.telemetry.total_ms)

        try:
            spec = MaintenanceSpec.model_validate(response.spec.model_dump())
            schema_ok = True
            schema_passes += 1
        except Exception:  # noqa: BLE001
            spec = response.spec
            schema_ok = False

        page_text_map = {p.page_number: _norm(p.text) for p in parsed.pages}

        # 1. Mandatory safety step recall
        m_loto_hit = 0
        for expected_step in entry["mandatory_loto_steps"]:
            loto_total += 1
            kw = expected_step["keyword"].lower()
            exp_pg = expected_step["expected_page"]
            if any(
                kw in s.action.lower() and s.source_page == exp_pg
                for s in spec.loto_steps
            ):
                loto_matched += 1
                m_loto_hit += 1

        # 2. Torque & interval exact match
        m_ti_hit = 0
        m_ti_tot = len(entry["torque_specs"]) + len(entry["maintenance_intervals"])
        for exp_t in entry["torque_specs"]:
            ti_total += 1
            comp_norm = _norm(exp_t["component"])
            if any(
                _norm(t.component) == comp_norm
                and abs(t.torque_value - float(exp_t["torque_value"])) < 1e-6
                and t.unit == exp_t["unit"]
                and t.source_page == exp_t["expected_page"]
                for t in spec.torque_specs
            ):
                ti_matched += 1
                m_ti_hit += 1

        for exp_i in entry["maintenance_intervals"]:
            ti_total += 1
            comp_norm = _norm(exp_i["component"])
            if any(
                _norm(m.component) == comp_norm
                and abs(m.interval_value - float(exp_i["interval_value"])) < 1e-6
                and m.interval_unit == exp_i["interval_unit"]
                and m.source_page == exp_i["expected_page"]
                for m in spec.maintenance_intervals
            ):
                ti_matched += 1
                m_ti_hit += 1

        # 3. BOM SKU recall
        m_sku_hit = 0
        for exp_sku in entry["spare_part_skus"]:
            sku_total += 1
            if any(
                b.part_code == exp_sku["part_code"] and b.source_page == exp_sku["expected_page"]
                for b in spec.spare_parts_bom
            ):
                sku_matched += 1
                m_sku_hit += 1

        # 4. Fault code recall (informational)
        m_flt_hit = 0
        for exp_fc in entry["fault_codes"]:
            fault_total += 1
            if any(r.fault_code == exp_fc for r in spec.troubleshooting_rules):
                fault_matched += 1
                m_flt_hit += 1

        # 5. Page citation faithfulness
        m_cit_hit = 0
        for cit in spec.citations:
            cit_total += 1
            haystack = page_text_map.get(cit.source_page, "")
            needle = _norm(cit.source_quote)
            if needle and needle in haystack:
                cit_faithful += 1
                m_cit_hit += 1

        per_manual_results.append(
            {
                "manual_id": entry["manual_id"],
                "document_id_match": spec.document_id == entry["expected_document_id"],
                "schema_valid": schema_ok,
                "safety_recall_pct": round(100.0 * m_loto_hit / max(len(entry["mandatory_loto_steps"]), 1), 2),
                "torque_interval_match_pct": round(100.0 * m_ti_hit / max(m_ti_tot, 1), 2),
                "bom_sku_recall_pct": round(100.0 * m_sku_hit / max(len(entry["spare_part_skus"]), 1), 2),
                "fault_code_recall_pct": round(100.0 * m_flt_hit / max(len(entry["fault_codes"]), 1), 2),
                "citation_faithfulness_pct": round(100.0 * m_cit_hit / max(len(spec.citations), 1), 2),
                "citation_count": len(spec.citations),
                "latency_ms": response.telemetry.total_ms,
            }
        )

    metrics = {
        "pydantic_schema_pass_rate": round(100.0 * schema_passes / max(manuals_total, 1), 2),
        "torque_and_interval_exact_match": round(100.0 * ti_matched / max(ti_total, 1), 2),
        "mandatory_safety_step_recall": round(100.0 * loto_matched / max(loto_total, 1), 2),
        "page_citation_faithfulness": round(100.0 * cit_faithful / max(cit_total, 1), 2),
        "bom_sku_recall": round(100.0 * sku_matched / max(sku_total, 1), 2),
        "fault_code_recall": round(100.0 * fault_matched / max(fault_total, 1), 2),
        "latency_p50_ms": _percentile(latencies_ms, 50),
        "latency_p95_ms": _percentile(latencies_ms, 95),
    }

    gated_keys = [
        "pydantic_schema_pass_rate",
        "torque_and_interval_exact_match",
        "mandatory_safety_step_recall",
        "page_citation_faithfulness",
    ]
    passed = all(metrics[k] >= THRESHOLD_PCT for k in gated_keys)

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "execution_mode": execution_mode,
        "parser_backend": parser_backend,
        "manuals_evaluated": manuals_total,
        "threshold_pct": THRESHOLD_PCT,
        "passed": passed,
        "metrics": metrics,
        "counts": {
            "schema_passes": f"{schema_passes}/{manuals_total}",
            "torque_and_interval": f"{ti_matched}/{ti_total}",
            "safety_steps": f"{loto_matched}/{loto_total}",
            "citations_faithful": f"{cit_faithful}/{cit_total}",
            "bom_skus": f"{sku_matched}/{sku_total}",
            "fault_codes": f"{fault_matched}/{fault_total}",
        },
        "per_manual": per_manual_results,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    report = run_evaluation()
    m = report["metrics"]
    print("=== MaintSpec AI Evaluation Report ===")
    print(f"Mode: {report['execution_mode']} | Parser: {report['parser_backend']} | Manuals: {report['manuals_evaluated']}")
    print(f"  Pydantic Schema Pass Rate      : {m['pydantic_schema_pass_rate']:.2f}% ({report['counts']['schema_passes']})")
    print(f"  Torque & Interval Exact-Match  : {m['torque_and_interval_exact_match']:.2f}% ({report['counts']['torque_and_interval']})")
    print(f"  Mandatory Safety-Step Recall   : {m['mandatory_safety_step_recall']:.2f}% ({report['counts']['safety_steps']})")
    print(f"  Page-Citation Faithfulness     : {m['page_citation_faithfulness']:.2f}% ({report['counts']['citations_faithful']})")
    print(f"  BOM SKU Recall                 : {m['bom_sku_recall']:.2f}% ({report['counts']['bom_skus']})")
    print(f"  Latency p50 / p95              : {m['latency_p50_ms']:.2f} ms / {m['latency_p95_ms']:.2f} ms")
    print(f"Report written to {REPORT_PATH}")
    if not report["passed"]:
        print(f"FAIL: One or more core metrics fell below {THRESHOLD_PCT:.1f}%.", file=sys.stderr)
        return 1
    print(f"PASS: All core metrics >= {THRESHOLD_PCT:.1f}%.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
