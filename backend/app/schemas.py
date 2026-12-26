"""Strict Pydantic v2 schemas for MaintSpec AI structured extraction.

Every extracted engineering record enforces page-level citation provenance
(``source_page >= 1`` and non-empty verbatim ``source_quote``), normalized
engineering units, uppercase SKU formatting, and cross-field page bounds
validation.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TORQUE_UNIT_MAP: dict[str, Literal["Nm", "ft-lb", "in-lb"]] = {
    "nm": "Nm",
    "n·m": "Nm",
    "n-m": "Nm",
    "n m": "Nm",
    "n.m": "Nm",
    "newton-meter": "Nm",
    "newton-meters": "Nm",
    "ft-lb": "ft-lb",
    "ft-lbs": "ft-lb",
    "ft·lb": "ft-lb",
    "lbf-ft": "ft-lb",
    "lb-ft": "ft-lb",
    "in-lb": "in-lb",
    "in-lbs": "in-lb",
    "in·lb": "in-lb",
    "lbf-in": "in-lb",
    "lb-in": "in-lb",
}

INTERVAL_UNIT_MAP: dict[str, Literal["hours", "days", "weeks", "months", "years", "cycles"]] = {
    "h": "hours",
    "hr": "hours",
    "hrs": "hours",
    "hour": "hours",
    "hours": "hours",
    "d": "days",
    "day": "days",
    "days": "days",
    "wk": "weeks",
    "wks": "weeks",
    "week": "weeks",
    "weeks": "weeks",
    "mo": "months",
    "mos": "months",
    "month": "months",
    "months": "months",
    "yr": "years",
    "yrs": "years",
    "year": "years",
    "years": "years",
    "cycle": "cycles",
    "cycles": "cycles",
}

SKU_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9\-/_.]{2,31}$")

CriticalityLevel = Literal["CRITICAL", "HIGH", "MEDIUM", "STANDARD"]
ExtractionMode = Literal["llm_gemini", "llm_openai", "deterministic"]


def _clean_text(value: str) -> str:
    cleaned = re.sub(r"\s+", " ", value).strip()
    if not cleaned:
        raise ValueError("Field must not be empty or whitespace-only.")
    return cleaned


class PageCitation(BaseModel):
    """Deduplicated page-level provenance citation record."""

    model_config = ConfigDict(extra="forbid")

    field_group: str = Field(..., min_length=1, description="Schema section (e.g. loto_steps, torque_specs).")
    item_label: str = Field(..., min_length=1, description="Short identifier of the cited engineering item.")
    source_page: int = Field(..., ge=1, description="1-indexed PDF page containing the source evidence.")
    source_quote: str = Field(..., min_length=3, max_length=400, description="Verbatim quote from source_page.")

    @field_validator("field_group", "item_label", "source_quote")
    @classmethod
    def _validate_non_empty(cls, value: str) -> str:
        return _clean_text(value)


class SafetyLotoStep(BaseModel):
    """Mandatory NR-12 / OSHA 1910.147 Lockout-Tagout safety verification step."""

    model_config = ConfigDict(extra="forbid")

    step_number: int = Field(..., ge=1, description="Sequential execution order.")
    action: str = Field(..., min_length=5, description="Required isolation or verification action.")
    energy_source: str = Field(..., min_length=2, description="Hazard/energy form isolated.")
    required_ppe: str = Field(..., min_length=2, description="Mandatory personal protective equipment.")
    verification_method: str = Field(..., min_length=3, description="Zero-energy confirmation check.")
    mandatory: bool = Field(default=True, description="True if required before servicing.")
    source_page: int = Field(..., ge=1)
    source_quote: str = Field(..., min_length=3, max_length=400)

    @field_validator("action", "energy_source", "required_ppe", "verification_method", "source_quote")
    @classmethod
    def _strip_and_check(cls, value: str) -> str:
        return _clean_text(value)


class TorqueSpec(BaseModel):
    """Calibrated fastener tightening torque specification."""

    model_config = ConfigDict(extra="forbid")

    component: str = Field(..., min_length=2)
    fastener: str = Field(..., min_length=2)
    torque_value: float = Field(..., gt=0, le=50000)
    unit: Literal["Nm", "ft-lb", "in-lb"] = "Nm"
    notes: str = Field(default="")
    source_page: int = Field(..., ge=1)
    source_quote: str = Field(..., min_length=3, max_length=400)

    @field_validator("component", "fastener", "source_quote")
    @classmethod
    def _strip_required(cls, value: str) -> str:
        return _clean_text(value)

    @field_validator("notes")
    @classmethod
    def _strip_optional(cls, value: str) -> str:
        return re.sub(r"\s+", " ", value).strip()

    @field_validator("unit", mode="before")
    @classmethod
    def _normalize_unit(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("Torque unit must be a string.")
        normalized = re.sub(r"\s+", " ", value).strip().lower()
        if normalized not in TORQUE_UNIT_MAP:
            raise ValueError(f"Unsupported torque unit '{value}'. Expected one of Nm, ft-lb, in-lb.")
        return TORQUE_UNIT_MAP[normalized]


class MaintenanceInterval(BaseModel):
    """Scheduled preventive maintenance task and recurrence interval."""

    model_config = ConfigDict(extra="forbid")

    task: str = Field(..., min_length=4)
    component: str = Field(..., min_length=2)
    interval_value: float = Field(..., gt=0, le=1_000_000)
    interval_unit: Literal["hours", "days", "weeks", "months", "years", "cycles"]
    priority: CriticalityLevel = "MEDIUM"
    source_page: int = Field(..., ge=1)
    source_quote: str = Field(..., min_length=3, max_length=400)

    @field_validator("task", "component", "source_quote")
    @classmethod
    def _strip_required(cls, value: str) -> str:
        return _clean_text(value)

    @field_validator("interval_unit", mode="before")
    @classmethod
    def _normalize_interval_unit(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("Interval unit must be a string.")
        normalized = value.strip().lower()
        if normalized not in INTERVAL_UNIT_MAP:
            raise ValueError(
                f"Unsupported interval unit '{value}'. Expected hours, days, weeks, months, years, or cycles."
            )
        return INTERVAL_UNIT_MAP[normalized]

    @field_validator("priority", mode="before")
    @classmethod
    def _normalize_priority(cls, value: str) -> str:
        if not isinstance(value, str):
            return "MEDIUM"
        upper = value.strip().upper()
        if upper in {"CRITICAL", "HIGH", "MEDIUM", "STANDARD"}:
            return upper
        return "MEDIUM"


class SparePartItem(BaseModel):
    """Bill of Materials (BOM) spare part record."""

    model_config = ConfigDict(extra="forbid")

    part_code: str = Field(..., description="Uppercase SKU / OEM part code.")
    description: str = Field(..., min_length=3)
    quantity: int = Field(..., ge=1, le=10000)
    unit: str = Field(default="EA", min_length=1, max_length=16)
    criticality: CriticalityLevel = "STANDARD"
    source_page: int = Field(..., ge=1)
    source_quote: str = Field(..., min_length=3, max_length=400)

    @field_validator("part_code", mode="before")
    @classmethod
    def _normalize_sku(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("part_code must be a string.")
        cleaned = re.sub(r"\s+", "", value).upper()
        if not SKU_PATTERN.match(cleaned):
            raise ValueError(f"Invalid SKU format '{value}'. Expected uppercase alphanumeric code (3-32 chars).")
        return cleaned

    @field_validator("description", "unit", "source_quote")
    @classmethod
    def _strip_required(cls, value: str) -> str:
        return _clean_text(value)

    @field_validator("criticality", mode="before")
    @classmethod
    def _normalize_criticality(cls, value: str) -> str:
        if not isinstance(value, str):
            return "STANDARD"
        upper = value.strip().upper()
        if upper in {"CRITICAL", "HIGH", "MEDIUM", "STANDARD"}:
            return upper
        return "STANDARD"


class TroubleshootingRule(BaseModel):
    """Diagnostic symptom-cause-remedy matrix rule."""

    model_config = ConfigDict(extra="forbid")

    fault_code: str = Field(..., min_length=2, max_length=24)
    symptom: str = Field(..., min_length=4)
    probable_cause: str = Field(..., min_length=4)
    corrective_action: str = Field(..., min_length=4)
    source_page: int = Field(..., ge=1)
    source_quote: str = Field(..., min_length=3, max_length=400)

    @field_validator("fault_code", mode="before")
    @classmethod
    def _normalize_fault_code(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("fault_code must be a string.")
        return re.sub(r"\s+", "", value).upper()

    @field_validator("symptom", "probable_cause", "corrective_action", "source_quote")
    @classmethod
    def _strip_required(cls, value: str) -> str:
        return _clean_text(value)


class MaintenanceSpec(BaseModel):
    """Complete typed engineering specification extracted from an industrial manual."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(..., min_length=2, max_length=64)
    title: str = Field(..., min_length=3, max_length=240)
    equipment_model: str = Field(..., min_length=2, max_length=120)
    revision: str = Field(default="REV 1.0", max_length=32)
    applicable_standards: list[str] = Field(default_factory=list)
    summary: str = Field(default="")
    source_filename: str = Field(..., min_length=1)
    page_count: int = Field(..., ge=1)
    loto_steps: list[SafetyLotoStep] = Field(default_factory=list)
    torque_specs: list[TorqueSpec] = Field(default_factory=list)
    maintenance_intervals: list[MaintenanceInterval] = Field(default_factory=list)
    spare_parts_bom: list[SparePartItem] = Field(default_factory=list)
    troubleshooting_rules: list[TroubleshootingRule] = Field(default_factory=list)
    citations: list[PageCitation] = Field(default_factory=list)

    @field_validator("document_id", "title", "equipment_model", "revision", "source_filename")
    @classmethod
    def _strip_header(cls, value: str) -> str:
        return _clean_text(value)

    @model_validator(mode="after")
    def _validate_page_bounds_and_build_citations(self) -> MaintenanceSpec:
        groups: list[tuple[str, list[tuple[str, int, str]]]] = [
            ("loto_steps", [(f"Step {s.step_number}", s.source_page, s.source_quote) for s in self.loto_steps]),
            ("torque_specs", [(t.component, t.source_page, t.source_quote) for t in self.torque_specs]),
            (
                "maintenance_intervals",
                [(f"{m.component} ({int(m.interval_value) if m.interval_value.is_integer() else m.interval_value} {m.interval_unit})", m.source_page, m.source_quote) for m in self.maintenance_intervals],
            ),
            ("spare_parts_bom", [(b.part_code, b.source_page, b.source_quote) for b in self.spare_parts_bom]),
            (
                "troubleshooting_rules",
                [(r.fault_code, r.source_page, r.source_quote) for r in self.troubleshooting_rules],
            ),
        ]

        built_citations: list[PageCitation] = []
        seen: set[tuple[str, str, int]] = set()
        for group_name, entries in groups:
            for label, page_no, quote in entries:
                if page_no > self.page_count:
                    raise ValueError(
                        f"Citation page {page_no} for {group_name}:{label} exceeds document page_count ({self.page_count})."
                    )
                key = (group_name, label, page_no)
                if key not in seen:
                    seen.add(key)
                    built_citations.append(
                        PageCitation(
                            field_group=group_name,
                            item_label=label,
                            source_page=page_no,
                            source_quote=quote,
                        )
                    )

        for existing in self.citations:
            if existing.source_page > self.page_count:
                raise ValueError(
                    f"Existing citation page {existing.source_page} exceeds document page_count ({self.page_count})."
                )

        if not self.citations and built_citations:
            self.citations = built_citations
        elif built_citations:
            # Ensure citations mirror every validated item consistently
            self.citations = built_citations
        return self


class ExtractionTelemetry(BaseModel):
    """Per-request execution telemetry surfaced to the UI and API callers."""

    execution_mode: ExtractionMode
    parser_backend: str
    model_name: str | None = None
    parse_ms: float = Field(..., ge=0)
    extract_ms: float = Field(..., ge=0)
    total_ms: float = Field(..., ge=0)
    p50_ms: float = Field(..., ge=0)
    p95_ms: float = Field(..., ge=0)
    schema_valid: bool = True
    retries_used: int = Field(default=0, ge=0)
    citation_count: int = Field(default=0, ge=0)
    warning: str | None = None


class ExtractionResponse(BaseModel):
    """Top-level response envelope returned by ``/api/extract`` endpoints."""

    spec: MaintenanceSpec
    telemetry: ExtractionTelemetry


class SampleManualInfo(BaseModel):
    """Metadata descriptor for a seeded synthetic industrial manual."""

    manual_id: str
    filename: str
    document_id: str
    title: str
    equipment_model: str
    revision: str
    applicable_standards: list[str]
    page_count: int
    file_size_bytes: int


class WorkOrderExportRequest(BaseModel):
    """Payload accepted by ``POST /api/export-pdf``."""

    spec: MaintenanceSpec
    lang: Literal["en", "pt-BR"] = "en"
    checked_steps: list[int] = Field(default_factory=list)
    technician_name: str = Field(default="", max_length=120)
    work_order_ref: str = Field(default="", max_length=64)
