"""Reject unsafe recombinations of independently valid synthetic evidence records."""

from __future__ import annotations

from dataclasses import replace

import pytest

from adapters.spirometry_evidence.models import ModelAssessment, ModelIdentity
from adapters.spirometry_evidence.pipeline import build_receipt
from adapters.spirometry_evidence.quality import Estimate, MetricGrade
from adapters.spirometry_evidence.reference import (
    BronchodilatorAssessment,
    BronchodilatorMetric,
    ReferenceValues,
    assess_pattern,
)
from adapters.spirometry_evidence.schemas import (
    CurveEvidence,
    MeasurementDiscrepancy,
    QualityEvidence,
    SessionDeclaration,
    SpirometryEvidenceReceipt,
)
from adapters.spirometry_evidence.serialization import digest
from tests.fixtures.synthetic_spirometry import SyntheticReport, generate_report


@pytest.fixture(scope="module")
def report(tmp_path_factory: pytest.TempPathFactory) -> SyntheticReport:
    return generate_report(tmp_path_factory.mktemp("synthetic-receipt-integrity"))


@pytest.fixture(scope="module")
def receipt(report: SyntheticReport) -> SpirometryEvidenceReceipt:
    return build_receipt(
        report.pdf_path, report.layout, age_years=40, data_class="generated_synthetic"
    )


@pytest.fixture(scope="module")
def pre_only(report: SyntheticReport) -> SpirometryEvidenceReceipt:
    layout = replace(
        report.layout,
        traces=tuple(trace for trace in report.layout.traces if trace.phase == "pre"),
        tables=tuple(table for table in report.layout.tables if table.phase == "pre"),
    )
    return build_receipt(report.pdf_path, layout, age_years=40, data_class="generated_synthetic")


def supporting_evidence() -> QualityEvidence:
    # These digests identify invented observer evidence, independently of the
    # rendered report. They are not claims to have inspected a real source.
    return QualityEvidence(
        "pre_1",
        "pre",
        "invented-observer-note",
        "a" * 64,
        baseline_complete=False,
        bev_l=Estimate(0.02),
        expiration_s=Estimate(5.0),
        last_second_change_l=Estimate(0.01),
        fivc_l=Estimate(4.2),
    )


def inventory() -> SessionDeclaration:
    return SessionDeclaration("pre", ("pre_1",), "invented-inventory-note", "b" * 64)


def reference() -> ReferenceValues:
    return ReferenceValues(
        "invented-equation",
        "fixture-v1",
        "synthetic://reference",
        True,
        True,
        lln_fev1_fvc=0.65,
        lln_fvc_l=2.0,
        predicted_fev1_l=3.0,
        predicted_fvc_l=4.0,
    )


def model_result(receipt: SpirometryEvidenceReceipt) -> ModelAssessment:
    return ModelAssessment(
        ModelIdentity("invented-model", "fixture-v1", "c" * 64, "MIT", "synthetic", "1", "d" * 64),
        receipt.extraction.source_sha256,
        receipt.extraction_sha256,
        (),
        "abstained",
    )


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"schema_version": "2.0"}, "unsupported receipt schema or data class"),
        ({"data_class": "deidentified"}, "unsupported receipt schema or data class"),
        ({"clinical_qualification": "validated"}, "cannot grant clinical authority"),
        ({"requires_authorised_review": 1}, "cannot grant clinical authority"),
        ({"extraction": {}}, "extraction result has an invalid type"),
        ({"execution": {}}, "execution identity has an invalid type"),
        ({"reference": {}}, "reference values has an invalid type"),
        ({"bronchodilator": {}}, "bronchodilator assessment has an invalid type"),
        ({"bronchodilator_comparable": "yes"}, "bronchodilator comparability has an invalid type"),
    ],
)
def test_untyped_or_authority_promoting_receipt_cannot_be_serialized(
    receipt: SpirometryEvidenceReceipt,
    changes: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        replace(receipt, **changes).to_json()


@pytest.mark.parametrize(
    "field_name",
    [
        "curves",
        "sessions",
        "patterns",
        "discrepancies",
        "supplemental_quality",
        "session_declarations",
        "model_assessments",
        "limitations",
    ],
)
def test_mutable_or_untyped_nested_collections_cannot_escape_receipt_validation(
    receipt: SpirometryEvidenceReceipt,
    field_name: str,
) -> None:
    # A mutable list permits post-validation replacement; an untyped tuple
    # element bypasses the nested record's own clinical/provenance invariants.
    with pytest.raises(ValueError, match="bounded immutable tuple"):
        replace(receipt, **{field_name: []})
    with pytest.raises(ValueError, match="has an invalid type"):
        replace(receipt, **{field_name: (False,)})


def test_receipt_collection_limits_prevent_unbounded_evidence_expansion(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    with pytest.raises(ValueError, match="bounded immutable tuple"):
        replace(receipt, model_assessments=(model_result(receipt),) * 5)
    with pytest.raises(ValueError, match="bounded immutable tuple"):
        replace(receipt, supplemental_quality=(supporting_evidence(),) * 65)


def test_declared_synthetic_receipt_cannot_relabel_a_different_extraction_data_class(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    altered_extraction = replace(receipt.extraction, data_class="real")
    with pytest.raises(ValueError, match="extraction data class differs from receipt"):
        replace(receipt, extraction=altered_extraction)


@pytest.mark.parametrize("field_name", ["source_sha256", "render_sha256", "configuration_sha256"])
def test_extraction_provenance_requires_exact_digests_at_receipt_boundary(
    receipt: SpirometryEvidenceReceipt,
    field_name: str,
) -> None:
    altered_extraction = replace(receipt.extraction, **{field_name: "unknown"})
    with pytest.raises(ValueError, match="lowercase SHA-256 digest"):
        replace(receipt, extraction=altered_extraction)


def test_valid_model_cannot_be_reused_after_extraction_or_render_changes(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    observation = model_result(receipt)
    original = replace(receipt, model_assessments=(observation,))
    assert original.model_assessments[0].status == "abstained"
    for changed_field in ("render_sha256", "configuration_sha256"):
        changed_extraction = replace(receipt.extraction, **{changed_field: "f" * 64})
        assert changed_extraction.source_sha256 == receipt.extraction.source_sha256
        with pytest.raises(ValueError, match="different source or extraction bytes"):
            replace(original, extraction=changed_extraction)
    with pytest.raises(ValueError, match="different source or extraction bytes"):
        replace(receipt, model_assessments=(replace(observation, extraction_sha256="e" * 64),))


@pytest.mark.parametrize("mode", ["duplicate", "empty"])
def test_receipt_cannot_repeat_or_erase_all_assessed_phases(
    receipt: SpirometryEvidenceReceipt,
    mode: str,
) -> None:
    sessions = (receipt.sessions[0], receipt.sessions[0]) if mode == "duplicate" else ()
    with pytest.raises(ValueError, match="sessions must have unique phases"):
        replace(receipt, sessions=sessions)


def test_receipt_cannot_add_a_phase_absent_from_its_extraction(
    receipt: SpirometryEvidenceReceipt,
    pre_only: SpirometryEvidenceReceipt,
) -> None:
    with pytest.raises(ValueError, match="cover every extracted phase"):
        replace(pre_only, sessions=receipt.sessions, patterns=receipt.patterns)
    with pytest.raises(ValueError, match="declaration refers to an absent phase"):
        replace(
            pre_only,
            session_declarations=(replace(inventory(), phase="post", manoeuvre_order=("post_1",)),),
        )


@pytest.mark.parametrize("mode", ["foreign", "duplicate"])
def test_supporting_quality_evidence_must_identify_one_observed_attempt(
    receipt: SpirometryEvidenceReceipt,
    mode: str,
) -> None:
    evidence = supporting_evidence()
    changed = (
        (replace(evidence, manoeuvre_id="unobserved-attempt"),)
        if mode == "foreign"
        else (evidence, evidence)
    )
    with pytest.raises(ValueError, match="quality identities are absent or duplicated"):
        replace(receipt, supplemental_quality=changed)


def test_manoeuvre_table_cannot_be_attached_to_an_unobserved_trace(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    changed_value = replace(receipt.extraction.printed_values[0], manoeuvre_id="unobserved-attempt")
    extraction = replace(
        receipt.extraction, printed_values=(changed_value, *receipt.extraction.printed_values[1:])
    )
    with pytest.raises(
        ValueError, match="printed manoeuvre table refers to an absent source trace"
    ):
        replace(receipt, extraction=extraction)


@pytest.mark.parametrize("mode", ["missing", "duplicate", "extra"])
def test_every_source_attempt_has_exactly_one_diagnostic_record(
    receipt: SpirometryEvidenceReceipt,
    mode: str,
) -> None:
    if mode == "missing":
        curves = receipt.curves[:-1]
    elif mode == "duplicate":
        curves = (receipt.curves[0], receipt.curves[0])
    else:
        curves = (*receipt.curves, replace(receipt.curves[0], manoeuvre_id="unobserved-attempt"))
    with pytest.raises(ValueError, match="diagnostics must match the unique source manoeuvres"):
        replace(receipt, curves=curves)


def test_technical_assessment_cannot_be_transplanted_onto_an_unobserved_attempt(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    pre = receipt.sessions[0]
    foreign = replace(pre.manoeuvres[0], manoeuvre_id="unobserved-attempt")
    changed = replace(pre, manoeuvres=(foreign,))
    with pytest.raises(
        ValueError, match="technical assessment refers to an absent source manoeuvre"
    ):
        replace(receipt, sessions=(changed, receipt.sessions[1]))


def test_forged_session_grade_cannot_promote_unknown_pdf_effort(
    report: SyntheticReport,
) -> None:
    supplied_reference = reference()
    original = build_receipt(
        report.pdf_path,
        report.layout,
        age_years=40,
        data_class="generated_synthetic",
        reference=supplied_reference,
        session_declarations=(replace(inventory(), complete_inventory=True),),
    )
    pre = original.sessions[0]
    assert pre.complete_inventory
    assert len(pre.manoeuvres) == 1
    assert pre.manoeuvres[0].fev1.acceptable == "unknown"
    assert pre.manoeuvres[0].fvc.acceptable == "unknown"
    assert original.patterns[0].label == "not_assessed"
    forged = MetricGrade(
        "B",
        "pass",
        2,
        2,
        Estimate(3.5),
        Estimate(0.05),
        Estimate(0.15),
        "invented-inconsistent-grade",
    )

    def serialize_promoted_reference() -> str:
        promoted = replace(pre, fev1=forged, fvc=replace(forged, best_l=Estimate(4.0)))
        return replace(
            original,
            sessions=(promoted, original.sessions[1]),
            patterns=(assess_pattern(promoted, supplied_reference), original.patterns[1]),
        ).to_json()

    # Before the session integrity check, these independently valid grade
    # objects allowed a reference-qualified pattern to survive serialization.
    with pytest.raises(ValueError, match="FEV1 grade counts differ from retained manoeuvre"):
        serialize_promoted_reference()


def test_empty_technical_inventory_cannot_hide_a_source_attempt(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    changed = replace(receipt.sessions[0], manoeuvres=())
    with pytest.raises(
        ValueError, match="technical session inventory differs from the source manoeuvres"
    ):
        replace(receipt, sessions=(changed, receipt.sessions[1]))


def test_inventory_declarations_cannot_conflict_or_substitute_an_attempt(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    declared = inventory()
    with pytest.raises(ValueError, match="duplicate session declarations"):
        replace(
            receipt,
            session_declarations=(declared, replace(declared, evidence_id="second-inventory")),
        )
    wrong_order = replace(declared, manoeuvre_order=("unobserved-attempt",))
    with pytest.raises(ValueError, match="session order differs from its declaration"):
        replace(receipt, session_declarations=(wrong_order,))


def test_source_layout_cannot_be_promoted_to_acquisition_order_without_evidence(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    asserted_order = replace(receipt.sessions[0], acquisition_order_confirmed=True)
    with pytest.raises(ValueError, match="acquisition order lacks a matching declaration"):
        replace(receipt, sessions=(asserted_order, receipt.sessions[1]))


def test_discrepancies_remain_source_linked_review_items(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    discrepancy = MeasurementDiscrepancy("pre_1", "pre", "FVC", Estimate(4.2), Estimate(2.5))
    retained = replace(receipt, discrepancies=(discrepancy,))
    assert retained.discrepancies[0].status == "review_required"
    assert retained.requires_authorised_review
    with pytest.raises(ValueError, match="discrepancy refers to an absent source manoeuvre"):
        replace(receipt, discrepancies=(replace(discrepancy, manoeuvre_id="unobserved-attempt"),))
    with pytest.raises(ValueError, match="discrepancy metric or review state is invalid"):
        replace(discrepancy, status="resolved")
    with pytest.raises(ValueError, match="discrepancy metric or review state is invalid"):
        replace(discrepancy, metric="diagnosis")


def test_positive_bronchodilator_result_cannot_be_imported_from_another_assessment(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    positive = BronchodilatorMetric("pass", Estimate(15), "invented-positive-comparison")
    negative = BronchodilatorMetric("fail", Estimate(0), "invented-zero-change")
    unrelated = BronchodilatorAssessment(positive, negative, "pass")
    with pytest.raises(ValueError, match="bronchodilator assessment differs from its evidence"):
        replace(receipt, bronchodilator=unrelated)
    with pytest.raises(ValueError, match="bronchodilator assessment differs from its evidence"):
        replace(receipt, bronchodilator=None)


def test_reference_and_comparability_are_bound_into_analysis_identity(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    with pytest.raises(ValueError, match="configuration digest differs from the retained evidence"):
        replace(receipt, reference=reference())
    with pytest.raises(ValueError, match="configuration digest differs from the retained evidence"):
        replace(receipt, bronchodilator_comparable=True)
    foreign_age = replace(receipt.sessions[1], age_years=41)
    with pytest.raises(ValueError, match="matching reference context"):
        replace(receipt, sessions=(receipt.sessions[0], foreign_age))


def test_separate_supporting_sources_are_retained_and_hash_bound(
    report: SyntheticReport,
) -> None:
    evidence, declaration = supporting_evidence(), inventory()
    result = build_receipt(
        report.pdf_path,
        report.layout,
        age_years=40,
        data_class="generated_synthetic",
        supplemental_quality=(evidence,),
        session_declarations=(declaration,),
        reference=reference(),
    )
    assert result.supplemental_quality[0].source_sha256 != result.extraction.source_sha256
    assert result.session_declarations[0].source_sha256 != result.extraction.source_sha256
    assert result.supplemental_quality[0].fivc_l == Estimate(4.2)
    changed_source = replace(evidence, source_sha256="e" * 64)
    with pytest.raises(ValueError, match="configuration digest differs from the retained evidence"):
        replace(result, supplemental_quality=(changed_source,))
    changed_inventory_source = replace(declaration, source_sha256="f" * 64)
    with pytest.raises(ValueError, match="configuration digest differs from the retained evidence"):
        replace(result, session_declarations=(changed_inventory_source,))
    assert result.receipt_sha256 == digest(result)


def test_supporting_evidence_rejects_untyped_observations_and_negative_measurements() -> None:
    evidence = supporting_evidence()
    with pytest.raises(ValueError, match="operator observations has an invalid type"):
        replace(evidence, observations={"cough_first_second": False})
    with pytest.raises(ValueError, match="baseline completeness has an invalid type"):
        replace(evidence, baseline_complete=1)
    with pytest.raises(ValueError, match="supplemental measurement has an invalid type"):
        replace(evidence, bev_l=0.01)
    with pytest.raises(ValueError, match="measurements must be nonnegative"):
        replace(evidence, bev_l=Estimate(-0.01))
    with pytest.raises(ValueError, match="phase must be pre or post"):
        replace(evidence, phase="unknown")
    with pytest.raises(ValueError, match="time zero must be a finite number"):
        replace(evidence, time_zero_s=True)


def test_curve_diagnostic_availability_cannot_be_contradictory(
    receipt: SpirometryEvidenceReceipt,
) -> None:
    observed = receipt.curves[0]
    assert observed.diagnostics is not None
    with pytest.raises(
        ValueError, match="available curve diagnostics cannot have an unavailable reason"
    ):
        replace(observed, unavailable_reason="not-observed")
    with pytest.raises(ValueError, match="unavailable curve diagnostics require a reason"):
        replace(observed, diagnostics=None)
    unavailable = CurveEvidence("pre_1", "pre", None, "volume-time-missing")
    assert unavailable.diagnostics is None
    assert unavailable.unavailable_reason == "volume-time-missing"
    with pytest.raises(ValueError, match="flow-volume estimate has an invalid type"):
        replace(observed, flow_volume_span_l=4.0)
