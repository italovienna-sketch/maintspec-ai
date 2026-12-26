#!/usr/bin/env python3
"""Deterministic generator for 3 synthetic, non-confidential industrial PDF manuals.

Outputs 4-page structured PDFs into ``data/sample_manuals/`` with bordered
ReportLab tables, explicit section numbering, NR-12 / LOTO checklists, torque
specifications, preventive maintenance intervals, spare parts BOMs, and
diagnostic troubleshooting matrices. Zero real employer or NDA data is used.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO_ROOT / "data" / "sample_manuals"

# Swiss-industrial palette
INK = colors.HexColor("#0F172A")
STEEL = colors.HexColor("#475569")
BORDER = colors.HexColor("#CBD5E1")
SURFACE = colors.HexColor("#F1F5F4")
EMERALD = colors.HexColor("#15803D")
EMERALD_SOFT = colors.HexColor("#ECFDF5")
AMBER_SOFT = colors.HexColor("#FFFBEB")


@dataclass(frozen=True)
class ManualSpecData:
    filename: str
    manual_id: str
    document_id: str
    title: str
    equipment_model: str
    revision: str
    effective_date: str
    applicable_standards: str
    overview_summary: str
    scope_notes: str
    ppe_required: str
    loto_steps: list[tuple[str, str, str, str, str]]
    # (step_no, action, energy_source, ppe, verification_method)
    torque_rows: list[tuple[str, str, str, str, str]]
    # (component, fastener, torque_value, unit, notes)
    interval_rows: list[tuple[str, str, str, str, str]]
    # (task, component, interval_value, interval_unit, priority)
    bom_rows: list[tuple[str, str, str, str, str]]
    # (sku, description, qty, unit, criticality)
    troubleshooting_rows: list[tuple[str, str, str, str]]
    # (fault_code, symptom, probable_cause, corrective_action)


MANUALS: list[ManualSpecData] = [
    ManualSpecData(
        filename="centrifugal_pump_sop.pdf",
        manual_id="centrifugal_pump_sop",
        document_id="SOP-CP400-REV4",
        title="Model CP-400 Stainless Steel Centrifugal Pump: Mechanical Seal Replacement & Alignment SOP",
        equipment_model="Model CP-400 Centrifugal Pump",
        revision="REV 4.0",
        effective_date="2026-01-15",
        applicable_standards="NR-12, OSHA 1910.147, ISO 5199, ANSI/HI 1.4",
        overview_summary=(
            "This Standard Operating Procedure defines the controlled mechanical seal replacement, "
            "shaft runout verification, and laser coupling alignment protocol for the synthetic "
            "Model CP-400 AISI 316L single-stage centrifugal pump (nominal flow 120 m3/h, head 58 m, "
            "18.5 kW 4-pole IE4 drive motor). All tasks require verified zero-energy isolation."
        ),
        scope_notes=(
            "Applies to qualified mechanical maintenance technicians and reliability engineers "
            "performing planned overhaul or corrective seal intervention on CP-400 skid assemblies."
        ),
        ppe_required="Safety glasses with side shields, cut-resistant gloves, steel-toe boots, hearing protection, arc-flash face shield during electrical verification.",
        loto_steps=[
            (
                "1",
                "Notify operations control room, shut down CP-400 motor from local HMI, and confirm impeller coast-down to 0 RPM.",
                "Electrical / Kinetic",
                "Safety glasses, hearing protection",
                "Visual tachometer reading 0 RPM",
            ),
            (
                "2",
                "Open main 480 VAC motor disconnect switch MCC-P400, apply personal red padlock and NR-12 danger tag.",
                "Electrical (480 VAC)",
                "Arc-flash gloves, face shield",
                "Try-start test and voltage meter 0 V L-L/L-G",
            ),
            (
                "3",
                "Close suction and discharge manual isolation valves V-401 and V-402; install mechanical chain lockouts.",
                "Hydraulic / Pressurized Fluid",
                "Chemical goggles, nitrile gloves",
                "Valve stems fully seated and locked",
            ),
            (
                "4",
                "Open casing drain valve V-403 slowly to depressurize volute and route residual process fluid to containment sump.",
                "Pressurized Fluid / Thermal",
                "Face shield, chemical apron",
                "Discharge gauge PG-401 reads 0.0 bar",
            ),
            (
                "5",
                "Verify fluid temperature at casing surface is below 40 C before loosening gland studs or cover bolts.",
                "Thermal",
                "Heat-resistant gloves",
                "Infrared thermometer reading < 40 C",
            ),
            (
                "6",
                "Remove coupling guard and verify absence of stored torsional tension before detaching elastomeric insert.",
                "Mechanical / Stored Energy",
                "Cut-resistant gloves, safety boots",
                "Zero shaft rotation resistance check",
            ),
        ],
        torque_rows=[
            ("Casing Cover Bolts", "M12 x 45 hex (A4-80)", "68", "Nm", "Cross-pattern 3 stages"),
            ("Impeller Retaining Nut", "M16 left-hand locknut", "115", "Nm", "Apply threadlocker blue 243"),
            ("Mechanical Seal Gland Nuts", "M10 stud nuts (316L)", "32", "Nm", "Even 2-pass star tighten"),
            ("Bearing Housing Bolts", "M10 x 35 hex (A4-80)", "45", "Nm", "Verify radial clearance"),
            ("Motor Baseplate Anchor Bolts", "M14 x 60 anchor", "95", "Nm", "Re-check after laser align"),
        ],
        interval_rows=[
            ("Inspect mechanical seal drain line and leakage rate", "Mechanical Seal", "500", "hours", "MEDIUM"),
            ("Verify bearing vibration RMS and oil sight-glass level", "Bearing Housing", "2000", "hours", "HIGH"),
            ("Perform laser shaft alignment and soft-foot check", "Motor Coupling", "4000", "hours", "HIGH"),
            ("Replace deep-groove bearings and mechanical seal assembly", "Pump Rotating Assembly", "8000", "hours", "CRITICAL"),
        ],
        bom_rows=[
            ("CP400-SEAL-SIC", "Cartridge mechanical seal SiC/SiC 45 mm shaft", "1", "EA", "CRITICAL"),
            ("CP400-GSK-PTFE", "Spiral-wound PTFE volute casing cover gasket", "2", "EA", "HIGH"),
            ("CP400-BRG-6308", "Deep-groove ball bearing 6308-2RS C3 clearance", "2", "EA", "CRITICAL"),
            ("CP400-OR-VITON", "FKM/Viton secondary shaft sleeve O-ring kit", "1", "SET", "HIGH"),
            ("CP400-SLV-316L", "Hardened AISI 316L removable shaft sleeve", "1", "EA", "MEDIUM"),
            ("CP400-KEY-A8", "Parallel drive key DIN 6885 Form A 8x7x40 mm", "2", "EA", "STANDARD"),
        ],
        troubleshooting_rows=[
            (
                "FLT-CP01",
                "Continuous process fluid weeping (>5 drops/min) from seal gland",
                "Worn SiC seal faces, damaged Viton O-ring, or dry-run thermal shock",
                "Lock out pump, replace CP400-SEAL-SIC and CP400-OR-VITON, flush seal barrier line",
            ),
            (
                "FLT-CP02",
                "Overall bearing housing vibration exceeds 4.5 mm/s RMS",
                "Angular coupling misalignment or failing 6308-2RS bearing race",
                "Perform laser alignment (<0.05 mm offset); if noise persists replace CP400-BRG-6308",
            ),
            (
                "FLT-CP03",
                "Discharge pressure drops below 75% of nominal design curve",
                "Suction strainer blockage, trapped air pocket, or loose impeller nut",
                "Vent volute via V-403, clean strainer, verify M16 impeller nut torque at 115 Nm",
            ),
            (
                "FLT-CP04",
                "Bearing housing surface temperature rises above 85 C",
                "Excessive lubricant fill, clogged cooling fins, or axial preload",
                "Adjust ISO VG 68 oil level to sight-glass midpoint and inspect bearing housing bolts",
            ),
        ],
    ),
    ManualSpecData(
        filename="mixproof_valve_maintenance.pdf",
        manual_id="mixproof_valve_maintenance",
        document_id="PM-MV33-REV2",
        title="Series MV-33 Sanitary Pneumatic Mixproof Valve: Preventive Maintenance & Torque Schedule",
        equipment_model="Series MV-33 Mixproof Valve",
        revision="REV 2.1",
        effective_date="2026-02-01",
        applicable_standards="EHEDG, 3-A Sanitary, NR-12, ISO 14118",
        overview_summary=(
            "This Preventive Maintenance manual establishes safe actuator depressurization, "
            "elastomer seal kit overhaul, clamp torque schedules, and CIP leakage chamber inspection "
            "for the synthetic Series MV-33 double-seat sanitary pneumatic mixproof valve (DN65, "
            "6.0 bar dry instrument air supply, spring-to-close fail-safe actuator)."
        ),
        scope_notes=(
            "Intended for sanitary process technicians conducting scheduled CIP/SIP shutdown "
            "maintenance in food-grade, beverage, or clean-utility distribution manifolds."
        ),
        ppe_required="Safety glasses, nitrile food-safe gloves, ear plugs, safety shoes, thermal gloves during hot CIP cool-down.",
        loto_steps=[
            (
                "1",
                "Switch valve control top solenoid to local manual isolation and confirm fail-safe closed position in PLC.",
                "Control Logic / Pneumatic",
                "Safety glasses",
                "Closed proximity LED solid green on control top",
            ),
            (
                "2",
                "Isolate 6.0 bar compressed air header valve AV-33 and apply padlock to pneumatic lockout ball valve.",
                "Pneumatic (6.0 bar air)",
                "Hearing protection, safety glasses",
                "Local regulator gauge reads 0.0 bar",
            ),
            (
                "3",
                "Disconnect 24 VDC M12 control cable from top module and install lockout cap on junction port.",
                "Electrical (24 VDC)",
                "Insulated gloves, safety glasses",
                "PLC I/O feedback confirms de-energized state",
            ),
            (
                "4",
                "Close upper and lower manifold product lines, depressurize leakage chamber drain, and verify ambient temperature.",
                "Hydraulic / Thermal (CIP)",
                "Face shield, thermal gloves",
                "Drain discharge empty and body temp < 38 C",
            ),
            (
                "5",
                "Confirm actuator return spring cage remains mechanically captured before unthreading body clamp ring.",
                "Mechanical / Spring Energy",
                "Cut-resistant gloves, steel-toe boots",
                "Visual check of tamper-sealed spring canister",
            ),
        ],
        torque_rows=[
            ("Body Clamp Ring Nut", "M12 wing/hex clamp nut", "54", "Nm", "Lubricate thread lightly"),
            ("Upper Actuator Tie Bolts", "M8 x 110 stainless bolt", "22", "Nm", "Tighten diagonally"),
            ("Valve Stem Coupling Nut", "M10 union nut", "38", "Nm", "Hold stem flats firmly"),
            ("Leakage Chamber Drain Port Plug", "G1/4 BSPP sanitary plug", "18", "Nm", "Seat new O-ring first"),
            ("Control Top Mounting Screws", "M6 x 20 socket cap", "9", "Nm", "Do not over-compress seal"),
        ],
        interval_rows=[
            ("Verify leakage chamber drain flow and air purge response", "Leakage Chamber", "720", "hours", "HIGH"),
            ("Replace radial seat rings and balancer elastomer seals", "Valve Plug Seats", "3000", "hours", "CRITICAL"),
            ("Overhaul pneumatic actuator piston O-rings and guide bush", "Pneumatic Actuator", "6000", "hours", "HIGH"),
            ("Replace complete body clamp ring and shaft PEEK bushing", "Valve Body Assembly", "12000", "hours", "MEDIUM"),
        ],
        bom_rows=[
            ("MV33-SEAT-EPDM", "Sanitary radial seat ring seal set (EPDM FDA)", "2", "EA", "CRITICAL"),
            ("MV33-BAL-FKM", "Lower balancer pressure seal ring (FKM/Viton)", "1", "EA", "CRITICAL"),
            ("MV33-ACT-SEAL", "Pneumatic actuator piston lip-seal overhaul kit", "1", "KIT", "HIGH"),
            ("MV33-BUSH-PEEK", "Self-lubricating PEEK stem guide bushing DN65", "2", "EA", "HIGH"),
            ("MV33-CLAMP-316", "Heavy-duty hinged tri-clamp ring AISI 316L", "1", "EA", "STANDARD"),
        ],
        troubleshooting_rows=[
            (
                "FLT-MV01",
                "Product dripping from central leakage chamber drain during normal operation",
                "Damaged EPDM radial seat ring or debris trapped across upper seat",
                "Run CIP seat-lift pulse; if leak persists isolate air and install MV33-SEAT-EPDM",
            ),
            (
                "FLT-MV02",
                "Actuator fails to lift valve plug completely to open stop",
                "Air supply below 5.5 bar or worn actuator piston lip seal bypassing air",
                "Verify regulated air pressure at 6.0 bar and overhaul actuator with MV33-ACT-SEAL",
            ),
            (
                "FLT-MV03",
                "Slow valve closing stroke or stick-slip stem motion",
                "Swollen PEEK guide bushing or dried food-grade silicone stem lubricant",
                "Inspect stem surface roughness and replace MV33-BUSH-PEEK if clearance exceeds 0.15 mm",
            ),
            (
                "FLT-MV04",
                "Position sensor feedback flickers between open and intermediate states",
                "Loose control top mounting screws or misaligned magnetic target ring",
                "Torque M6 control top screws to 9 Nm and run auto-teach calibration cycle",
            ),
        ],
    ),
    ManualSpecData(
        filename="nr12_loto_procedure.pdf",
        manual_id="nr12_loto_procedure",
        document_id="LOTO-PKG09-REV5",
        title="Industrial Packaging Line — NR-12 & LOTO Zero-Energy Verification Procedure",
        equipment_model="Packaging Line PKG-09",
        revision="REV 5.0",
        effective_date="2026-02-10",
        applicable_standards="NR-12, NR-10, OSHA 1910.147, ISO 13849-1 PL d",
        overview_summary=(
            "This safety procedure defines mandatory Lockout/Tagout (LOTO) and NR-12 zero-energy "
            "verification steps for synthetic automated Packaging Line PKG-09 (480 VAC main feeder, "
            "6.5 bar pneumatic manifold, Category 3 / PL d dual-channel safety relay circuit, and "
            "RFID-coded interlocked perimeter guards)."
        ),
        scope_notes=(
            "Mandatory prior to clearing jams, adjusting guide rails, inspecting optical light curtains, "
            "or servicing servo conveyors and pneumatic reject pushers inside Zone A–C guarding."
        ),
        ppe_required="Safety glasses, NR-10 arc-flash gloves for panel checks, high-visibility vest, steel-toe boots, lockout belt pouch.",
        loto_steps=[
            (
                "1",
                "Alert line operator and press Emergency Stop E-STOP-01 to trigger Category 1 controlled braking stop.",
                "Kinetic / Servo Drives",
                "Safety glasses, high-vis vest",
                "All conveyor motion stopped and amber beacon steady",
            ),
            (
                "2",
                "Wait minimum 120 seconds for servo drive DC bus capacitor discharge before opening control enclosure.",
                "Stored Electrical (DC Bus)",
                "NR-10 arc-flash gloves",
                "DC bus discharge LED extinguished (< 30 VDC)",
            ),
            (
                "3",
                "Rotate main panel isolator Q1 to OFF position and apply personal numbered lockout padlock plus tag.",
                "Electrical (480 VAC)",
                "Arc-flash face shield, insulated gloves",
                "Lockout jaw engaged; handle cannot rotate ON",
            ),
            (
                "4",
                "Execute Live-Dead-Live test using CAT III 1000 V multimeter across L1-L2-L3 and ground terminals.",
                "Electrical Verification",
                "NR-10 Class 0 gloves, face shield",
                "Meter confirms 0.0 VAC across all phase pairs",
            ),
            (
                "5",
                "Close pneumatic main shutoff valve PDV-09 to exhaust trapped air from reject cylinders and clamps.",
                "Pneumatic (6.5 bar)",
                "Hearing protection, safety glasses",
                "Dump gauge reads 0.0 bar and bleed port silent",
            ),
            (
                "6",
                "Insert mechanical blocking pins on vertical carton lift axis to eliminate gravitational drop hazard.",
                "Gravitational / Potential",
                "Hard hat, steel-toe boots",
                "Pin fully seated with safety retaining R-clip",
            ),
            (
                "7",
                "Attempt local HMI Start button press to verify zero accidental restart before entering guarded perimeter.",
                "Residual / Control Energy",
                "Full standard line PPE",
                "Zero drive movement, pneumatic hiss, or relay pull-in",
            ),
        ],
        torque_rows=[
            ("Safety Interlock Switch Mounting Bolts", "M6 x 25 hex security", "10", "Nm", "Align RFID actuator gap"),
            ("Light Curtain Column Anchor Bolts", "M10 x 80 concrete anchor", "42", "Nm", "Verify plumb alignment"),
            ("Guard Hinge Tamper-Proof Bolts", "M8 x 25 pin-Torx", "24", "Nm", "Check zero door sag"),
            ("Pneumatic Dump Valve Flange Bolts", "M10 x 40 socket cap", "36", "Nm", "Cross-tighten evenly"),
        ],
        interval_rows=[
            ("Function-test E-stop buttons and light curtain muting", "Safety Circuit PL d", "168", "hours", "CRITICAL"),
            ("Inspect RFID guard interlock switches and door latches", "Perimeter Guarding", "720", "hours", "HIGH"),
            ("Audit LOTO padlock inventory and PT-BR danger tags", "LOTO Station", "1", "months", "MEDIUM"),
            ("Perform full NR-12 validation and stopping-time audit", "Packaging Line PKG-09", "12", "months", "CRITICAL"),
        ],
        bom_rows=[
            ("NR12-LOCK-RED", "Dielectric red LOTO safety padlock keyed-different", "12", "EA", "CRITICAL"),
            ("NR12-SW-RFID", "Coded RFID guard safety interlock switch 24 VDC", "4", "EA", "CRITICAL"),
            ("NR12-ESTOP-2NC", "40 mm mushroom E-stop actuator 2xNC forced break", "3", "EA", "CRITICAL"),
            ("NR12-DUMP-24V", "Dual-channel soft-start pneumatic dump valve 24 VDC", "1", "EA", "HIGH"),
            ("NR12-TAG-PTBR", "Laminated bilingual NR-12 danger lockout tag pack", "50", "EA", "STANDARD"),
        ],
        troubleshooting_rows=[
            (
                "FLT-NR01",
                "Safety relay K1 refuses to reset after perimeter guard door closure",
                "RFID actuator gap exceeds 8 mm or misaligned guard hinge",
                "Adjust door hinge M8 bolts to 24 Nm and torque RFID switch M6 bolts to 10 Nm",
            ),
            (
                "FLT-NR02",
                "Optical light curtain trips intermittently without operator intrusion",
                "Floor vibration loosening column anchors or dust film on lenses",
                "Clean optical windows with lint-free cloth and check M10 anchor bolts at 42 Nm",
            ),
            (
                "FLT-NR03",
                "Residual pressure gauge remains above 0.5 bar after closing PDV-09",
                "Stuck exhaust silencer or leaking spool seal in dump valve",
                "Depressurize upstream supply, inspect exhaust muffler, replace NR12-DUMP-24V",
            ),
            (
                "FLT-NR04",
                "E-stop channel discrepancy fault logged on safety PLC",
                "Loose contact block or fatigued forced-break NC contact",
                "Isolate 24 VDC supply, test continuity across both channels, replace NR12-ESTOP-2NC",
            ),
        ],
    ),
]


def _draw_page_chrome(canvas, doc, manual: ManualSpecData) -> None:
    """Draw Swiss-industrial running header and footer."""
    canvas.saveState()
    page_w, page_h = A4

    # Top emerald hairline accent bar
    canvas.setStrokeColor(EMERALD)
    canvas.setLineWidth(2.0)
    canvas.line(18 * mm, page_h - 12 * mm, page_w - 18 * mm, page_h - 12 * mm)

    canvas.setFont("Helvetica-Bold", 7.5)
    canvas.setFillColor(STEEL)
    canvas.drawString(18 * mm, page_h - 10 * mm, f"MAINTSPEC AI SYNTHETIC CORPUS  |  {manual.document_id}")
    canvas.drawRightString(page_w - 18 * mm, page_h - 10 * mm, f"{manual.equipment_model}  •  {manual.revision}")

    # Bottom hairline footer
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.7)
    canvas.line(18 * mm, 14 * mm, page_w - 18 * mm, 14 * mm)

    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(STEEL)
    canvas.drawString(
        18 * mm,
        9.5 * mm,
        f"Non-confidential synthetic industrial manual ({manual.applicable_standards})",
    )
    canvas.drawRightString(page_w - 18 * mm, 9.5 * mm, f"Page {doc.page} of 4")
    canvas.restoreState()


def _base_table_style(header_bg=INK, alt_bg=SURFACE) -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), header_bg),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 8),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 1), (-1, -1), 7.5),
            ("TEXTCOLOR", (0, 1), (-1, -1), INK),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, alt_bg]),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("LINEBELOW", (0, 0), (-1, 0), 1.2, EMERALD),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
    )


def build_manual_pdf(manual: ManualSpecData, out_dir: Path = OUTPUT_DIR) -> Path:
    """Build a single 4-page synthetic technical manual PDF deterministically."""
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / manual.filename

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=manual.title,
        author="MaintSpec AI Synthetic Corpus Generator",
        subject=f"{manual.document_id} - {manual.equipment_model}",
        creator="ReportLab (deterministic build)",
        invariant=1,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        textColor=INK,
        spaceAfter=6,
    )
    kicker_style = ParagraphStyle(
        "Kicker",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        textColor=EMERALD,
        spaceAfter=4,
    )
    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=INK,
        spaceBefore=12,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=INK,
        spaceAfter=6,
    )
    cell_style = ParagraphStyle(
        "Cell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.4,
        leading=9.5,
        textColor=INK,
    )
    cell_bold = ParagraphStyle(
        "CellBold",
        parent=cell_style,
        fontName="Helvetica-Bold",
    )
    header_cell = ParagraphStyle(
        "HeaderCell",
        parent=cell_style,
        fontName="Helvetica-Bold",
        textColor=colors.white,
    )

    usable_w = A4[0] - 36 * mm
    story = []

    # ---- PAGE 1: Header Metadata, Overview, Section 2 NR-12 / LOTO ----
    story.append(Paragraph(f"CONTROLLED TECHNICAL MANUAL  •  {manual.document_id}", kicker_style))
    story.append(Paragraph(manual.title, title_style))

    meta_table = Table(
        [
            [Paragraph("Document ID", cell_bold), Paragraph(manual.document_id, cell_style), Paragraph("Revision", cell_bold), Paragraph(manual.revision, cell_style)],
            [Paragraph("Equipment Model", cell_bold), Paragraph(manual.equipment_model, cell_style), Paragraph("Effective Date", cell_bold), Paragraph(manual.effective_date, cell_style)],
            [Paragraph("Applicable Standards", cell_bold), Paragraph(manual.applicable_standards, cell_style), Paragraph("Classification", cell_bold), Paragraph("Synthetic / Public", cell_style)],
        ],
        colWidths=[usable_w * 0.21, usable_w * 0.34, usable_w * 0.17, usable_w * 0.28],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), SURFACE),
                ("BACKGROUND", (2, 0), (2, -1), SURFACE),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("LINEABOVE", (0, 0), (-1, 0), 1.2, EMERALD),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 6))

    story.append(Paragraph("Section 1 — Equipment Overview & Scope", section_style))
    story.append(Paragraph(manual.overview_summary, body_style))
    story.append(Paragraph(manual.scope_notes, body_style))

    ppe_box = Table(
        [[Paragraph(f"<b>MANDATORY PPE:</b> {manual.ppe_required}", cell_style)]],
        colWidths=[usable_w],
    )
    ppe_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), EMERALD_SOFT),
                ("BOX", (0, 0), (-1, -1), 0.6, EMERALD),
                ("LINEBEFORE", (0, 0), (0, -1), 3.0, EMERALD),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(ppe_box)
    story.append(Spacer(1, 6))

    story.append(Paragraph("Section 2 — Mandatory NR-12 / LOTO Safety Steps", section_style))
    story.append(
        Paragraph(
            "Complete every Lockout/Tagout step sequentially prior to opening guards, removing fasteners, "
            "or servicing process-wetted assemblies. Zero-energy verification is mandatory.",
            body_style,
        )
    )

    loto_data = [
        [
            Paragraph("Step", header_cell),
            Paragraph("Mandatory LOTO / NR-12 Action", header_cell),
            Paragraph("Energy Source", header_cell),
            Paragraph("Required PPE", header_cell),
            Paragraph("Verification Method", header_cell),
        ]
    ]
    for step_no, action, energy, ppe, verify in manual.loto_steps:
        loto_data.append(
            [
                Paragraph(f"<b>{step_no}</b>", cell_bold),
                Paragraph(action, cell_style),
                Paragraph(energy, cell_style),
                Paragraph(ppe, cell_style),
                Paragraph(verify, cell_style),
            ]
        )
    loto_table = Table(
        loto_data,
        colWidths=[usable_w * 0.06, usable_w * 0.37, usable_w * 0.17, usable_w * 0.19, usable_w * 0.21],
        repeatRows=1,
    )
    loto_table.setStyle(_base_table_style())
    story.append(loto_table)

    # ---- PAGE 2: Section 3 Torque Specs + Section 4 Preventive Maintenance Intervals ----
    story.append(PageBreak())
    story.append(Paragraph("Section 3 — Fastener Torque Specifications", section_style))
    story.append(
        Paragraph(
            "Use calibrated click or digital torque wrenches with current annual calibration certificates "
            "(tolerance ±3%). Tighten flanged and cover joints incrementally using cross-pattern passes.",
            body_style,
        )
    )

    torque_data = [
        [
            Paragraph("Component", header_cell),
            Paragraph("Fastener", header_cell),
            Paragraph("Torque", header_cell),
            Paragraph("Unit", header_cell),
            Paragraph("Tightening Notes", header_cell),
        ]
    ]
    for comp, fastener, val, unit, notes in manual.torque_rows:
        torque_data.append(
            [
                Paragraph(comp, cell_bold),
                Paragraph(fastener, cell_style),
                Paragraph(val, cell_bold),
                Paragraph(unit, cell_style),
                Paragraph(notes, cell_style),
            ]
        )
    torque_table = Table(
        torque_data,
        colWidths=[usable_w * 0.29, usable_w * 0.24, usable_w * 0.10, usable_w * 0.08, usable_w * 0.29],
        repeatRows=1,
    )
    torque_table.setStyle(_base_table_style())
    story.append(torque_table)
    story.append(Spacer(1, 14))

    story.append(Paragraph("Section 4 — Preventive Maintenance Intervals", section_style))
    story.append(
        Paragraph(
            "Schedule preventive maintenance intervals inside the CMMS based on running hours or calendar "
            "months, whichever elapses first. Record actual measurements in the work order log.",
            body_style,
        )
    )

    interval_data = [
        [
            Paragraph("Maintenance Task", header_cell),
            Paragraph("Component", header_cell),
            Paragraph("Interval", header_cell),
            Paragraph("Unit", header_cell),
            Paragraph("Priority", header_cell),
        ]
    ]
    for task, comp, val, unit, priority in manual.interval_rows:
        interval_data.append(
            [
                Paragraph(task, cell_style),
                Paragraph(comp, cell_bold),
                Paragraph(val, cell_bold),
                Paragraph(unit, cell_style),
                Paragraph(priority, cell_bold),
            ]
        )
    interval_table = Table(
        interval_data,
        colWidths=[usable_w * 0.42, usable_w * 0.23, usable_w * 0.11, usable_w * 0.11, usable_w * 0.13],
        repeatRows=1,
    )
    interval_table.setStyle(_base_table_style())
    story.append(interval_table)

    note_box = Table(
        [
            [
                Paragraph(
                    "<b>INSPECTION NOTE:</b> After completing any fastener re-torque or seal overhaul, "
                    "perform a witness-marked anti-rotation paint stripe and log tool serial number in "
                    "the maintenance history record.",
                    cell_style,
                )
            ]
        ],
        colWidths=[usable_w],
    )
    note_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), AMBER_SOFT),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(Spacer(1, 14))
    story.append(note_box)

    # ---- PAGE 3: Section 5 Spare Parts BOM ----
    story.append(PageBreak())
    story.append(Paragraph("Section 5 — Spare Parts Bill of Materials (BOM)", section_style))
    story.append(
        Paragraph(
            "Verify exact OEM-equivalent part codes and elastomer certifications before starting "
            "disassembly. Maintain minimum stock of CRITICAL components inside plant storeroom.",
            body_style,
        )
    )

    bom_data = [
        [
            Paragraph("Part Code (SKU)", header_cell),
            Paragraph("Description", header_cell),
            Paragraph("Qty", header_cell),
            Paragraph("Unit", header_cell),
            Paragraph("Criticality", header_cell),
        ]
    ]
    for sku, desc, qty, unit, crit in manual.bom_rows:
        bom_data.append(
            [
                Paragraph(sku, cell_bold),
                Paragraph(desc, cell_style),
                Paragraph(qty, cell_bold),
                Paragraph(unit, cell_style),
                Paragraph(crit, cell_bold),
            ]
        )
    bom_table = Table(
        bom_data,
        colWidths=[usable_w * 0.22, usable_w * 0.46, usable_w * 0.08, usable_w * 0.09, usable_w * 0.15],
        repeatRows=1,
    )
    bom_table.setStyle(_base_table_style())
    story.append(bom_table)
    story.append(Spacer(1, 12))

    crit_legend = Table(
        [
            [
                Paragraph("<b>CRITICAL</b>", cell_bold),
                Paragraph("Zero-downtime risk or direct safety/containment barrier; keep min. 1 kit on shelf.", cell_style),
            ],
            [
                Paragraph("<b>HIGH</b>", cell_bold),
                Paragraph("Required for scheduled preventive overhaul; replenish within 7 calendar days.", cell_style),
            ],
            [
                Paragraph("<b>MEDIUM / STANDARD</b>", cell_bold),
                Paragraph("Wear hardware and consumables replaced during condition-based inspections.", cell_style),
            ],
        ],
        colWidths=[usable_w * 0.24, usable_w * 0.76],
    )
    crit_legend.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SURFACE),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(crit_legend)

    # ---- PAGE 4: Section 6 Troubleshooting Matrix ----
    story.append(PageBreak())
    story.append(Paragraph("Section 6 — Diagnostic Troubleshooting Matrix", section_style))
    story.append(
        Paragraph(
            "Use the fault matrix below to diagnose abnormal operating symptoms. Always revert to "
            "Section 2 NR-12 / LOTO steps before removing physical guards or opening pressurized lines.",
            body_style,
        )
    )

    tr_data = [
        [
            Paragraph("Fault Code", header_cell),
            Paragraph("Observed Symptom", header_cell),
            Paragraph("Probable Cause", header_cell),
            Paragraph("Corrective Action", header_cell),
        ]
    ]
    for code, symptom, cause, action in manual.troubleshooting_rows:
        tr_data.append(
            [
                Paragraph(code, cell_bold),
                Paragraph(symptom, cell_style),
                Paragraph(cause, cell_style),
                Paragraph(action, cell_style),
            ]
        )
    tr_table = Table(
        tr_data,
        colWidths=[usable_w * 0.12, usable_w * 0.28, usable_w * 0.28, usable_w * 0.32],
        repeatRows=1,
    )
    tr_table.setStyle(_base_table_style())
    story.append(tr_table)
    story.append(Spacer(1, 16))

    signoff = Table(
        [
            [
                Paragraph("<b>Document Revision Control</b>", cell_bold),
                Paragraph("<b>Prepared By</b>", cell_bold),
                Paragraph("<b>EHS / NR-12 Review</b>", cell_bold),
                Paragraph("<b>Maintenance Lead</b>", cell_bold),
            ],
            [
                Paragraph(f"{manual.document_id} ({manual.revision})<br/>Effective: {manual.effective_date}", cell_style),
                Paragraph("Reliability Engineering<br/>(Synthetic Record)", cell_style),
                Paragraph("Safety Engineering<br/>Verified Zero-Energy", cell_style),
                Paragraph("Industrial Operations<br/>Approved for Demo", cell_style),
            ],
        ],
        colWidths=[usable_w * 0.26, usable_w * 0.24, usable_w * 0.25, usable_w * 0.25],
    )
    signoff.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), SURFACE),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("LINEABOVE", (0, 0), (-1, 0), 1.2, EMERALD),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(signoff)

    doc.build(
        story,
        onFirstPage=lambda c, d: _draw_page_chrome(c, d, manual),
        onLaterPages=lambda c, d: _draw_page_chrome(c, d, manual),
    )
    return pdf_path


def main() -> None:
    print(f"Generating {len(MANUALS)} synthetic industrial PDF manuals into {OUTPUT_DIR} ...")
    for manual in MANUALS:
        path = build_manual_pdf(manual, OUTPUT_DIR)
        size_kb = path.stat().st_size / 1024.0
        print(f"  [OK] {path.name} ({size_kb:.1f} KiB)")


if __name__ == "__main__":
    main()
