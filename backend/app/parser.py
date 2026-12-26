"""Singleton PDF document parser with Docling primary path and lightweight fallbacks.

Architectural rule: ``docling.document_converter.DocumentConverter`` is expensive to
initialize (layout/table models). It is instantiated lazily at most once per process
via a double-checked threading lock and reused across all requests.

When ``docling`` is not installed (e.g. lightweight Cloud Run Starter Tier bundles or
minimal CI images) or fails to initialize offline, parsing falls back cleanly to
``pdfplumber`` (table + page text extraction) and then ``pypdf``.
"""

from __future__ import annotations

import io
import logging
import os
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def _normalize_cell(value: Any) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def _table_to_markdown(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    padded = [r + [""] * (width - len(r)) for r in rows]
    header = "| " + " | ".join(padded[0]) + " |"
    separator = "| " + " | ".join("---" for _ in range(width)) + " |"
    body = ["| " + " | ".join(r) + " |" for r in padded[1:]]
    return "\n".join([header, separator, *body])


@dataclass
class ParsedTable:
    """Extracted structured table tied to a 1-indexed PDF page."""

    page_number: int
    rows: list[list[str]]
    markdown: str = ""

    def __post_init__(self) -> None:
        if not self.markdown and self.rows:
            self.markdown = _table_to_markdown(self.rows)

    @property
    def headers(self) -> list[str]:
        return self.rows[0] if self.rows else []

    @property
    def data_rows(self) -> list[list[str]]:
        return self.rows[1:] if len(self.rows) > 1 else []


@dataclass
class ParsedPage:
    """Page-indexed structured representation of a single PDF page."""

    page_number: int
    text: str
    markdown: str = ""
    tables: list[ParsedTable] = field(default_factory=list)

    @property
    def normalized_text(self) -> str:
        return re.sub(r"\s+", " ", self.text).strip()


@dataclass
class ParsedDocument:
    """Complete parsed manual with page-level provenance and backend metadata."""

    source_name: str
    page_count: int
    pages: list[ParsedPage]
    backend_used: str
    parse_ms: float
    full_markdown: str = ""
    warnings: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.full_markdown:
            chunks: list[str] = []
            for p in self.pages:
                chunks.append(f"<!-- Page {p.page_number} -->\n{p.markdown or p.text}")
            self.full_markdown = "\n\n".join(chunks)


class DocumentParser:
    """Thread-safe singleton document parser supporting Docling, pdfplumber, and pypdf."""

    def __init__(self) -> None:
        self._docling_lock = threading.Lock()
        self._docling_converter: Any = None
        self._docling_init_attempted = False
        self._docling_error: str | None = None
        self.docling_init_count = 0

    def _get_or_init_docling(self) -> Any | None:
        """Lazily create and cache a single CPU-only Docling DocumentConverter."""
        preference = os.getenv("MAINT_PARSER_BACKEND", "auto").strip().lower()
        if preference in {"pdfplumber", "pypdf"}:
            return None

        if self._docling_init_attempted:
            return self._docling_converter

        with self._docling_lock:
            if self._docling_init_attempted:
                return self._docling_converter
            self._docling_init_attempted = True
            try:
                from docling.document_converter import DocumentConverter  # type: ignore[import-not-found]

                logger.info("Initializing singleton Docling DocumentConverter (CPU-only)...")
                self._docling_converter = DocumentConverter()
                self.docling_init_count += 1
                logger.info("Singleton Docling DocumentConverter ready.")
            except Exception as exc:  # noqa: BLE001
                self._docling_error = f"{type(exc).__name__}: {exc}"
                logger.info(
                    "Docling unavailable (%s); falling back to lightweight pdfplumber/pypdf parser.",
                    self._docling_error,
                )
                self._docling_converter = None
            return self._docling_converter

    def reset_singleton(self) -> None:
        """Reset cached converter state (intended strictly for unit tests)."""
        with self._docling_lock:
            self._docling_converter = None
            self._docling_init_attempted = False
            self._docling_error = None
            self.docling_init_count = 0

    def parse_file(self, path: str | Path) -> ParsedDocument:
        """Parse a PDF file from disk into page-indexed text and tables."""
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"PDF manual not found: {file_path}")
        raw = file_path.read_bytes()
        return self.parse_bytes(raw, source_name=file_path.name, source_path=file_path)

    def parse_bytes(
        self,
        data: bytes,
        source_name: str = "upload.pdf",
        source_path: Path | None = None,
    ) -> ParsedDocument:
        """Parse PDF bytes using Docling singleton -> pdfplumber -> pypdf."""
        if not data or not data.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF payload: missing '%PDF-' magic header.")

        start = time.perf_counter()
        warnings: list[str] = []
        preference = os.getenv("MAINT_PARSER_BACKEND", "auto").strip().lower()

        if preference not in {"pdfplumber", "pypdf"}:
            converter = self._get_or_init_docling()
            if converter is not None:
                try:
                    pages = self._parse_with_docling(converter, data, source_name, source_path)
                    elapsed_ms = (time.perf_counter() - start) * 1000.0
                    return ParsedDocument(
                        source_name=source_name,
                        page_count=max(len(pages), 1),
                        pages=pages,
                        backend_used="docling",
                        parse_ms=round(elapsed_ms, 2),
                        warnings=warnings,
                    )
                except Exception as exc:  # noqa: BLE001
                    msg = f"Docling runtime error ({type(exc).__name__}: {exc}); fell back to pdfplumber."
                    logger.warning(msg)
                    warnings.append(msg)
            elif self._docling_error:
                warnings.append(f"Docling not loaded ({self._docling_error}); using fallback parser.")

        if preference != "pypdf":
            try:
                pages = self._parse_with_pdfplumber(data)
                elapsed_ms = (time.perf_counter() - start) * 1000.0
                return ParsedDocument(
                    source_name=source_name,
                    page_count=max(len(pages), 1),
                    pages=pages,
                    backend_used="pdfplumber",
                    parse_ms=round(elapsed_ms, 2),
                    warnings=warnings,
                )
            except Exception as exc:  # noqa: BLE001
                msg = f"pdfplumber error ({type(exc).__name__}: {exc}); fell back to pypdf."
                logger.warning(msg)
                warnings.append(msg)

        pages = self._parse_with_pypdf(data)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return ParsedDocument(
            source_name=source_name,
            page_count=max(len(pages), 1),
            pages=pages,
            backend_used="pypdf",
            parse_ms=round(elapsed_ms, 2),
            warnings=warnings,
        )

    def _parse_with_docling(
        self,
        converter: Any,
        data: bytes,
        source_name: str,
        source_path: Path | None,
    ) -> list[ParsedPage]:
        import tempfile

        if source_path is not None and source_path.exists():
            result = converter.convert(str(source_path))
        else:
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=True) as tmp:
                tmp.write(data)
                tmp.flush()
                result = converter.convert(tmp.name)

        doc = result.document
        page_texts: dict[int, list[str]] = {}
        page_tables: dict[int, list[ParsedTable]] = {}

        if hasattr(doc, "texts"):
            for item in doc.texts:
                prov = getattr(item, "prov", None) or []
                page_no = int(getattr(prov[0], "page_no", 1)) if prov else 1
                txt = _normalize_cell(getattr(item, "text", ""))
                if txt:
                    page_texts.setdefault(page_no, []).append(txt)

        if hasattr(doc, "tables"):
            for tbl in doc.tables:
                prov = getattr(tbl, "prov", None) or []
                page_no = int(getattr(prov[0], "page_no", 1)) if prov else 1
                rows: list[list[str]] = []
                if hasattr(tbl, "export_to_dataframe"):
                    df = tbl.export_to_dataframe()
                    headers = [_normalize_cell(c) for c in df.columns.tolist()]
                    rows.append(headers)
                    for row in df.values.tolist():
                        rows.append([_normalize_cell(c) for c in row])
                if rows:
                    page_tables.setdefault(page_no, []).append(ParsedTable(page_number=page_no, rows=rows))

        all_pages = sorted(set(page_texts.keys()) | set(page_tables.keys()))
        if not all_pages:
            md = doc.export_to_markdown() if hasattr(doc, "export_to_markdown") else ""
            return [ParsedPage(page_number=1, text=md, markdown=md, tables=[])]

        parsed_pages: list[ParsedPage] = []
        for page_no in range(1, max(all_pages) + 1):
            t_lines = page_texts.get(page_no, [])
            tbls = page_tables.get(page_no, [])
            combined_text = "\n".join(t_lines)
            md_parts = list(t_lines)
            for t in tbls:
                md_parts.append(t.markdown)
            parsed_pages.append(
                ParsedPage(
                    page_number=page_no,
                    text=combined_text,
                    markdown="\n\n".join(md_parts),
                    tables=tbls,
                )
            )
        return parsed_pages

    def _parse_with_pdfplumber(self, data: bytes) -> list[ParsedPage]:
        import pdfplumber

        pages: list[ParsedPage] = []
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for idx, page in enumerate(pdf.pages, start=1):
                raw_text = page.extract_text() or ""
                raw_tables = page.extract_tables() or []
                parsed_tables: list[ParsedTable] = []
                for tbl in raw_tables:
                    cleaned_rows: list[list[str]] = []
                    for row in tbl or []:
                        if not row:
                            continue
                        norm_row = [_normalize_cell(cell) for cell in row]
                        if any(norm_row):
                            cleaned_rows.append(norm_row)
                    if cleaned_rows:
                        parsed_tables.append(ParsedTable(page_number=idx, rows=cleaned_rows))

                md_parts = [raw_text.strip()] if raw_text.strip() else []
                for pt in parsed_tables:
                    md_parts.append(pt.markdown)
                pages.append(
                    ParsedPage(
                        page_number=idx,
                        text=raw_text.strip(),
                        markdown="\n\n".join(md_parts),
                        tables=parsed_tables,
                    )
                )
        if not pages:
            raise ValueError("PDF contains zero readable pages.")
        return pages

    def _parse_with_pypdf(self, data: bytes) -> list[ParsedPage]:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        pages: list[ParsedPage] = []
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            pages.append(ParsedPage(page_number=idx, text=text, markdown=text, tables=[]))
        if not pages:
            raise ValueError("PDF contains zero readable pages.")
        return pages


_PARSER_SINGLETON: DocumentParser | None = None
_PARSER_SINGLETON_LOCK = threading.Lock()


def get_document_parser() -> DocumentParser:
    """Return the process-wide singleton ``DocumentParser`` instance."""
    global _PARSER_SINGLETON
    if _PARSER_SINGLETON is None:
        with _PARSER_SINGLETON_LOCK:
            if _PARSER_SINGLETON is None:
                _PARSER_SINGLETON = DocumentParser()
    return _PARSER_SINGLETON
