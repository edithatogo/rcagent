"""Temporal, provenance and no-imputation checks on independent synthetic records."""

from __future__ import annotations

import hashlib
import json
from dataclasses import fields, replace
from datetime import UTC, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from adapters.obs_chart_evidence.audit import audit_columns, receipt_json, verify_receipt
from adapters.obs_chart_evidence.models import (
    ChartContext,
    ColumnAudit,
    DocumentedEscalation,
    EvidenceGap,
    ObsChartReceipt,
    ObservationColumn,
    SourceRegion,
    Vital,
    VitalObservationPoint,
)
from adapters.obs_chart_evidence.rules import QADDS_PROFILE, SAGO_PROFILE
from adapters.obs_chart_evidence.timing import compare_response_times
from tools.json_shapes import is_object

SHA = "4" * 64
REGION = SourceRegion(SHA, 0, 0, 100, 100)
START = datetime(2030, 1, 1, 8, tzinfo=timezone(timedelta(hours=10)))
CONTEXT = ChartContext(QADDS_PROFILE, True, True, "default120")


def column(identifier: str, minute: int, *, deteriorating: bool = False) -> ObservationColumn:
    values: tuple[tuple[Vital, str, float], ...] = (
        ("rr", "breaths/min", 26 if deteriorating else 16),
        ("spo2", "%", 92 if deteriorating else 98),
        ("oxygen_flow", "L/min", 0),
        ("sbp", "mmHg", 120),
        ("hr", "beats/min", 100 if deteriorating else 80),
        ("temperature", "degC", 37),
        ("sedation", "score", 0),
    )
    points = (
        *(
            VitalObservationPoint(vital, unit, REGION, value, value, method="structured_synthetic")
            for vital, unit, value in values
        ),
        VitalObservationPoint("consciousness", "ACVPU", REGION, category="A"),
    )
    return ObservationColumn(
        identifier,
        points,
        START + timedelta(minutes=minute),
        written_total=2 if deteriorating else 0,
        oxygen_mode="RA",
    )


def run(
    columns: tuple[ObservationColumn, ...],
    documents: tuple[DocumentedEscalation, ...] = (),
    context: ChartContext = CONTEXT,
) -> ObsChartReceipt:
    return audit_columns(
        columns,
        context,
        source_sha256=SHA,
        template_id="synthetic-obs-v1",
        width=100,
        height=100,
        documented_escalations=documents,
    )


def test_under_score_and_exact_observation_request_attendance_intervals() -> None:
    documents = (
        DocumentedEscalation(
            "call1",
            "c2",
            "clinical_review",
            "5" * 64,
            START + timedelta(minutes=27),
            START + timedelta(minutes=40),
            "line:1",
        ),
    )
    result = run((column("c1", 0), column("c2", 15, deteriorating=True)), documents)
    assert result.audits[1].calculated_total == 4
    assert result.audits[1].written_total == 2
    assert result.audits[1].discrepancy == 2
    event = result.breaches[0]
    assert event.observed_at == START + timedelta(minutes=15)
    assert event.seconds_to_request == 12 * 60
    assert event.seconds_request_to_attendance == 13 * 60
    assert event.first_observed_for_level
    assert not event.earlier_breach_not_excluded
    assert event.documentation_id == "call1"
    assert result.documented_escalations == documents
    assert verify_receipt(result) == ()


def test_earlier_blur_and_undated_columns_limit_first_breach_claim() -> None:
    earlier = replace(
        column("c1", 0), points=(), gaps=(EvidenceGap("blurred_plot", "Unreadable plot", "c1"),)
    )
    result = run((earlier, column("c2", 15, deteriorating=True)))
    assert result.breaches[0].first_observed_for_level
    assert result.breaches[0].earlier_breach_not_excluded
    undated = replace(column("c3", 40), timestamp=None)
    result = run((column("c2", 15, deteriorating=True), undated))
    assert result.breaches[0].earlier_breach_not_excluded
    assert any(gap.code == "missing_timestamp" for gap in result.gaps)
    result = run((replace(column("c2", 15, deteriorating=True), timestamp=None),))
    assert result.breaches[0].observed_at is None
    assert not result.breaches[0].first_observed_for_level
    assert result.breaches[0].seconds_to_request is None


def test_later_blur_does_not_move_a_known_earlier_observation() -> None:
    later = replace(column("c3", 45), points=())
    result = run((column("c1", 0), column("c2", 15, deteriorating=True), later))
    assert not result.breaches[0].earlier_breach_not_excluded
    assert result.audits[2].calculated_total is None


def test_call_documentation_is_unknown_not_absent_care_and_not_nearest_match() -> None:
    result = run((column("c1", 15, deteriorating=True),))
    assert result.breaches[0].documented_request_at is None
    assert any(gap.code == "escalation_documentation_missing" for gap in result.gaps)
    unrelated = DocumentedEscalation("other", "c2", "clinical_review", "5" * 64, START)
    result = run((column("c1", 15, deteriorating=True), column("c2", 20)), (unrelated,))
    assert result.breaches[0].documentation_id is None
    unknown = replace(unrelated, column_id="c1", requested_at=None)
    result = run((column("c1", 15, deteriorating=True),), (unknown,))
    assert result.breaches[0].seconds_to_request is None
    assert any(gap.code == "escalation_time_unknown" for gap in result.gaps)


def test_negative_intervals_are_retained_as_conflicting_evidence() -> None:
    document = DocumentedEscalation(
        "early",
        "c1",
        "clinical_review",
        "5" * 64,
        START + timedelta(minutes=10),
        START + timedelta(minutes=5),
    )
    result = run((column("c1", 15, deteriorating=True),), (document,))
    assert result.breaches[0].seconds_to_request == -300
    assert result.breaches[0].seconds_request_to_attendance == -300
    assert {gap.code for gap in result.gaps} >= {
        "request_precedes_observation",
        "attendance_precedes_request",
    }


def test_receipt_detects_forged_breach_flags_and_omitted_gaps() -> None:
    result = run((column("c1", 15, deteriorating=True),))
    event = replace(result.breaches[0], first_observed_for_level=False)
    forged = replace(result, breaches=(event,))
    assert verify_receipt(forged)
    with pytest.raises(ValueError, match="breach claims"):
        receipt_json(forged)
    assert verify_receipt(replace(result, gaps=()))


def test_receipt_export_binds_source_policy_implementation_and_serialized_values() -> None:
    result = run((column("c1", 0),))
    raw = receipt_json(result)
    payload: object = json.loads(raw)
    assert is_object(payload)
    checksum = payload.pop("receipt_sha256")
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    assert checksum == hashlib.sha256(canonical.encode()).hexdigest()
    assert "8e82d963f4e11bd9b5e1968bae2aca7414ca05f74eab5eca178549eae14c5f68" in raw
    assert '"clinical_use": false' in raw
    assert '"available_at": null' in raw
    sago = run(
        (column("c1", 15, deteriorating=True),), context=ChartContext(SAGO_PROFILE, True, True)
    )
    assert all(event.response_level == "nurse_in_charge" for event in sago.breaches)
    assert all(audit.calculated_total is None for audit in sago.audits)
    assert "NSW-PD2025_014" in receipt_json(sago)
    unknown = run((column("c1", 0),), context=ChartContext("unknown-profile"))
    assert unknown.audits[0].score_status == "withheld"
    assert '"rule_source_snapshots": []' in receipt_json(unknown)


def test_duplicate_time_preserves_all_columns_and_conflicting_links_are_rejected() -> None:
    c1, c2 = column("c1", 15, deteriorating=True), column("c2", 15, deteriorating=True)
    result = run((c1, c2))
    assert all(event.first_observed_for_level for event in result.breaches)
    assert any(gap.code == "duplicate_observation_time" for gap in result.gaps)
    with pytest.raises(ValueError, match="duplicate observation"):
        run((c1, c1))
    record = DocumentedEscalation("call", "c1", "clinical_review", "5" * 64, START)
    with pytest.raises(ValueError, match="multiple escalation"):
        run((c1,), (record, record))
    with pytest.raises(ValueError, match="unknown observation"):
        run((c2,), (record,))


@given(st.permutations((0, 1, 2)), st.integers(min_value=-10000, max_value=10000))
def test_permuting_columns_and_shifting_known_times_preserves_temporal_claims(
    order: list[int],
    shift: int,
) -> None:
    columns = (
        column("c1", 0),
        column("c2", 15, deteriorating=True),
        column("c3", 30, deteriorating=True),
    )
    expected = run(columns).breaches
    shifted = tuple(
        replace(columns[index], timestamp=START + timedelta(minutes=(0, 15, 30)[index] + shift))
        for index in order
    )
    observed = run(shifted).breaches
    assert [(event.column_id, event.first_observed_for_level) for event in observed] == [
        (event.column_id, event.first_observed_for_level) for event in expected
    ]
    for event, original in zip(observed, expected, strict=True):
        assert event.observed_at is not None
        assert original.observed_at is not None
        assert event.observed_at - original.observed_at == timedelta(minutes=shift)


def test_offsets_are_compared_as_instants() -> None:
    earlier = column("c1", 15, deteriorating=True)
    later = replace(
        column("c2", 30, deteriorating=True),
        timestamp=(START + timedelta(minutes=30)).astimezone(UTC),
    )
    events = run((later, earlier)).breaches
    assert events[0].column_id == "c1"
    assert events[0].first_observed_for_level
    assert not events[1].first_observed_for_level


def test_missing_sedation_and_unlocated_source_gap_can_conceal_earlier_criteria() -> None:
    first = column("c1", 0)
    first = replace(
        first, points=tuple(point for point in first.points if point.vital != "sedation")
    )
    result = run((first, column("c2", 15, deteriorating=True)))
    assert result.audits[0].calculated_total == 0
    assert result.breaches[0].earlier_breach_not_excluded
    result = audit_columns(
        (column("c1", 15, deteriorating=True),),
        CONTEXT,
        source_sha256=SHA,
        template_id="synthetic-obs-v1",
        width=100,
        height=100,
        extraction_gaps=(EvidenceGap("missing_column", "An unlocated column is unreadable."),),
    )
    assert result.breaches[0].earlier_breach_not_excluded
    assert verify_receipt(result) == ()


def test_dst_fold_substitution_is_not_equal_source_evidence() -> None:
    source_time = datetime(2030, 4, 7, 2, 30, tzinfo=ZoneInfo("Australia/Sydney"), fold=0)
    alternate = source_time.replace(fold=1)
    assert source_time.astimezone(UTC) != alternate.astimezone(UTC)
    source = replace(column("c1", 15, deteriorating=True), timestamp=source_time)
    result = run((source,))
    with pytest.raises(ValueError, match="timestamp differs"):
        replace(result, breaches=(replace(result.breaches[0], observed_at=alternate),))


def test_no_columns_does_not_imply_a_normal_chart() -> None:
    result = run(())
    assert any(gap.code == "no_observation_columns" for gap in result.gaps)
    assert verify_receipt(result) == ()


def test_equality_overriding_audit_cannot_export_a_forged_total() -> None:
    class ForgedAudit(ColumnAudit):
        __slots__ = ()

        def __eq__(self, _other: object) -> bool:
            return True

    result = run((column("c1", 0),))
    original = result.audits[0]
    assert original.calculated_total == 0
    components = (replace(original.components[0], score=4), *original.components[1:])
    with pytest.raises(ValueError, match="must be a concrete ColumnAudit"):
        # Previously, this self-consistent but false audit compared equal to the
        # re-derived total zero and receipt_json exported its invented total four.
        ForgedAudit(
            original.column_id,
            "complete",
            4,
            original.written_total,
            4,
            components,
            original.triggers,
            original.gaps,
        )


def test_reverification_rejects_self_consistent_audit_that_disagrees_with_observations() -> None:
    result = run((column("c1", 0),))
    original = result.audits[0]
    components = (replace(original.components[0], score=4), *original.components[1:])
    forged = replace(original, components=components, calculated_total=4, discrepancy=4)
    changed = replace(result, audits=(forged,))
    assert verify_receipt(changed) == (
        "column audits do not match the preserved observations and rule profile",
    )
    with pytest.raises(ValueError, match="column audits do not match"):
        receipt_json(changed)


@pytest.mark.parametrize("entry_point", ["timing", "receipt_admission", "receipt_export"])
def test_unchecked_audit_subclass_is_rejected_at_public_boundaries(entry_point: str) -> None:
    class UncheckedAudit(ColumnAudit):
        __slots__ = ()

        def __eq__(self, _other: object) -> bool:
            return True

    result = run((column("c1", 0),))
    original = result.audits[0]
    forged = object.__new__(UncheckedAudit)
    for item in fields(original):
        object.__setattr__(forged, item.name, getattr(original, item.name))
    object.__setattr__(forged, "calculated_total", 4)
    object.__setattr__(forged, "discrepancy", 4)
    object.__setattr__(
        forged,
        "components",
        (replace(original.components[0], score=4), *original.components[1:]),
    )
    if entry_point == "timing":
        with pytest.raises(ValueError, match="must be a concrete ColumnAudit"):
            compare_response_times(result.columns, (forged,), result.context, ())
    elif entry_point == "receipt_admission":
        with pytest.raises(ValueError, match="must be a concrete ColumnAudit"):
            replace(result, audits=(forged,))
    else:
        object.__setattr__(result, "audits", (forged,))
        with pytest.raises(ValueError, match="must be a concrete ColumnAudit"):
            receipt_json(result)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("schema_version", "99"),
        ("qualification", "clinical-qualification-claimed"),
        ("clinical_use", True),
        ("network_used", True),
        ("contextual_trigger_coverage", "complete"),
    ],
)
def test_export_rechecks_fixed_capability_fields_after_constructor_bypass(
    field: str, value: object
) -> None:
    result = run((column("c1", 0),))
    object.__setattr__(result, field, value)
    with pytest.raises(ValueError, match="fixed capability"):
        receipt_json(result)


@pytest.mark.parametrize("record_kind", ["breach", "timing"])
def test_export_cannot_remove_authorised_review_requirement(record_kind: str) -> None:
    record = DocumentedEscalation(
        "review",
        "c1",
        "clinical_review",
        "5" * 64,
        START + timedelta(minutes=20),
        START + timedelta(minutes=25),
    )
    result = run((column("c1", 15, deteriorating=True),), (record,))
    target = result.breaches[0] if record_kind == "breach" else result.response_timings[0]
    object.__setattr__(target, "requires_authorised_review", False)
    with pytest.raises(ValueError, match="requires authorised review"):
        receipt_json(result)


@pytest.mark.parametrize("field", ["recorded_at", "available_at"])
def test_export_cannot_populate_unestablished_evidence_clocks(field: str) -> None:
    result = run((column("c1", 0),))
    object.__setattr__(result.columns[0], field, START)
    with pytest.raises(ValueError, match="clocks remain unknown"):
        receipt_json(result)
