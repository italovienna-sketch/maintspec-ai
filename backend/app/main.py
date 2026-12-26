"""FastAPI entrypoint serving REST API, mounted FastMCP Streamable HTTP (/mcp), and static SPA."""

from __future__ import annotations

import json
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from backend.app.extractor import (
    MaintenanceExtractor,
    get_telemetry_tracker,
    resolve_execution_mode,
)
from backend.app.mcp_server import (
    REPO_ROOT,
    list_sample_manual_infos,
    mcp,
    resolve_sample_manual_path,
)
from backend.app.parser import get_document_parser
from backend.app.pdf_export import generate_work_order_pdf
from backend.app.schemas import (
    ExtractionResponse,
    SampleManualInfo,
    WorkOrderExportRequest,
)

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(8 * 1024 * 1024)))
ALLOWED_PDF_MIME = {
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",
}
EVAL_REPORT_PATH = REPO_ROOT / "evals" / "report.json"
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"

# Mount FastMCP Streamable HTTP app cleanly with stateless_http=True for Cloud Run scaling
mcp_app = mcp.http_app(path="/", stateless_http=True, transport="streamable-http")

_extractor = MaintenanceExtractor()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize MCP lifespan alongside FastAPI startup."""
    async with mcp_app.lifespan(app):
        mode, model_name = resolve_execution_mode()
        logger.info(
            "MaintSpec AI ready | mode=%s | model=%s | parser_pref=%s",
            mode,
            model_name or "offline-deterministic",
            os.getenv("MAINT_PARSER_BACKEND", "auto"),
        )
        yield


app = FastAPI(
    title="MaintSpec AI",
    version="1.0.0",
    description="Industrial Technical Manual & SOP Document AI Engine + Read-Only MCP Server.",
    lifespan=lifespan,
)

class _McpPathRewriteMiddleware:
    """Rewrite exact ``/mcp`` requests to ``/mcp/`` to avoid 307 redirects on POST."""

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") == "http" and scope.get("path") == "/mcp":
            scope = dict(scope)
            scope["path"] = "/mcp/"
            if scope.get("raw_path") == b"/mcp":
                scope["raw_path"] = b"/mcp/"
        await self.app(scope, receive, send)


app.add_middleware(_McpPathRewriteMiddleware)

cors_origins_env = os.getenv("CORS_ORIGINS", "*").strip()
cors_origins = ["*"] if cors_origins_env == "*" else [o.strip() for o in cors_origins_env.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


def _read_eval_report() -> dict[str, Any] | None:
    if not EVAL_REPORT_PATH.is_file():
        return None
    try:
        return json.loads(EVAL_REPORT_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


async def _read_upload_bounded(upload: UploadFile, max_bytes: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    chunk_size = 64 * 1024
    while True:
        chunk = await upload.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded file exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, Any]:
    """Liveness and readiness health probe."""
    mode, model_name = resolve_execution_mode()
    return {
        "status": "ok",
        "service": "maintspec-ai",
        "version": "1.0.0",
        "execution_mode": mode,
        "model_name": model_name,
        "mcp_endpoint": "/mcp",
        "max_upload_bytes": MAX_UPLOAD_BYTES,
    }


@app.get("/api/samples", response_model=list[SampleManualInfo], tags=["manuals"])
def get_samples() -> list[SampleManualInfo]:
    """Return metadata for the 3 pre-seeded synthetic industrial manuals."""
    return list_sample_manual_infos()


@app.get("/api/samples/{manual_id}/pdf", tags=["manuals"])
def download_sample_pdf(manual_id: str) -> FileResponse:
    """Serve the raw PDF bytes of a seeded synthetic manual."""
    try:
        pdf_path = resolve_sample_manual_path(manual_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=pdf_path.name,
    )


@app.post("/api/extract/sample/{manual_id}", response_model=ExtractionResponse, tags=["extraction"])
def extract_sample_manual(manual_id: str) -> ExtractionResponse:
    """Parse and extract a seeded sample manual by ID."""
    try:
        pdf_path = resolve_sample_manual_path(manual_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    parser = get_document_parser()
    parsed = parser.parse_file(pdf_path)
    return _extractor.extract(parsed)


@app.post("/api/extract", response_model=ExtractionResponse, tags=["extraction"])
async def extract_manual(
    file: Annotated[UploadFile | None, File()] = None,
    manual_id: Annotated[str | None, Form()] = None,
) -> ExtractionResponse:
    """Extract structured ``MaintenanceSpec`` from an uploaded PDF or sample manual ID."""
    if file is not None and file.filename:
        filename = Path(file.filename).name
        if not filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=415,
                detail="Only PDF files (.pdf) are supported.",
            )
        if file.content_type and file.content_type.lower() not in ALLOWED_PDF_MIME:
            raise HTTPException(
                status_code=415,
                detail=f"Unsupported media type '{file.content_type}'. Expected application/pdf.",
            )
        raw_bytes = await _read_upload_bounded(file, MAX_UPLOAD_BYTES)
        if not raw_bytes.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file: missing '%PDF-' magic header bytes.",
            )
        parser = get_document_parser()
        try:
            parsed = parser.parse_bytes(raw_bytes, source_name=filename)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=422,
                detail=f"Failed to parse uploaded PDF: {exc}",
            ) from exc
        return _extractor.extract(parsed)

    if manual_id:
        return extract_sample_manual(manual_id)

    raise HTTPException(
        status_code=400,
        detail="Provide either a PDF 'file' upload or a 'manual_id' form field.",
    )


@app.post("/api/export-pdf", tags=["export"])
def export_work_order_pdf(payload: WorkOrderExportRequest) -> Response:
    """Generate a printable industrial Work Order & NR-12/LOTO Inspection PDF."""
    pdf_bytes = generate_work_order_pdf(
        spec=payload.spec,
        lang=payload.lang,
        checked_steps=payload.checked_steps,
        technician_name=payload.technician_name,
        work_order_ref=payload.work_order_ref,
    )
    safe_doc = "".join(c if c.isalnum() or c in "-_" else "_" for c in payload.spec.document_id)
    filename = f"WorkOrder_{safe_doc}_{payload.lang}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/telemetry", tags=["system"])
def get_telemetry() -> dict[str, Any]:
    """Return live execution mode, rolling p50/p95 latencies, and latest eval report summary."""
    mode, model_name = resolve_execution_mode()
    tracker_stats = get_telemetry_tracker().snapshot()
    eval_report = _read_eval_report()
    return {
        "execution_mode": mode,
        "model_name": model_name,
        "parser_preference": os.getenv("MAINT_PARSER_BACKEND", "auto"),
        "latency": tracker_stats,
        "eval_summary": eval_report,
    }


# Mount FastMCP Streamable HTTP endpoint at /mcp
app.mount("/mcp", mcp_app)


# Serve built Vite static frontend if present
if FRONTEND_DIST.is_dir():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        return FileResponse(FRONTEND_DIST / "index.html")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> Response:
        if full_path.startswith(("api/", "mcp", "health", "docs", "openapi.json")):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        candidate = (FRONTEND_DIST / full_path).resolve()
        try:
            candidate.relative_to(FRONTEND_DIST.resolve())
        except ValueError:
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
else:

    @app.get("/", include_in_schema=False)
    def api_root() -> dict[str, Any]:
        return {
            "service": "MaintSpec AI",
            "status": "ok",
            "note": "Frontend build not found at frontend/dist. API docs at /docs, MCP at /mcp.",
        }
