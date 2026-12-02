"""Independent synthetic boundaries for the pinned observation-chart rule profiles."""

from __future__ import annotations

from dataclasses import replace

import pytest
from hypothesis import given
from hypothesis import strategies as st

from adapters.obs_chart_evidence.models import (
    UNITS,
    ChartContext,
    ColumnAudit,
    EvidenceGap,
    ObservationColumn,
    SourceRegion,
    Vital,
    VitalObservationPoint,
)
from adapters.obs_chart_evidence.rules import evaluate_column

REGION = SourceRegion("b" * 64, 10, 10, 20, 20)
QADDS = ChartContext("qadds-sw150-v6-default120", True, True, "default120")
SAGO = ChartContext("sago-smr110010-061125", True, True)


def _point(vital: Vital, lower: float, upper: float | None = None) -> VitalObservationPoint:
    return VitalObservationPoint(
        vital,
        UNITS[vital],
        REGION,
        float(lower),
        float(lower if upper is None else upper),
        method="structured_synthetic",
    )


def _consciousness(category: str) -> VitalObservationPoint:
    return VitalObservationPoint("consciousness", "ACVPU", REGION, category=category)


def _column(
    *changed: VitalObservationPoint,
    omit: frozenset[Vital] = frozenset(),
    written: int | None = 0,
    mode: str | None = "RA",
    gaps: tuple[EvidenceGap, ...] = (),
) -> ObservationColumn:
    points = (
        _point("rr", 16),
        _point("spo2", 98),
        _point("oxygen_flow", 0),
        _point("sbp", 120),
        _point("hr", 80),
        _point("temperature", 37),
        _consciousness("A"),
        _point("sedation", 0),
    )
    values = {point.vital: point for point in points}
    values.update({point.vital: point for point in changed})
    return ObservationColumn(
        "c0",
        tuple(point for vital, point in values.items() if vital not in omit),
        written_total=written,
        oxygen_mode=mode,
        gaps=gaps,
    )


def _score(audit: ColumnAudit, vital: Vital) -> tuple[int | None, bool]:
    component = next(item for item in audit.components if item.vital == vital)
    return component.score, component.emergency


@pytest.mark.parametrize(
    ("vital", "value", "score", "emergency"),
    [
        ("rr", 8, None, True),
        ("rr", 9, 1, False),
        ("rr", 12, 1, False),
        ("rr", 13, 0, False),
        ("rr", 20, 0, False),
        ("rr", 21, 1, False),
        ("rr", 24, 1, False),
        ("rr", 25, 2, False),
        ("rr", 29, 2, False),
        ("rr", 30, 3, False),
        ("rr", 34, 3, False),
        ("rr", 35, None, True),
        ("spo2", 84, 3, False),
        ("spo2", 85, 2, False),
        ("spo2", 89, 2, False),
        ("spo2", 90, 1, False),
        ("spo2", 94, 1, False),
        ("spo2", 95, 0, False),
        ("sbp", 89, None, True),
        ("sbp", 90, 2, False),
        ("sbp", 99, 2, False),
        ("sbp", 100, 1, False),
        ("sbp", 109, 1, False),
        ("sbp", 110, 0, False),
        ("sbp", 159, 0, False),
        ("sbp", 160, 1, False),
        ("sbp", 169, 1, False),
        ("sbp", 170, 2, False),
        ("sbp", 199, 2, False),
        ("sbp", 200, None, True),
        ("hr", 39, None, True),
        ("hr", 40, 2, False),
        ("hr", 49, 2, False),
        ("hr", 50, 0, False),
        ("hr", 99, 0, False),
        ("hr", 100, 1, False),
        ("hr", 109, 1, False),
        ("hr", 110, 2, False),
        ("hr", 129, 2, False),
        ("hr", 130, 3, False),
        ("hr", 139, 3, False),
        ("hr", 140, None, True),
        ("temperature", 34, 3, False),
        ("temperature", 34.1, 2, False),
        ("temperature", 35, 2, False),
        ("temperature", 35.1, 1, False),
        ("temperature", 36, 1, False),
        ("temperature", 36.1, 0, False),
        ("temperature", 37.9, 0, False),
        ("temperature", 38, 1, False),
        ("temperature", 38.4, 1, False),
        ("temperature", 38.5, 2, False),
    ],
)
def test_qadds_numeric_boundary(
    vital: Vital, value: float, score: int | None, emergency: bool
) -> None:
    result = evaluate_column(_column(_point(vital, value)), QADDS)
    assert _score(result, vital) == (score, emergency)
    if emergency:
        assert result.score_status == "emergency"
        assert result.calculated_total is None
        assert any(item.response_level == "rapid_response" for item in result.triggers)


@pytest.mark.parametrize(
    ("category", "score", "emergency"),
    [
        ("A", 0, False),
        ("V", 1, False),
        ("C", 4, False),
        ("P", None, True),
        ("U", None, True),
    ],
)
def test_qadds_consciousness(category: str, score: int | None, emergency: bool) -> None:
    result = evaluate_column(_column(_consciousness(category)), QADDS)
    assert _score(result, "consciousness") == (score, emergency)


@pytest.mark.parametrize(
    ("flow", "score"),
    [
        (0, 0),
        (1.999, 0),
        (2, 1),
        (5, 1),
        (5.001, 2),
        (11, 2),
        (11.001, 3),
    ],
)
def test_qadds_oxygen_flow_boundaries(flow: float, score: int) -> None:
    result = evaluate_column(_column(_point("oxygen_flow", flow), mode="NP"), QADDS)
    assert _score(result, "oxygen_flow") == (score, False)


@pytest.mark.parametrize("mode", ["HF", "NIV"])
@pytest.mark.parametrize(
    ("fio2", "score"),
    [
        (21, 0),
        (27.999, 0),
        (28, 1),
        (40, 1),
        (40.001, 2),
        (50, 2),
        (50.001, 3),
    ],
)
def test_qadds_high_flow_uses_fio2(mode: str, fio2: float, score: int) -> None:
    result = evaluate_column(_column(_point("fio2", fio2), mode=mode), QADDS)
    assert _score(result, "fio2") == (score, False)
    assert len(result.components) == 7
    assert not any(item.vital == "oxygen_flow" for item in result.components)


@pytest.mark.parametrize(
    ("rr", "spo2", "consciousness", "total", "level", "minutes"),
    [
        (16, 98, "A", 0, None, None),
        (22, 98, "A", 1, "team_leader", None),
        (31, 98, "A", 3, "team_leader", None),
        (16, 98, "C", 4, "clinical_review", 30),
        (22, 98, "C", 5, "clinical_review", 30),
        (26, 98, "C", 6, "senior_review", 30),
        (31, 98, "C", 7, "senior_review", 30),
        (31, 92, "C", 8, "rapid_response", None),
    ],
)
def test_qadds_aggregate_responses(
    rr: float,
    spo2: float,
    consciousness: str,
    total: int,
    level: str | None,
    minutes: int | None,
) -> None:
    result = evaluate_column(
        _column(_point("rr", rr), _point("spo2", spo2), _consciousness(consciousness)), QADDS
    )
    assert result.calculated_total == total
    assert result.score_status == "complete"
    assert result.discrepancy == total
    assert len(result.triggers) == int(level is not None)
    if level is not None:
        assert result.triggers[0].response_level == level
        assert result.triggers[0].review_within_minutes == minutes


def test_qadds_finds_independently_specified_under_score() -> None:
    column = _column(
        _point("rr", 28),
        _point("spo2", 92),
        _point("oxygen_flow", 4),
        _point("sbp", 100),
        _point("hr", 115),
        _point("temperature", 38.2),
        _consciousness("C"),
        written=3,
        mode="NP",
    )
    result = evaluate_column(column, QADDS)
    assert result.calculated_total == 12
    assert result.written_total == 3
    assert result.discrepancy == 9
    assert [item.response_level for item in result.triggers] == ["rapid_response"]


@pytest.mark.parametrize(
    "missing", ["rr", "spo2", "oxygen_flow", "sbp", "hr", "temperature", "consciousness"]
)
def test_qadds_does_not_zero_fill_missing_components(missing: Vital) -> None:
    result = evaluate_column(_column(omit=frozenset({missing})), QADDS)
    assert result.score_status == "incomplete"
    assert result.calculated_total is None
    assert result.discrepancy is None
    assert _score(result, missing) == (None, False)
    assert any(gap.code == "missing_vital" and gap.vital == missing for gap in result.gaps)


def test_qadds_preserves_independent_emergency_with_incomplete_column() -> None:
    result = evaluate_column(
        _column(_point("rr", 36), omit=frozenset({"hr", "temperature"})), QADDS
    )
    assert result.score_status == "emergency"
    assert result.calculated_total is None
    assert result.discrepancy is None
    assert len(result.triggers) == 1
    assert result.triggers[0].response_level == "rapid_response"
    assert {gap.vital for gap in result.gaps if gap.code == "missing_vital"} == {
        "hr",
        "temperature",
    }


def test_qadds_incomplete_subtotal_does_not_become_an_exact_aggregate() -> None:
    result = evaluate_column(
        _column(_consciousness("C"), _point("rr", 31), _point("spo2", 83), omit=frozenset({"hr"})),
        QADDS,
    )
    assert result.score_status == "incomplete"
    assert not result.triggers
    assert result.calculated_total is None


def test_qadds_missing_written_score_is_not_an_arithmetic_error() -> None:
    result = evaluate_column(_column(_point("rr", 26), written=None), QADDS)
    assert result.calculated_total == 2
    assert result.discrepancy is None
    assert any(gap.code == "written_total_missing" for gap in result.gaps)


@pytest.mark.parametrize(
    ("vital", "low", "high"),
    [
        ("rr", 9, 24),
        ("rr", 5, 40),
        ("sbp", 90, 199),
        ("hr", 40, 129),
        ("temperature", 35.1, 38.4),
    ],
)
def test_intervals_with_equal_endpoint_scores_can_cross_other_bands(
    vital: Vital, low: float, high: float
) -> None:
    result = evaluate_column(_column(_point(vital, low, high)), QADDS)
    assert result.score_status == "incomplete"
    assert _score(result, vital) == (None, False)
    assert any(gap.code == "uncertain_interval" and gap.region == REGION for gap in result.gaps)


@pytest.mark.parametrize(
    ("vital", "low", "high", "score"),
    [
        ("rr", 13, 20, 0),
        ("sbp", 110, 159, 0),
        ("temperature", 34.1, 35, 2),
        ("oxygen_flow", 2, 5, 1),
    ],
)
def test_interval_is_scoreable_when_every_admissible_value_agrees(
    vital: Vital, low: float, high: float, score: int
) -> None:
    result = evaluate_column(_column(_point(vital, low, high), mode="NP"), QADDS)
    assert _score(result, vital) == (score, False)
    assert result.score_status == "complete"


@pytest.mark.parametrize(
    ("vital", "value"),
    [
        ("temperature", 34.05),
        ("temperature", 35.000001),
        ("rr", 12.5),
        ("sbp", 99.5),
    ],
)
def test_unsupported_precision_abstains_without_rounding(vital: Vital, value: float) -> None:
    result = evaluate_column(_column(_point(vital, value)), QADDS)
    assert result.score_status == "incomplete"
    assert any(gap.code == "unsupported_precision" and gap.vital == vital for gap in result.gaps)


@pytest.mark.parametrize(
    ("sedation", "level", "minutes"), [(2, "clinical_review", 15), (3, "rapid_response", None)]
)
def test_sedation_is_a_separate_trigger(sedation: float, level: str, minutes: int | None) -> None:
    result = evaluate_column(_column(_point("sedation", sedation)), QADDS)
    assert result.calculated_total == 0
    assert len(result.components) == 7
    assert not any(item.vital == "sedation" for item in result.components)
    assert result.triggers[0].response_level == level
    assert result.triggers[0].review_within_minutes == minutes
    if minutes is not None:
        assert result.triggers[0].timing_basis == "observation"


def test_missing_or_ambiguous_sedation_does_not_change_seven_component_total() -> None:
    missing = evaluate_column(_column(omit=frozenset({"sedation"})), QADDS)
    uncertain = evaluate_column(_column(_point("sedation", 2, 3)), QADDS)
    assert missing.calculated_total == uncertain.calculated_total == 0
    assert any(gap.code == "sedation_not_available" for gap in missing.gaps)
    assert any(
        gap.code == "uncertain_interval" and gap.vital == "sedation" for gap in uncertain.gaps
    )
    assert not missing.triggers
    assert not uncertain.triggers


@pytest.mark.parametrize("mode", [None, "RA", "HF", "NIV"])
def test_unresolved_oxygen_context_cannot_be_scored(mode: str | None) -> None:
    result = evaluate_column(_column(_point("oxygen_flow", 6), mode=mode), QADDS)
    assert result.score_status == "incomplete"
    assert result.calculated_total is None
    assert result.gaps


def test_non_rebreather_is_an_emergency_without_a_numeric_flow() -> None:
    result = evaluate_column(_column(omit=frozenset({"oxygen_flow"}), mode="NRM"), QADDS)
    assert _score(result, "oxygen_flow") == (None, True)
    assert result.score_status == "emergency"
    assert result.calculated_total is None
    assert result.triggers[0].response_level == "rapid_response"


@pytest.mark.parametrize(
    ("vital", "mode", "low", "high"),
    [
        ("oxygen_flow", "NP", 1.9, 2),
        ("oxygen_flow", "FM", 5, 5.01),
        ("oxygen_flow", "NP", 11, 11.01),
        ("fio2", "HF", 27.9, 28),
        ("fio2", "NIV", 40, 40.01),
        ("fio2", "HF", 50, 50.01),
    ],
)
def test_oxygen_intervals_crossing_inclusive_boundaries_abstain(
    vital: Vital, mode: str, low: float, high: float
) -> None:
    result = evaluate_column(_column(_point(vital, low, high), mode=mode), QADDS)
    assert result.score_status == "incomplete"
    assert _score(result, vital) == (None, False)
    assert any(gap.code == "uncertain_interval" and gap.vital == vital for gap in result.gaps)


@pytest.mark.parametrize(
    ("vital", "value", "level"),
    [
        ("rr", 5, "rapid_response"),
        ("rr", 6, "nurse_in_charge"),
        ("rr", 10, "nurse_in_charge"),
        ("rr", 11, None),
        ("rr", 24, None),
        ("rr", 25, "nurse_in_charge"),
        ("rr", 29, "nurse_in_charge"),
        ("rr", 30, "rapid_response"),
        ("spo2", 90, "rapid_response"),
        ("spo2", 91, "nurse_in_charge"),
        ("spo2", 95, "nurse_in_charge"),
        ("spo2", 96, None),
        ("sbp", 90, "rapid_response"),
        ("sbp", 91, "nurse_in_charge"),
        ("sbp", 99, "nurse_in_charge"),
        ("sbp", 100, None),
        ("sbp", 179, None),
        ("sbp", 180, "nurse_in_charge"),
        ("sbp", 199, "nurse_in_charge"),
        ("sbp", 200, "rapid_response"),
        ("hr", 40, "rapid_response"),
        ("hr", 41, "nurse_in_charge"),
        ("hr", 50, "nurse_in_charge"),
        ("hr", 51, None),
        ("hr", 119, None),
        ("hr", 120, "nurse_in_charge"),
        ("hr", 139, "nurse_in_charge"),
        ("hr", 140, "rapid_response"),
        ("temperature", 35.5, "nurse_in_charge"),
        ("temperature", 35.6, None),
        ("temperature", 38.4, None),
        ("temperature", 38.5, "nurse_in_charge"),
    ],
)
def test_sago_thresholds_and_consultation_semantics(
    vital: Vital, value: float, level: str | None
) -> None:
    result = evaluate_column(_column(_point(vital, value), written=None), SAGO)
    assert result.score_status == "not_applicable"
    assert result.calculated_total is result.discrepancy is None
    assert result.components == ()
    assert [item.response_level for item in result.triggers] == ([] if level is None else [level])
    assert all(item.review_within_minutes is None for item in result.triggers)


@pytest.mark.parametrize(
    ("category", "level"),
    [
        ("A", None),
        ("C", "nurse_in_charge"),
        ("V", "nurse_in_charge"),
        ("P", "rapid_response"),
        ("U", "rapid_response"),
    ],
)
def test_sago_acvpu(category: str, level: str | None) -> None:
    result = evaluate_column(_column(_consciousness(category)), SAGO)
    assert [item.response_level for item in result.triggers] == ([] if level is None else [level])


def test_sago_never_reuses_qadds_oxygen_or_sedation_scoring() -> None:
    result = evaluate_column(
        _column(_point("oxygen_flow", 15), _point("sedation", 3), mode="NRM", written=8), SAGO
    )
    assert not result.triggers
    assert result.calculated_total is result.discrepancy is None
    codes = {gap.code for gap in result.gaps}
    assert {
        "contextual_trigger_coverage",
        "sedation_not_qualified",
        "total_not_applicable",
    } <= codes


def test_sago_incomplete_data_retains_known_trigger_and_declares_gaps() -> None:
    result = evaluate_column(_column(_point("rr", 32), omit=frozenset({"hr"})), SAGO)
    assert [item.response_level for item in result.triggers] == ["rapid_response"]
    assert any(gap.code == "missing_vital" and gap.vital == "hr" for gap in result.gaps)


def test_sago_non_monotone_interval_does_not_invent_a_red_trigger() -> None:
    result = evaluate_column(_column(_point("sbp", 80, 210)), SAGO)
    assert not result.triggers
    assert any(gap.code == "uncertain_interval" and gap.vital == "sbp" for gap in result.gaps)


@pytest.mark.parametrize(
    "context",
    [
        ChartContext("unrecognised", True, True, "default120"),
        replace(QADDS, adult_scope_confirmed=False),
        replace(QADDS, standard_criteria_confirmed=False),
        replace(QADDS, bp_reference=None),
        replace(QADDS, bp_reference="target140"),
        replace(SAGO, adult_scope_confirmed=False),
        replace(SAGO, standard_criteria_confirmed=False),
    ],
)
def test_unconfirmed_applicability_withholds_entire_audit(context: ChartContext) -> None:
    existing = EvidenceGap("blurred", "Synthetic plot is unreadable.", "c0", "hr", REGION)
    result = evaluate_column(_column(_point("rr", 40), gaps=(existing,)), context)
    assert result.score_status == "withheld"
    assert result.calculated_total is result.discrepancy is None
    assert not result.components
    assert not result.triggers
    assert existing in result.gaps
    assert any(gap.code == "applicability_unconfirmed" for gap in result.gaps)


@given(written=st.integers(min_value=0, max_value=99))
def test_written_total_cannot_change_extracted_score_or_triggers(written: int) -> None:
    column = _column(_point("rr", 28), _point("hr", 115), written=written)
    result = evaluate_column(column, QADDS)
    assert result.calculated_total == 4
    assert result.discrepancy == 4 - written
    assert [item.response_level for item in result.triggers] == ["clinical_review"]
    assert column.written_total == written


@given(points=st.permutations(_column().points))
def test_observation_order_does_not_affect_audit(points: list[VitalObservationPoint]) -> None:
    column = _column()
    assert evaluate_column(replace(column, points=tuple(points)), QADDS) == evaluate_column(
        column, QADDS
    )
