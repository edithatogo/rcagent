"""Synthetic checks of clock origins and qualified, descriptive review targets."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from adapters.obs_chart_evidence.models import (
    UNITS,
    ChartContext,
    DocumentedEscalation,
    ObservationColumn,
    ResponseLevel,
    ResponseTimingComparison,
    SourceRegion,
    Vital,
    VitalObservationPoint,
)
from adapters.obs_chart_evidence.rules import evaluate_column
from adapters.obs_chart_evidence.timing import compare_response_times

BASE = datetime(2026, 1, 1, 10, tzinfo=UTC)
REGION = SourceRegion("b" * 64, 0, 0, 10, 10)
QADDS = ChartContext("qadds-sw150-v6-default120", True, True, "default120")
SAGO = ChartContext("sago-smr110010-061125", True, True)


def _point(vital: Vital, value: float) -> VitalObservationPoint:
    return VitalObservationPoint(vital, UNITS[vital], REGION, value, value)


def _column(
    *,
    timestamp: datetime | None = BASE,
    sedation: float = 0,
    rr: float = 26,
    hr: float = 115,
    consciousness: str = "A",
) -> ObservationColumn:
    return ObservationColumn(
        "column",
        (
            _point("rr", rr),
            _point("hr", hr),
            _point("spo2", 98),
            _point("oxygen_flow", 0),
            _point("sbp", 120),
            _point("temperature", 37),
            _point("sedation", sedation),
            VitalObservationPoint("consciousness", "ACVPU", REGION, category=consciousness),
        ),
        timestamp,
        written_total=4,
        oxygen_mode="RA",
    )


def _document(
    *,
    request: datetime | None = BASE + timedelta(minutes=20),
    attendance: datetime | None = BASE + timedelta(minutes=30),
    level: ResponseLevel = "clinical_review",
    evidence_id: str = "review",
) -> DocumentedEscalation:
    return DocumentedEscalation(evidence_id, "column", level, "c" * 64, request, attendance)


def _compare(
    column: ObservationColumn,
    context: ChartContext,
    document: DocumentedEscalation,
) -> ResponseTimingComparison:
    return compare_response_times(
        (column,),
        (evaluate_column(column, context),),
        context,
        (document,),
    )[0]


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [(1799, "within_target"), (1800, "within_target"), (1801, "exceeds_target")],
)
def test_qadds_thirty_minute_target_boundaries(seconds: int, expected: str) -> None:
    result = _compare(_column(), QADDS, _document(attendance=BASE + timedelta(seconds=seconds)))
    assert result.target_minutes == 30
    assert result.timing_basis == "observation"
    assert result.start_at == BASE
    assert result.elapsed_seconds == seconds
    assert result.status == expected
    assert result.requires_authorised_review is True


def test_qadds_does_not_restart_the_window_at_a_later_request() -> None:
    result = _compare(
        _column(),
        QADDS,
        _document(request=BASE + timedelta(minutes=20), attendance=BASE + timedelta(minutes=31)),
    )
    assert result.elapsed_seconds == 31 * 60
    assert result.status == "exceeds_target"


def test_sago_uses_explicit_request_without_inventing_a_review_trigger() -> None:
    column = _column()
    audit = evaluate_column(column, SAGO)
    assert {item.response_level for item in audit.triggers} == {"nurse_in_charge"}
    document = _document(
        request=BASE + timedelta(minutes=20), attendance=BASE + timedelta(minutes=49)
    )
    result = compare_response_times((column,), (audit,), SAGO, (document,))[0]
    assert result.target_minutes == 30
    assert result.timing_basis == "request"
    assert result.start_at == document.requested_at
    assert result.elapsed_seconds == 29 * 60
    assert result.status == "within_target"
    assert {item.response_level for item in audit.triggers} == {"nurse_in_charge"}


@pytest.mark.parametrize(
    ("seconds", "expected"), [(1800, "within_target"), (1801, "exceeds_target")]
)
def test_sago_attendance_target_boundary(seconds: int, expected: str) -> None:
    result = _compare(
        _column(), SAGO, _document(request=BASE, attendance=BASE + timedelta(seconds=seconds))
    )
    assert result.status == expected


def test_qadds_selects_stricter_sedation_target_for_same_review_category() -> None:
    column = _column(sedation=2)
    audit = evaluate_column(column, QADDS)
    assert {trigger.review_within_minutes for trigger in audit.triggers} == {15, 30}
    result = _compare(
        column,
        QADDS,
        _document(request=BASE + timedelta(minutes=5), attendance=BASE + timedelta(minutes=16)),
    )
    assert result.target_minutes == 15
    assert result.status == "exceeds_target"


def test_qadds_senior_review_has_thirty_minute_observation_target() -> None:
    result = _compare(
        _column(hr=80, consciousness="C"),
        QADDS,
        _document(level="senior_review", attendance=BASE + timedelta(minutes=30)),
    )
    assert result.target_minutes == 30
    assert result.timing_basis == "observation"
    assert result.status == "within_target"


@pytest.mark.parametrize(
    "context",
    [
        replace(QADDS, adult_scope_confirmed=False),
        replace(QADDS, standard_criteria_confirmed=False),
        replace(QADDS, bp_reference=None),
        replace(SAGO, adult_scope_confirmed=False),
        replace(SAGO, standard_criteria_confirmed=False),
        ChartContext("unsupported-profile", True, True, "default120"),
    ],
)
def test_unconfirmed_context_has_no_numeric_target(context: ChartContext) -> None:
    result = _compare(_column(), context, _document())
    assert result.target_minutes is None
    assert result.timing_basis == "not_specified"
    assert result.start_at is result.elapsed_seconds is None
    assert result.status == "unknown_target"
    assert result.attended_at == BASE + timedelta(minutes=30)


@pytest.mark.parametrize("context", [QADDS, SAGO])
@pytest.mark.parametrize("level", ["rapid_response", "team_leader", "nurse_in_charge"])
def test_no_universal_numeric_target_is_invented(
    context: ChartContext, level: ResponseLevel
) -> None:
    result = _compare(_column(rr=35), context, _document(level=level))
    assert result.target_minutes is result.elapsed_seconds is None
    assert result.status == "unknown_target"


def test_qadds_does_not_assign_a_target_without_the_matching_criterion() -> None:
    result = _compare(_column(rr=16, hr=80), QADDS, _document())
    assert result.status == "unknown_target"


def test_qadds_does_not_substitute_request_for_missing_observation_time() -> None:
    result = _compare(_column(timestamp=None), QADDS, _document())
    assert result.target_minutes == 30
    assert result.status == "unknown_time"
    assert result.start_at is result.elapsed_seconds is None


def test_sago_request_target_remains_measurable_without_observation_time() -> None:
    result = _compare(_column(timestamp=None), SAGO, _document())
    assert result.elapsed_seconds == 10 * 60
    assert result.status == "within_target"


def test_sago_does_not_substitute_observation_for_missing_request_time() -> None:
    result = _compare(_column(), SAGO, _document(request=None))
    assert result.target_minutes == 30
    assert result.status == "unknown_time"
    assert result.start_at is result.elapsed_seconds is None


@pytest.mark.parametrize("context", [QADDS, SAGO])
def test_missing_attendance_remains_unknown(context: ChartContext) -> None:
    result = _compare(_column(), context, _document(attendance=None))
    assert result.status == "unknown_time"
    assert result.attended_at is result.elapsed_seconds is None


@pytest.mark.parametrize("context", [QADDS, SAGO])
def test_negative_intervals_remain_conflicts(context: ChartContext) -> None:
    result = _compare(
        _column(), context, _document(request=BASE, attendance=BASE - timedelta(seconds=1))
    )
    assert result.elapsed_seconds == -1
    assert result.status == "conflicting_times"


@pytest.mark.parametrize("observation", [BASE, None])
def test_request_attendance_conflict_overrides_positive_or_unknown_observation_interval(
    observation: datetime | None,
) -> None:
    request = BASE + timedelta(hours=1)
    result = _compare(
        _column(timestamp=observation),
        QADDS,
        _document(request=request, attendance=BASE + timedelta(minutes=10)),
    )
    assert result.target_minutes == 30
    assert result.elapsed_seconds == (600 if observation is not None else None)
    assert result.requested_at == request
    assert result.status == "conflicting_times"


def test_request_attendance_conflict_remains_visible_without_numeric_rapid_target() -> None:
    request = BASE + timedelta(hours=1)
    result = _compare(
        _column(rr=35),
        QADDS,
        _document(level="rapid_response", request=request, attendance=BASE + timedelta(minutes=10)),
    )
    assert result.target_minutes is result.elapsed_seconds is None
    assert result.timing_basis == "not_specified"
    assert result.requested_at == request
    assert result.status == "conflicting_times"


def test_dst_fold_is_compared_as_instants() -> None:
    zone = ZoneInfo("Australia/Sydney")
    request = datetime(2026, 4, 5, 2, 45, tzinfo=zone, fold=0)
    attendance = datetime(2026, 4, 5, 2, 15, tzinfo=zone, fold=1)
    result = _compare(_column(), SAGO, _document(request=request, attendance=attendance))
    assert result.elapsed_seconds == 1800
    assert result.status == "within_target"


def test_each_document_is_compared_in_stable_order() -> None:
    column = _column()
    audit = evaluate_column(column, SAGO)
    documents = (
        _document(evidence_id="z-review"),
        _document(evidence_id="a-rapid", level="rapid_response"),
    )
    first = compare_response_times((column,), (audit,), SAGO, documents)
    second = compare_response_times((column,), (audit,), SAGO, tuple(reversed(documents)))
    assert first == second
    assert [item.evidence_id for item in first] == ["a-rapid", "z-review"]
    assert len(first) == len(documents)


def test_no_document_means_no_invented_timing_comparison() -> None:
    column = _column()
    assert compare_response_times((column,), (evaluate_column(column, QADDS),), QADDS, ()) == ()


def test_tampered_audit_target_is_rejected() -> None:
    column = _column()
    audit = evaluate_column(column, QADDS)
    altered = replace(audit, triggers=(replace(audit.triggers[0], review_within_minutes=60),))
    with pytest.raises(ValueError, match="audits do not match"):
        compare_response_times((column,), (altered,), QADDS, (_document(),))


def test_missing_or_duplicate_audit_links_are_rejected() -> None:
    column = _column()
    audit = evaluate_column(column, QADDS)
    with pytest.raises(ValueError, match="exactly one audit"):
        compare_response_times((column,), (), QADDS, (_document(),))
    with pytest.raises(ValueError, match="exactly one audit"):
        compare_response_times((column,), (audit, audit), QADDS, (_document(),))


def test_duplicate_columns_are_rejected() -> None:
    column = _column()
    audit = evaluate_column(column, QADDS)
    with pytest.raises(ValueError, match="unique columns"):
        compare_response_times((column, column), (audit,), QADDS, (_document(),))


def test_document_with_unknown_column_is_rejected() -> None:
    column = _column()
    with pytest.raises(ValueError, match="unknown column"):
        compare_response_times(
            (column,),
            (evaluate_column(column, QADDS),),
            QADDS,
            (replace(_document(), column_id="other"),),
        )


def test_duplicate_document_identifiers_are_rejected() -> None:
    column = _column()
    with pytest.raises(ValueError, match="unique evidence identifiers"):
        compare_response_times(
            (column,), (evaluate_column(column, QADDS),), QADDS, (_document(), _document())
        )
