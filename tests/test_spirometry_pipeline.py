"""End-to-end evidence boundaries on actual, entirely invented reports."""

from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import pytest

from adapters.spirometry_evidence import pipeline
from adapters.spirometry_evidence.extraction import (
    OCRIdentity,
    Phase,
    Rect,
    TableSpec,
    parse_printed_table,
)
from adapters.spirometry_evidence.models import ModelAssessment, ModelIdentity, ModelSignal
from adapters.spirometry_evidence.pipeline import build_receipt
from adapters.spirometry_evidence.quality import (
    Estimate,
    OperatorObservations,
    analyse_volume_time,
    assess_manoeuvre,
)
from adapters.spirometry_evidence.schemas import (
    CurveEvidence,
    QualityEvidence,
    SessionDeclaration,
    SpirometryEvidenceReceipt,
)
from tests.fixtures.synthetic_spirometry import FixtureKind, SyntheticReport, generate_report


@pytest.fixture(scope="module")
def report(tmp_path_factory: pytest.TempPathFactory) -> SyntheticReport:
    return generate_report(tmp_path_factory.mktemp("synthetic-spirometry"))


@pytest.fixture(scope="module")
def receipt(report: SyntheticReport) -> SpirometryEvidenceReceipt:
    return build_receipt(
        report.pdf_path, report.layout, age_years=40, data_class="generated_synthetic"
    )


def _observations() -> OperatorObservations:
    return OperatorObservations(False, False, False, False, False, False, False, False, True)


def _quality(phase: Phase = "pre") -> QualityEvidence:
    return QualityEvidence(
        f"{phase}_1",
        phase,
        "synthetic-observer",
        "a" * 64,
        baseline_complete=True,
        time_zero_s=0.0,
        observations=_observations(),
        bev_l=Estimate(0.0),
        expiration_s=Estimate(7.8),
        last_second_change_l=Estimate(0.0),
    )


def test_real_pdf_keeps_all_four_governance_layers_separate(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    assert len(receipt.extraction.curves) == 6
    assert len(receipt.extraction.printed_values) == 8
    assert len(receipt.curves) == 2
    assert receipt.extraction.source_format == "pdf"
    assert {curve.kind for curve in receipt.extraction.curves} == {"flow_volume", "volume_time"}
    assert {curve.branch for curve in receipt.extraction.curves} == {"expiration", "inspiration"}
    assert not receipt.discrepancies
    assert receipt.clinician_interpretation == "not_performed"
    assert receipt.clinical_qualification == "none"
    assert receipt.requires_authorised_review is True
    assert not receipt.model_assessments
    for session in receipt.sessions:
        assert session.complete_inventory is False
        assert session.acquisition_order_confirmed is False
        assert session.fev1.grade is None
        assert session.fvc.grade is None
    assert all(pattern.label == "not_assessed" for pattern in receipt.patterns)
    assert receipt.bronchodilator is not None
    assert receipt.bronchodilator.exceeds_threshold == "unknown"
    assert receipt.extraction_sha256 != receipt.extraction.source_sha256
    assert len(receipt.receipt_sha256) == 64
    assert receipt.to_json().endswith("\n")
    assert "synthetic-spirometry" not in receipt.to_json()


def test_png_without_ocr_does_not_invent_printed_values(report: SyntheticReport) -> None:
    result = build_receipt(
        report.png_path, report.layout, age_years=40, data_class="generated_synthetic"
    )
    assert result.extraction.printed_values == ()
    assert len(result.extraction.warnings) >= 2
    assert all(pattern.label == "not_assessed" for pattern in result.patterns)


def test_session_summary_cannot_be_assigned_to_selected_loops(report: SyntheticReport) -> None:
    layout = replace(
        report.layout,
        tables=tuple(
            replace(table, association="session_summary") for table in report.layout.tables
        ),
    )
    result = build_receipt(report.pdf_path, layout, age_years=40, data_class="generated_synthetic")
    assert len(result.extraction.printed_values) == 8
    assert not result.discrepancies
    assert all(session.fev1.best_l is None for session in result.sessions)
    assert "summary_values_retained_without_assigning_them_to_selected_loops" in result.limitations


def test_supplemental_evidence_carries_identity_and_never_makes_single_attempt_repeatable(
    report: SyntheticReport,
) -> None:
    quality = (_quality(), _quality("post"))
    declarations = tuple(
        SessionDeclaration(item.phase, (item.manoeuvre_id,), "synthetic-inventory", "b" * 64, True)
        for item in quality
    )
    result = build_receipt(
        report.pdf_path,
        report.layout,
        age_years=40,
        data_class="generated_synthetic",
        supplemental_quality=quality,
        session_declarations=declarations,
    )
    assert result.supplemental_quality == quality
    assert result.session_declarations == declarations
    assert all(
        session.complete_inventory and session.acquisition_order_confirmed
        for session in result.sessions
    )
    assert all(session.fev1.grade in (None, "E") for session in result.sessions)
    assert all(pattern.label == "not_assessed" for pattern in result.patterns)


@pytest.mark.parametrize(
    "data_class", ["real", "deidentified", "public", "", "generated-synthetic"]
)
def test_source_declaration_is_required_before_reading_a_file(
    data_class: str, report: SyntheticReport
) -> None:
    with pytest.raises(ValueError, match="generated-synthetic sources only"):
        build_receipt(Path("not-read"), report.layout, age_years=40, data_class=data_class)


def test_foreign_or_duplicate_supplemental_evidence_is_rejected(report: SyntheticReport) -> None:
    with pytest.raises(ValueError, match="identity is absent or duplicated"):
        build_receipt(
            report.pdf_path,
            report.layout,
            age_years=40,
            data_class="generated_synthetic",
            supplemental_quality=(replace(_quality(), manoeuvre_id="missing"),),
        )
    with pytest.raises(ValueError, match="identity is absent or duplicated"):
        build_receipt(
            report.pdf_path,
            report.layout,
            age_years=40,
            data_class="generated_synthetic",
            supplemental_quality=(_quality(), _quality()),
        )


def test_complete_inventory_cannot_hide_or_add_attempts(report: SyntheticReport) -> None:
    declaration = SessionDeclaration("pre", ("pre_1", "missing"), "invented", "b" * 64, True)
    with pytest.raises(ValueError, match="inventory differs"):
        build_receipt(
            report.pdf_path,
            report.layout,
            age_years=40,
            data_class="generated_synthetic",
            session_declarations=(declaration,),
        )


def test_declared_clear_effort_does_not_override_early_geometric_cutoff() -> None:
    samples = tuple((i / 100, min(5 * i / 100, 2.5)) for i in range(501))
    diagnostic = analyse_volume_time(samples, baseline_complete=True, time_zero_s=0.0)
    assert "abrupt_cutoff_before_plateau" in diagnostic.flags
    evidence = CurveEvidence("pre_1", "pre", diagnostic)
    chosen = pipeline.assemble_manoeuvre_input(
        evidence, (), replace(_quality(), expiration_s=Estimate(5.0)), ()
    )
    quality = assess_manoeuvre(chosen, age_years=40)
    assert quality.fev1.acceptable != "pass"
    assert quality.fev1.usable != "pass"
    assert quality.fvc.acceptable != "pass"
    assert chosen.observations.premature_termination_first_second is None


def test_confirmed_early_termination_failure_is_preserved_over_geometric_uncertainty() -> None:
    diagnostic = analyse_volume_time(
        tuple((i / 100, min(5 * i / 100, 2.5)) for i in range(501)),
        baseline_complete=True,
        time_zero_s=0,
    )
    confirmed = replace(
        _quality(), observations=replace(_observations(), premature_termination_first_second=True)
    )
    selected = pipeline.assemble_manoeuvre_input(
        CurveEvidence("pre_1", "pre", diagnostic), (), confirmed, ()
    )
    assert assess_manoeuvre(selected, age_years=40).fev1.acceptable == "fail"


def test_curve_table_conflict_withholds_measurements_without_overwriting_source(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    diagnostic = analyse_volume_time(
        ((0.0, 0.0), (0.5, 1.0), (1.0, 1.5), (2.0, 2.0)), baseline_complete=True, time_zero_s=0.0
    )
    evidence = CurveEvidence("pre_1", "pre", diagnostic)
    printed = tuple(value for value in receipt.extraction.printed_values if value.phase == "pre")
    conflicts = pipeline.compare_measurements(evidence, printed)
    assert {conflict.metric for conflict in conflicts} >= {"FEV1", "FVC"}
    selected = pipeline.assemble_manoeuvre_input(evidence, printed, _quality(), conflicts)
    assert selected.fev1_l is None
    assert selected.fvc_l is None
    assert printed[0].raw_token.startswith("FEV1")


@pytest.mark.parametrize(
    "row_format",
    [
        "{metric}:{number}{unit}",
        "{metric}{number}{unit}",
        "{metric} {number}{unit}",
        "{metric}:{number} {unit}",
        "{metric} = {number} {unit}",
    ],
    ids=["compact-colon", "compact", "attached-unit", "attached-label", "spaced"],
)
@pytest.mark.parametrize(
    ("rows", "uncertainties"),
    [
        (
            (
                ("FEV1", "3.50", "L"),
                ("FVC", "4.00", "L"),
                ("FEV1/FVC", "87.5", "%"),
                ("PEF", "8.00", "L/s"),
            ),
            (0.005, 0.005, 0.0005, 0.005),
        ),
        (
            (
                ("FEV1", "3500", "mL"),
                ("FVC", "4000", "mL"),
                ("FEV1/FVC", "87.50", "%"),
                ("PEF", "480", "L/min"),
            ),
            (0.0005, 0.0005, 0.00005, 0.5 / 60),
        ),
        (
            (
                ("FEV1", "3500.0", "mL"),
                ("FVC", "4.000", "L"),
                ("FEV1/FVC", "0.875", "fraction"),
                ("PEF", "8000", "mL/s"),
            ),
            (0.00005, 0.0005, 0.0005, 0.0005),
        ),
    ],
    ids=[
        "litres-and-percent",
        "millilitres-and-litres-per-minute",
        "fraction-and-millilitres-per-second",
    ],
)
def test_supported_table_whitespace_preserves_rounding_in_composition_and_comparison(
    row_format: str,
    rows: tuple[tuple[str, str, str], ...],
    uncertainties: tuple[float, ...],
) -> None:
    lines = tuple(
        row_format.format(metric=metric, number=number, unit=unit) for metric, number, unit in rows
    )
    printed = parse_printed_table(
        "\n".join(lines), TableSpec(Rect(0, 0, 100, 100), "pre", "pre_1"), method="local_ocr"
    )
    assert tuple(value.raw_token for value in printed) == lines
    selected = pipeline.assemble_manoeuvre_input(
        CurveEvidence("pre_1", "pre", None, "synthetic-diagnostic-unavailable"),
        printed,
        None,
        (),
    )
    assert selected.fev1_l is not None
    assert selected.fvc_l is not None
    assert selected.fev1_l.value == 3.5
    assert selected.fev1_l.uncertainty == pytest.approx(uncertainties[0])
    assert selected.fvc_l.value == 4.0
    assert selected.fvc_l.uncertainty == pytest.approx(uncertainties[1])

    # Deliberately different invented curves expose all four reported intervals.
    diagnostic = analyse_volume_time(
        ((0.0, 0.0), (0.5, 1.0), (1.0, 1.5), (2.0, 2.0)),
        baseline_complete=True,
        time_zero_s=0.0,
    )
    evidence = CurveEvidence("pre_1", "pre", diagnostic, flow_volume_pef_l_s=Estimate(1.0))
    conflicts = pipeline.compare_measurements(evidence, printed)
    assert tuple(conflict.metric for conflict in conflicts) == ("FEV1", "FVC", "FEV1/FVC", "PEF")
    assert tuple(conflict.printed.value for conflict in conflicts) == (3.5, 4.0, 0.875, 8.0)
    assert tuple(conflict.printed.uncertainty for conflict in conflicts) == pytest.approx(
        uncertainties
    )


class _ScriptedTableOCR:
    """Supply explicit table text at the local OCR boundary; no OCR performance claim."""

    def __init__(self, text: str) -> None:
        self._text = text

    def read_text(self, png_bytes: bytes) -> str:
        assert png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
        return self._text

    @property
    def identity(self) -> OCRIdentity:
        return OCRIdentity(
            "scripted-fixture",
            "1",
            sha256(self._text.encode()).hexdigest(),
            "table-return-only",
        )


@pytest.mark.parametrize("separator", [":", " "])
def test_receipt_composes_compact_ocr_values_from_real_image_crops(
    report: SyntheticReport, separator: str
) -> None:
    text = "\n".join(
        f"{metric}{separator}{number}{unit}"
        for metric, number, unit in (
            ("FEV1", "3.5", "L"),
            ("FVC", "4000", "mL"),
            ("FEV1/FVC", "87.5", "%"),
            ("PEF", "480", "L/min"),
        )
    )
    ocr = _ScriptedTableOCR(text)
    result = build_receipt(
        report.png_path,
        report.layout,
        age_years=40,
        data_class="generated_synthetic",
        ocr=ocr,
    )
    expected = tuple(
        value
        for table in report.layout.tables
        for value in parse_printed_table(text, table, method="local_ocr")
    )
    assert result.extraction.printed_values == expected
    assert len(expected) == 8
    assert len(result.extraction.curves) == 6
    assert result.extraction.ocr_identity == ocr.identity
    assert all(value.method == "local_ocr" for value in result.extraction.printed_values)
    assert "FEV1" + separator + "3.5L" in result.to_json()
    assert result.clinician_interpretation == "not_performed"


def test_malformed_manually_constructed_token_cannot_supply_rounding_precision() -> None:
    printed = parse_printed_table(
        "FEV1:3.5L\nFVC:4.0L\nFEV1/FVC:87.5%\nPEF:8.0L/s",
        TableSpec(Rect(0, 0, 100, 100), "pre", "pre_1"),
        method="local_ocr",
    )
    tampered = (replace(printed[0], raw_token="invalid"), *printed[1:])
    with pytest.raises(
        ValueError, match="printed token does not match the supported table grammar"
    ):
        pipeline.assemble_manoeuvre_input(
            CurveEvidence("pre_1", "pre", None, "synthetic-diagnostic-unavailable"),
            tampered,
            None,
            (),
        )


def test_model_assessment_is_source_bound_and_cannot_replace_technical_checks(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    identity = ModelIdentity("invented", "1", "a" * 64, "MIT", "synthetic", "1", "b" * 64)
    model = ModelAssessment(
        identity,
        receipt.extraction.source_sha256,
        receipt.extraction_sha256,
        (ModelSignal("artefact_candidate", 0.9),),
        "research_signal",
    )
    combined = replace(receipt, model_assessments=(model,))
    assert combined.sessions == receipt.sessions
    assert combined.patterns == receipt.patterns
    assert combined.clinician_interpretation == "not_performed"
    with pytest.raises(ValueError, match="different source or extraction"):
        replace(receipt, model_assessments=(replace(model, source_sha256="c" * 64),))


def test_receipt_rejects_authority_and_phase_tampering(receipt: SpirometryEvidenceReceipt) -> None:
    with pytest.raises(ValueError, match="clinical authority"):
        replace(receipt, requires_authorised_review=False)
    with pytest.raises(ValueError, match="clinical authority"):
        replace(receipt, clinician_interpretation="performed")
    with pytest.raises(ValueError, match="match the assessed phases"):
        replace(receipt, patterns=tuple(reversed(receipt.patterns)))
    with pytest.raises(ValueError, match="deterministic reference assessment"):
        replace(
            receipt,
            patterns=(
                replace(
                    receipt.patterns[0],
                    label="low_ratio",
                    ratio=Estimate(0.6),
                    ratio_below_lln="pass",
                    fvc_below_lln="fail",
                ),
                receipt.patterns[1],
            ),
        )
    with pytest.raises(ValueError, match="completeness differs"):
        replace(
            receipt,
            sessions=(replace(receipt.sessions[0], complete_inventory=True), receipt.sessions[1]),
        )


def test_receipt_rejects_foreign_diagnostic_identity(receipt: SpirometryEvidenceReceipt) -> None:
    with pytest.raises(ValueError, match="unique source manoeuvres"):
        replace(
            receipt, curves=(replace(receipt.curves[0], manoeuvre_id="absent"), receipt.curves[1])
        )


def test_nonfinite_context_and_duplicate_inventory_are_rejected() -> None:
    with pytest.raises(ValueError, match="finite number"):
        replace(_quality(), time_zero_s=float("nan"))
    with pytest.raises(ValueError, match="nonempty and unique"):
        SessionDeclaration("pre", ("pre_1", "pre_1"), "invented", "a" * 64)


def test_analysis_configuration_hash_cannot_be_stale(receipt: SpirometryEvidenceReceipt) -> None:
    with pytest.raises(ValueError, match="configuration digest differs"):
        replace(receipt, supplemental_quality=(_quality(),))
    with pytest.raises(ValueError, match="configuration digest differs"):
        replace(receipt, analysis_configuration_sha256="f" * 64)


def test_receipt_cannot_omit_a_phase_present_in_the_source(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    with pytest.raises(ValueError, match="cover every extracted phase"):
        replace(
            receipt,
            sessions=(receipt.sessions[0],),
            patterns=(receipt.patterns[0],),
            bronchodilator=None,
        )


@pytest.mark.parametrize(
    ("kind", "candidate"),
    [
        ("poor_effort", "terminal_expiratory_flow_above_zero_candidate"),
        ("cough_artifact", "post_peak_expiratory_flow_reversal_candidate"),
    ],
)
def test_actual_image_candidates_withhold_conflicting_clean_effort(
    tmp_path: Path, kind: FixtureKind, candidate: str
) -> None:
    fixture = generate_report(tmp_path, kind)
    result = build_receipt(
        fixture.png_path,
        fixture.layout,
        age_years=40,
        data_class="generated_synthetic",
        supplemental_quality=(_quality(), _quality("post")),
    )
    assert all(candidate in curve.geometry_flags for curve in result.curves)
    assert all(session.manoeuvres[0].fev1.acceptable != "pass" for session in result.sessions)
    assert all(pattern.label == "not_assessed" for pattern in result.patterns)
