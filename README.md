# MaintSpec AI

CPU-only, cloud-native Document AI engine and read-only FastMCP server that turns unstructured industrial maintenance manuals and SOP PDFs into schema-validated engineering specs, checkable NR-12/LOTO safety checklists, spare-parts BOMs, and printable Work Order PDFs — with page-level citation provenance.

- **Live demo:** <https://maintspec-ai-7e7bh2xyoa-wl.a.run.app> (Google Cloud Run, `us-west2`)
- **MCP endpoint:** <https://maintspec-ai-7e7bh2xyoa-wl.a.run.app/mcp> (Streamable HTTP, read-only)
- **CI:** [MaintSpec AI CI](https://github.com/italovienna-sketch/maintspec-ai/actions/workflows/ci.yml)

## Problem

Industrial maintenance teams store critical safety procedures (LOTO/NR-12), torque values, preventive intervals, and spare-part SKUs inside dense multi-page PDF manuals. Searching them manually on the shop floor is slow and error-prone, while naive LLM extraction risks hallucinating numbers or omitting safety steps without traceability back to the source page.

MaintSpec AI enforces strict Pydantic v2 validation and verbatim `source_quote` + `source_page` checks on every extracted item, exposing the structured output via REST API, a bilingual web UI, printable Work Order PDFs, and a read-only MCP server for AI agents.

## Architecture

```mermaid
flowchart LR
    A["PDF Upload (<=8 MB)\nor 3 Synthetic Seed Manuals"] --> B["Singleton DocumentParser\n(Docling CPU -> pdfplumber -> pypdf)"]
    B --> C["MaintenanceExtractor\n(Live LLM: Instructor + google-genai/OpenAI\nFallback: Deterministic Table/Regex Engine)"]
    C --> D["Strict Pydantic v2 Validation\n(Unit norm, SKU regex, page bounds,\nverbatim source_quote provenance)"]
    D --> E["FastAPI REST API\n/api/extract · /api/samples\n/api/telemetry · /api/export-pdf"]
    D --> F["FastMCP Server (/mcp)\nStreamable HTTP · 5 Read-Only Tools"]
    E --> G["React + TypeScript SPA\nEN / PT-BR"]
    E --> H["Work Order PDF Export\nReportLab NR-12 / LOTO Sheet"]
    D --> I["Automated Eval Gate\nevals/run_evals.py (>= 90% CI Gate)"]
```

- **Document parsing (`backend/app/parser.py`):** Singleton `Docling` converter (`MAINT_PARSER_BACKEND=auto`) with clean fallback to `pdfplumber` and `pypdf`.
- **Extraction (`backend/app/extractor.py`):** Optional live LLM mode using `instructor` + `google-genai` (or OpenAI); defaults to a deterministic table/section/regex extractor so tests, CI, and public demos run reliably with zero API key cost.
- **Provenance schema (`backend/app/schemas.py`):** Every safety step, torque spec, maintenance interval, spare part, and troubleshooting rule enforces `1 <= source_page <= page_count` and a verbatim `source_quote`.
- **Read-only MCP server (`backend/app/mcp_server.py`):** Mounted at `/mcp` (`stateless_http=True`) exposing 5 read-only tools restricted to `data/sample_manuals/` with path-traversal sandboxing.
- **Synthetic seed data (`scripts/generate_seed_manuals.py`):** Generates 3 public 4-page PDFs (`centrifugal_pump_sop.pdf`, `mixproof_valve_maintenance.pdf`, `nr12_loto_procedure.pdf`) with zero confidential or employer-owned data.

## How to run

### Local development (Python + Vite)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Generate synthetic manuals
python scripts/generate_seed_manuals.py

# Build React frontend (served by FastAPI at /)
cd frontend && npm install && npx tsc --noEmit && npm run build && cd ..

# Run FastAPI + FastMCP on port 8080
uvicorn backend.app.main:app --host 0.0.0.0 --port 8080
```

Optional live LLM mode (not required):

```bash
export GEMINI_API_KEY="your-key"
export GEMINI_MODEL="gemini-helium"
```

### Docker

```bash
docker build -t maintspec-ai:local .
docker run --rm -p 8080:8080 maintspec-ai:local
# Health: http://localhost:8080/health
# UI:     http://localhost:8080/
# MCP:    http://localhost:8080/mcp
```

### MCP client config

```json
{
  "mcpServers": {
    "maintspec-ai": {
      "url": "https://maintspec-ai-7e7bh2xyoa-wl.a.run.app/mcp",
      "transport": "streamable-http"
    }
  }
}
```

Exposed read-only tools: `list_sample_manuals`, `parse_and_extract_manual`, `get_loto_safety_checklist`, `get_spare_parts_bom`, and `query_torque_and_intervals`.

## Tests & evals

Commands:

```bash
ruff check backend tests evals scripts
pytest -v
python evals/run_evals.py
```

Latest measured results (executed in **deterministic / `pdfplumber` CPU-only mode** across the 3 synthetic 4-page manuals):

| Metric | Measured Result | Gate |
| :--- | :--- | :--- |
| Lint (`ruff check backend tests evals scripts`) | All checks passed | 0 errors |
| Automated tests (`pytest -v`) | 24 / 24 passed (12.93s) | 0 failures |
| Pydantic Schema Pass Rate | 100.00% (3 / 3) | >= 90.0% |
| Torque & Interval Exact-Match | 100.00% (26 / 26) | >= 90.0% |
| Mandatory Safety-Step Recall | 100.00% (18 / 18) | >= 90.0% |
| Page-Citation Faithfulness (verbatim) | 100.00% (72 / 72) | >= 90.0% |
| BOM SKU Recall | 100.00% (16 / 16) | Informational |
| Parse + Extract Latency (`p50` / `p95`) | 575.61 ms / 601.34 ms | CPU-only |

## Honest limitations

- **Synthetic benchmark scope:** Eval scores above measure extraction against the 3 clean synthetic PDFs generated by `scripts/generate_seed_manuals.py` in deterministic mode — they do **not** represent accuracy on noisy scanned OEM manuals or arbitrary real-world plant PDFs.
- **Deterministic default vs. live LLM:** Without `GEMINI_API_KEY` or `OPENAI_API_KEY`, extraction uses structured table/regex rules and has lower semantic generalization on unstructured prose PDFs.
- **No OCR / scanned image pipeline in default bundle:** Running without the optional `[docling]` extra falls back to `pdfplumber`/`pypdf`, which only extracts embedded text.
- **Stateless read-only demo:** No authentication, persistent database, or write actions; uploaded PDFs are processed in memory and restricted to `<= 8 MB`.

## License

[MIT](LICENSE) — synthetic demonstration data only; zero confidential or employer-owned content.
