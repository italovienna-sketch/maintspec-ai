# MaintSpec AI

**100% CPU, cloud-native Document AI engine and read-only FastMCP server that turns unstructured industrial maintenance manuals & SOP PDFs into schema-validated engineering specs, checkable NR-12/LOTO safety checklists, spare-parts BOMs, and printable Work Order PDFs — with page-level citation provenance.**

> **Live Demo:** <https://maintspec-ai-7e7bh2xyoa-wl.a.run.app> (Google Cloud Run, `us-west2`)
> **Repository:** <https://github.com/italovienna-sketch/maintspec-ai>
> **CI:** [MaintSpec AI CI](https://github.com/italovienna-sketch/maintspec-ai/actions/workflows/ci.yml)

---

## Architecture

```mermaid
flowchart LR
    A["PDF Upload (<=8 MB)\nor 3 Synthetic Seed Manuals"] --> B["Singleton DocumentParser\n(Docling CPU -> pdfplumber -> pypdf)"]
    B --> C["MaintenanceExtractor\n(Live LLM: Instructor + google-genai/OpenAI\nFallback: Deterministic Table/Regex Engine)"]
    C --> D["Strict Pydantic v2 Validation\n(Unit norm, SKU regex, page bounds,\nverbatim source_quote provenance)"]
    D --> E["FastAPI REST API\n/api/extract · /api/samples\n/api/telemetry · /api/export-pdf"]
    D --> F["FastMCP Server (/mcp)\nStreamable HTTP · 5 Read-Only Tools"]
    E --> G["Swiss-Industrial React SPA\nBilingual EN / PT-BR · Light / Obsidian"]
    E --> H["Work Order PDF Export\nReportLab NR-12 / LOTO Sheet"]
    D --> I["Automated Eval Gate\nevals/run_evals.py (>= 90% CI Gate)"]
```

### Core Architectural Patterns
- **Singleton `Docling` Converter (`backend/app/parser.py`)**: Initializes `docling.document_converter.DocumentConverter` lazily once per process via a double-checked threading lock (`MAINT_PARSER_BACKEND=auto`). When `docling` is absent (lightweight Cloud Run bundles or minimal CI) or offline model download is restricted, parsing degrades cleanly to `pdfplumber` (table + page text) and then `pypdf` with explicit structured logging.
- **Typed `Instructor` Extraction + Deterministic Offline Fallback (`backend/app/extractor.py`)**:
  - **Live LLM Mode**: When `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) is configured, uses the unified `google-genai` SDK (`gemini-helium` default) wrapped with `instructor` (`Mode.GENAI_STRUCTURED_OUTPUTS`) and validation retries. Supports `OPENAI_API_KEY` as secondary live provider.
  - **Deterministic Mode (Default)**: When no API key is present — or if an upstream LLM call errors — executes a table/section/regex extractor over parsed pages so every demo button, REST route, MCP tool, and CI check runs reliably at zero API cost.
- **Strict Pydantic v2 Citation Provenance (`backend/app/schemas.py`)**: Every `SafetyLotoStep`, `TorqueSpec`, `MaintenanceInterval`, `SparePartItem`, and `TroubleshootingRule` enforces `source_page >= 1`, `source_page <= page_count`, and a non-empty verbatim `source_quote` extracted from that exact page.
- **Read-Only `FastMCP` Server (`backend/app/mcp_server.py`)**: Mounted inside FastAPI at `/mcp` using Streamable HTTP (`stateless_http=True` for Cloud Run scaling). Exposes 5 strictly read-only, idempotent tools with path-traversal sandboxing restricted to `data/sample_manuals/`.
- **Zero NDA / Confidential Data (`scripts/generate_seed_manuals.py`)**: Deterministically generates 3 synthetic 4-page industrial PDFs at build time:
  1. `centrifugal_pump_sop.pdf` (`SOP-CP400-REV4`) — *Model CP-400 Stainless Steel Centrifugal Pump: Mechanical Seal Replacement & Alignment SOP*
  2. `mixproof_valve_maintenance.pdf` (`PM-MV33-REV2`) — *Series MV-33 Sanitary Pneumatic Mixproof Valve: Preventive Maintenance & Torque Schedule*
  3. `nr12_loto_procedure.pdf` (`LOTO-PKG09-REV5`) — *Industrial Packaging Line — NR-12 & LOTO Zero-Energy Verification Procedure*

---

## Measured Benchmarks (Verified in This Run)

All values below are reproduced verbatim from `pytest -v` and [`evals/report.json`](evals/report.json) executed in **deterministic / `pdfplumber` CPU-only mode** across all 3 synthetic 4-page manuals.

| Metric | Measured Result | Gate / Target |
| :--- | :--- | :--- |
| Automated Test Suite (`pytest -v`) | **24 / 24 passed (0 failures)** | 0 failures |
| Backend Lint (`ruff check`) | **All checks passed** | 0 errors |
| Pydantic Schema Pass Rate | **100.00% (3 / 3)** | `>= 90.0%` |
| Torque & Interval Exact-Match | **100.00% (26 / 26)** | `>= 90.0%` |
| Mandatory Safety-Step Recall | **100.00% (18 / 18)** | `>= 90.0%` |
| Page-Citation Faithfulness (verbatim check) | **100.00% (72 / 72)** | `>= 90.0%` |
| Spare Parts BOM SKU Recall | **100.00% (16 / 16)** | Informational |
| End-to-End Parse + Extract Latency (`p50`) | **567.50 ms** | CPU-only |
| End-to-End Parse + Extract Latency (`p95`) | **621.12 ms** | CPU-only |

---

## Engineering Tradeoffs

| Decision | Tradeoff Made | Why |
| :--- | :--- | :--- |
| Singleton Docling converter vs. per-request init | Higher steady-state RAM when Docling extra is enabled | Eliminates multi-second layout/table model cold reload on every HTTP/MCP call. |
| Optional `[docling]` extra + `pdfplumber` fallback | Less layout heuristics on scanned images when running lightweight bundle | Keeps Cloud Run Starter Tier `--no-build` archive well below the 250 MiB limit and guarantees zero GPU / CUDA dependency. |
| Deterministic fallback vs. mandatory LLM key | Less semantic generalization on wildly unstructured prose PDFs without API key | Ensures public portfolio demos, recruiters, and CI pipelines execute deterministically with zero API cost or quota failures; swapping in `GEMINI_API_KEY` upgrades extraction to `instructor` + `google-genai`. |
| Verbatim substring `source_quote` check | Stricter schema & eval validation | Eliminates hallucinated citations — every safety step, torque value, and SKU is traceable to its exact 1-indexed PDF page. |
| Stateless Streamable HTTP MCP (`/mcp`) | No server-side session memory between tool calls | Works cleanly behind single-container Cloud Run autoscaling and zero-state container restarts. |

---

## Quickstart

### 1. Local Development (Python + Vite)

```bash
# Backend setup
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Generate synthetic PDFs, run lint, tests, and eval gate
python scripts/generate_seed_manuals.py
ruff check backend tests evals scripts
pytest -v
python evals/run_evals.py

# Build React frontend (served by FastAPI at /)
cd frontend && npm install && npx tsc --noEmit && npm run build && cd ..

# Run unified FastAPI + FastMCP server on port 8080
uvicorn backend.app.main:app --host 0.0.0.0 --port 8080
```

Enable **Live LLM Mode** (optional — never required):

```bash
export GEMINI_API_KEY="your-key"
export GEMINI_MODEL="gemini-helium"   # uses unified google-genai SDK + instructor
```

### 2. Local Docker (Single Multi-Stage Container)

```bash
docker build -t maintspec-ai:local .
docker run --rm -p 8080:8080 maintspec-ai:local
# Health: http://localhost:8080/health
# UI:     http://localhost:8080/
# MCP:    http://localhost:8080/mcp
```

### 3. Connect `/mcp` to Antigravity, Claude Desktop, or Cursor

Add this server block to your `mcp_config.json` (live Cloud Run deployment shown; swap with `http://localhost:8080/mcp` for local dev):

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

#### Exposed Read-Only MCP Tools
1. `list_sample_manuals()` — Enumerate seeded synthetic manuals.
2. `parse_and_extract_manual(manual_id_or_path)` — Extract full validated `MaintenanceSpec` JSON & telemetry.
3. `get_loto_safety_checklist(manual_id)` — Return mandatory NR-12 / LOTO steps with page citations.
4. `get_spare_parts_bom(manual_id)` — Return SKU codes, quantities, and criticality levels.
5. `query_torque_and_intervals(manual_id, component_query)` — Filter torque specs & preventive intervals by component.

---

## Resumo em Português (PT-BR)

O **MaintSpec AI** é uma plataforma open-source 100% em CPU e *cloud-native* para extração estruturada de manuais técnicos e Procedimentos Operacionais Padrão (POPs) industriais em PDF.

- **Pipeline**: Parser PDF com singleton `Docling` (fallback automático `pdfplumber` / `pypdf`) → Extração tipada com `Instructor` + `Pydantic v2` (modo Live LLM via `google-genai` ou modo **Determinístico Offline** sem necessidade de chave de API).
- **Segurança & Manutenção**: Extrai checklists obrigatórios **NR-12 / LOTO**, tabelas de torque, intervalos de manutenção preventiva, Lista de Peças (BOM) e matriz de diagnóstico de falhas — **todos** os itens com citação literal da página de origem (`source_page` + `source_quote`).
- **Interface & Exportação**: Frontend bilíngue **`EN / PT-BR`** (tema Prancheta `#F8FAF9` / Obsidiana `#0B0F0D`, destaque Esmeralda `#15803D`), com exportação de **Ordem de Serviço em PDF (ReportLab)** em 1 clique.
- **Servidor MCP Somente Leitura**: Endpoint Streamable HTTP em `/mcp` via `FastMCP` com 5 ferramentas de consulta industrial protegidas contra *path traversal*.
- **Qualidade Verificada**: **24/24 testes `pytest`**, `ruff check` limpo e **100%** nas métricas do *eval gate* (`evals/run_evals.py`), tudo sobre 3 manuais sintéticos públicos (zero dados NDA).

---

## License

MIT License — synthetic demonstration data only; zero confidential or employer-owned content.
