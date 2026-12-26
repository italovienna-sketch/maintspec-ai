"""Unit tests for strict Pydantic v2 MaintenanceSpec schemas and validators."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.app.schemas import (
    MaintenanceInterval,
    MaintenanceSpec,
    SafetyLotoStep,
    SparePartItem,
    TorqueSpec,
    TroubleshootingRule,
)


def test_torque_unit_normalization() -> None:
    t1 = TorqueSpec(
        component="Cover Bolts",
        fastener="M12",
        torque_value=68,
        unit="N·m",  # type: ignore[arg-type]
        source_page=2,
        source_quote="Cover Bolts M12 68 Nm",
    )
    assert t1.unit == "Nm"

    t2 = TorqueSpec(
        component="Flange Bolts",
        fastener="M10",
        torque_value=25,
        unit="lbf-ft",  # type: ignore[arg-type]
        source_page=2,
        source_quote="Flange Bolts M10 25 ft-lb",
    )
    assert t2.unit == "ft-lb"


def test_torque_rejects_invalid_unit_and_non_positive_value() -> None:
    with pytest.raises(ValidationError):
        TorqueSpec(
            component="Bolt",
            fastener="M8",
            torque_value=10,
            unit="bar",  # type: ignore[arg-type]
            source_page=1,
            source_quote="Bolt M8 10 bar",
        )
    with pytest.raises(ValidationError):
        TorqueSpec(
            component="Bolt",
            fastener="M8",
            torque_value=0,
            unit="Nm",
            source_page=1,
            source_quote="Bolt M8 0 Nm",
        )


def test_sku_normalization_and_validation() -> None:
    item = SparePartItem(
        part_code=" cp400-seal-sic ",
        description="Mechanical seal cartridge",
        quantity=1,
        unit="EA",
        criticality="critical",  # type: ignore[arg-type]
        source_page=3,
        source_quote="CP400-SEAL-SIC Cartridge mechanical seal",
    )
    assert item.part_code == "CP400-SEAL-SIC"
    assert item.criticality == "CRITICAL"

    with pytest.raises(ValidationError):
        SparePartItem(
            part_code="x!",
            description="Invalid SKU",
            quantity=1,
            source_page=3,
            source_quote="x! invalid",
        )


def test_maintenance_interval_unit_normalization() -> None:
    interval = MaintenanceInterval(
        task="Inspect bearing oil level",
        component="Bearing Housing",
        interval_value=2000,
        interval_unit="hrs",  # type: ignore[arg-type]
        priority="HIGH",
        source_page=2,
        source_quote="Inspect bearing oil level 2000 hours",
    )
    assert interval.interval_unit == "hours"


def test_source_page_bound_enforced_and_citations_built() -> None:
    step = SafetyLotoStep(
        step_number=1,
        action="Lock out main disconnect switch MCC-P400.",
        energy_source="Electrical",
        required_ppe="Arc gloves",
        verification_method="0 V check",
        source_page=1,
        source_quote="Lock out main disconnect switch MCC-P400",
    )
    rule = TroubleshootingRule(
        fault_code="flt-01",
        symptom="Excessive seal weeping",
        probable_cause="Worn faces",
        corrective_action="Replace seal kit",
        source_page=2,
        source_quote="FLT-01 Excessive seal weeping",
    )
    spec = MaintenanceSpec(
        document_id="TEST-01",
        title="Test Manual",
        equipment_model="Test Pump",
        source_filename="test.pdf",
        page_count=2,
        loto_steps=[step],
        troubleshooting_rules=[rule],
    )
    assert len(spec.citations) == 2
    assert spec.troubleshooting_rules[0].fault_code == "FLT-01"

    with pytest.raises(ValidationError, match="exceeds document page_count"):
        MaintenanceSpec(
            document_id="TEST-02",
            title="Test Manual",
            equipment_model="Test Pump",
            source_filename="test.pdf",
            page_count=1,
            loto_steps=[step],
            troubleshooting_rules=[rule],
        )


def test_empty_source_quote_rejected() -> None:
    with pytest.raises(ValidationError):
        SafetyLotoStep(
            step_number=1,
            action="Isolate power supply immediately.",
            energy_source="Electrical",
            required_ppe="Gloves",
            verification_method="Zero volts",
            source_page=1,
            source_quote="   ",
        )
