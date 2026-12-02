"""Pure, version-pinned factual chart rules for retrospective synthetic audits.

These rules establish charted criteria, never individual clinical necessity,
diagnosis, omitted care or culpability. See docs/adr/obs-chart-adapter.md for
source provenance, applicability and the deliberately incomplete trigger scope.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from .models import (
    ChartContext,
    ColumnAudit,
    ComponentScore,
    EvidenceGap,
    ObservationColumn,
    RuleTrigger,
    ScoreStatus,
    Vital,
    VitalObservationPoint,
    validate_record,
)

QADDS_PROFILE = "qadds-sw150-v6-default120"
SAGO_PROFILE = "sago-smr110010-061125"

_ScoreValue = int | Literal["E"]
_Bands = tuple[tuple[int | None, _ScoreValue], ...]

# Inclusive upper bounds on integer observations (temperature uses tenths).
# Queensland-authored SW150 v6.00, 09/2016, historical default-SBP-120 profile:
# https://delivery-cqucontenthub.stylelabs.cloud/api/public/content/TTPSS_Sim2_Scen1_Q-ADDS.pdf?v=ea0e96e3
# "E" is a separate emergency criterion, never a numeric score.
_QADDS_BANDS: dict[Vital, _Bands] = {
    "rr": ((8, "E"), (12, 1), (20, 0), (24, 1), (29, 2), (34, 3), (None, "E")),
    "spo2": ((84, 3), (89, 2), (94, 1), (None, 0)),
    "sbp": ((89, "E"), (99, 2), (109, 1), (159, 0), (169, 1), (199, 2), (None, "E")),
    "hr": ((39, "E"), (49, 2), (99, 0), (109, 1), (129, 2), (139, 3), (None, "E")),
    "temperature": ((340, 3), (350, 2), (360, 1), (379, 0), (384, 1), (None, 2)),
}

# SAGO SMR110010, imprint NH606512 061125; 0/1/2 are internal zone selectors,
# NOT additive scores. Numeric endpoints are corroborated by CEC designers:
# https://doi.org/10.1136/bmjqs-2014-002845
# https://www.cec.health.nsw.gov.au/__data/assets/pdf_file/0012/258699/NSW-Health-Standard-Adult-General-Observation-Chart.PDF
_SAGO_BANDS: dict[Vital, _Bands] = {
    "rr": ((5, 2), (10, 1), (24, 0), (29, 1), (None, 2)),
    "spo2": ((90, 2), (95, 1), (None, 0)),
    "sbp": ((90, 2), (99, 1), (179, 0), (199, 1), (None, 2)),
    "hr": ((40, 2), (50, 1), (119, 0), (139, 1), (None, 2)),
    "temperature": ((355, 1), (384, 0), (None, 1)),
}
_NUMERIC_VITALS: tuple[Vital, ...] = ("rr", "spo2", "sbp", "hr", "temperature")


def _gap(
    column: ObservationColumn,
    code: str,
    message: str,
    vital: Vital | None = None,
    point: VitalObservationPoint | None = None,
) -> EvidenceGap:
    return EvidenceGap(code, message, column.column_id, vital, point.region if point else None)


def _required_point(
    column: ObservationColumn,
    points: dict[Vital, VitalObservationPoint],
    vital: Vital,
    gaps: list[EvidenceGap],
) -> VitalObservationPoint | None:
    point = points.get(vital)
    if point is None:
        gaps.append(
            _gap(
                column, "missing_vital", "No readable observation; no value was substituted.", vital
            )
        )
    return point


def _discrete_outcome(
    column: ObservationColumn,
    point: VitalObservationPoint | None,
    bands: _Bands,
    gaps: list[EvidenceGap],
    *,
    scale: int = 1,
) -> _ScoreValue | None:
    """Accept only intervals wholly contained in one outcome, at source precision.

    Examine every intersecting band: equal endpoint scores do not suffice for
    non-monotone vital-sign bands. Decimal conversion checks precision without
    rounding an unqualified value across a threshold.
    """
    if point is None:
        return None
    if point.lower is None or point.upper is None:
        raise ValueError("numeric chart rules require numeric observation bounds")
    low, high = Decimal(str(point.lower)) * scale, Decimal(str(point.upper)) * scale
    if low != low.to_integral_value() or high != high.to_integral_value():
        gaps.append(
            _gap(
                column,
                "unsupported_precision",
                "Observation precision is unsupported by this pinned rule profile.",
                point.vital,
                point,
            )
        )
        return None
    outcomes: set[_ScoreValue] = set()
    start = 0
    for end, outcome in bands:
        if high >= start and (end is None or low <= end):
            outcomes.add(outcome)
        if end is None:
            break
        start = end + 1
    if len(outcomes) != 1:
        gaps.append(
            _gap(
                column,
                "uncertain_interval",
                "Admissible plotted values cross chart-rule outcomes; no point estimate was invented.",
                point.vital,
                point,
            )
        )
        return None
    return outcomes.pop()


def _component(vital: Vital, outcome: _ScoreValue | None) -> ComponentScore:
    suffix = (
        "unavailable" if outcome is None else "emergency" if outcome == "E" else f"score{outcome}"
    )
    return ComponentScore(
        vital,
        outcome if isinstance(outcome, int) else None,
        outcome == "E",
        f"qadds.{vital}.{suffix}",
    )


def _oxygen_component(
    column: ObservationColumn,
    points: dict[Vital, VitalObservationPoint],
    gaps: list[EvidenceGap],
) -> ComponentScore:
    mode = column.oxygen_mode
    if mode is None:
        gaps.append(
            _gap(
                column,
                "oxygen_mode_missing",
                "Oxygen device/mode is needed to select flow or FiO2 rules.",
                "oxygen_flow",
            )
        )
        return _component("oxygen_flow", None)
    if mode == "NRM":
        return _component("oxygen_flow", "E")
    vital: Vital = "fio2" if mode in ("HF", "NIV") else "oxygen_flow"
    point = _required_point(column, points, vital, gaps)
    if point is None:
        return _component(vital, None)
    if point.lower is None or point.upper is None:
        raise ValueError("oxygen rules require numeric observation bounds")
    if mode == "RA" and (point.lower != 0 or point.upper != 0):
        gaps.append(
            _gap(
                column,
                "oxygen_context_conflict",
                "Room-air mode conflicts with the recorded flow; resolve the source evidence.",
                vital,
                point,
            )
        )
        return _component(vital, None)
    edges = (28, 40, 50) if vital == "fio2" else (2, 5, 11)
    low, high = point.lower, point.upper
    # Continuous flow/FiO2 bands have asymmetric endpoints. Each condition
    # proves that the whole closed interval has the same score.
    score: int | None = None
    if high < edges[0]:
        score = 0
    elif low >= edges[0] and high <= edges[1]:
        score = 1
    elif low > edges[1] and high <= edges[2]:
        score = 2
    elif low > edges[2]:
        score = 3
    else:
        gaps.append(
            _gap(
                column,
                "uncertain_interval",
                "Oxygen interval crosses a score boundary; no flow or FiO2 was imputed.",
                vital,
                point,
            )
        )
    return _component(vital, score)


def _aggregate_trigger(total: int) -> RuleTrigger | None:
    if total >= 8:
        return RuleTrigger(
            "qadds.total8plus",
            "rapid_response",
            "Complete historical Q-ADDS score is at least eight.",
        )
    if total >= 6:
        return RuleTrigger(
            "qadds.total6to7",
            "senior_review",
            "Complete historical Q-ADDS score is six or seven.",
            30,
            "observation",
        )
    if total >= 4:
        return RuleTrigger(
            "qadds.total4to5",
            "clinical_review",
            "Complete historical Q-ADDS score is four or five.",
            30,
            "observation",
        )
    if total >= 1:
        return RuleTrigger(
            "qadds.total1to3", "team_leader", "Complete historical Q-ADDS score is one to three."
        )
    return None


def _sedation_triggers(
    column: ObservationColumn,
    points: dict[Vital, VitalObservationPoint],
    gaps: list[EvidenceGap],
) -> tuple[RuleTrigger, ...]:
    point = points.get("sedation")
    if point is None:
        gaps.append(
            _gap(
                column,
                "sedation_not_available",
                "Separate sedation criteria cannot be assessed; sedation is not part of the seven-component total.",
                "sedation",
            )
        )
        return ()
    outcome = _discrete_outcome(column, point, ((1, 0), (2, 1), (None, 2)), gaps)
    if outcome == 1:
        return (
            RuleTrigger(
                "qadds.sedation2",
                "clinical_review",
                "Separate historical sedation score two criterion.",
                15,
                "observation",
            ),
        )
    if outcome == 2:
        return (
            RuleTrigger(
                "qadds.sedation3",
                "rapid_response",
                "Separate historical sedation score three emergency criterion.",
            ),
        )
    return ()


def _qadds(column: ObservationColumn) -> ColumnAudit:
    points: dict[Vital, VitalObservationPoint] = {point.vital: point for point in column.points}
    gaps = list(column.gaps)
    components: list[ComponentScore] = []
    for vital in _NUMERIC_VITALS:
        point = _required_point(column, points, vital, gaps)
        outcome = _discrete_outcome(
            column, point, _QADDS_BANDS[vital], gaps, scale=10 if vital == "temperature" else 1
        )
        components.append(_component(vital, outcome))
    components.append(_oxygen_component(column, points, gaps))
    consciousness = _required_point(column, points, "consciousness", gaps)
    states: dict[str, _ScoreValue] = {"A": 0, "V": 1, "C": 4, "P": "E", "U": "E"}
    outcome = None if consciousness is None else states.get(consciousness.category or "")
    components.append(_component("consciousness", outcome))
    triggers = [
        RuleTrigger(
            component.rule_id,
            "rapid_response",
            f"Historical Q-ADDS {component.vital} emergency criterion is evidenced.",
        )
        for component in components
        if component.emergency
    ]
    status: ScoreStatus = "incomplete"
    total: int | None = None
    if any(component.emergency for component in components):
        status = "emergency"
    elif all(component.score is not None for component in components):
        status = "complete"
        total = sum(component.score for component in components if component.score is not None)
        trigger = _aggregate_trigger(total)
        if trigger is not None:
            triggers.append(trigger)
    triggers.extend(_sedation_triggers(column, points, gaps))
    if column.written_total is None:
        gaps.append(
            _gap(
                column,
                "written_total_missing",
                "No readable written total is available for an arithmetic comparison.",
            )
        )
    gaps.append(
        _gap(
            column,
            "contextual_trigger_coverage",
            "Additional clinical concerns, change over time and response-plan context require separate record review.",
        )
    )
    discrepancy = (
        None if total is None or column.written_total is None else total - column.written_total
    )
    return ColumnAudit(
        column.column_id,
        status,
        total,
        column.written_total,
        discrepancy,
        tuple(components),
        tuple(triggers),
        tuple(gaps),
    )


def _sago_trigger(vital: Vital, outcome: _ScoreValue | None) -> RuleTrigger | None:
    if outcome == 1:
        return RuleTrigger(
            f"sago.{vital}.yellow",
            "nurse_in_charge",
            f"SAGO {vital} Yellow criterion: prompt consultation to decide whether a Clinical Review or other CERS call is needed.",
        )
    if outcome == 2:
        return RuleTrigger(
            f"sago.{vital}.red",
            "rapid_response",
            f"SAGO {vital} Red rapid-response criterion is evidenced; the local CERS and authorised response plan govern care.",
        )
    return None


def _sago(column: ObservationColumn) -> ColumnAudit:
    points: dict[Vital, VitalObservationPoint] = {point.vital: point for point in column.points}
    gaps = list(column.gaps)
    triggers: list[RuleTrigger] = []
    for vital in _NUMERIC_VITALS:
        point = _required_point(column, points, vital, gaps)
        outcome = _discrete_outcome(
            column, point, _SAGO_BANDS[vital], gaps, scale=10 if vital == "temperature" else 1
        )
        trigger = _sago_trigger(vital, outcome)
        if trigger is not None:
            triggers.append(trigger)
    consciousness = _required_point(column, points, "consciousness", gaps)
    states = {"A": 0, "C": 1, "V": 1, "P": 2, "U": 2}
    trigger = _sago_trigger(
        "consciousness", None if consciousness is None else states.get(consciousness.category or "")
    )
    if trigger is not None:
        triggers.append(trigger)
    if "sedation" in points:
        gaps.append(
            _gap(
                column,
                "sedation_not_qualified",
                "No numeric sedation scale is qualified for this SAGO profile; interpret consciousness and sedation records separately.",
                "sedation",
                points["sedation"],
            )
        )
    if column.written_total is not None:
        gaps.append(
            EvidenceGap(
                "total_not_applicable",
                "SAGO has no aggregate early warning score; a written number is not compared to an invented total.",
                column.column_id,
                region=column.written_total_region,
            )
        )
    gaps.append(
        _gap(
            column,
            "contextual_trigger_coverage",
            "Oxygen trends, concern, pain, lactate and other additional SAGO criteria require separate record review; their absence is not established.",
        )
    )
    return ColumnAudit(
        column.column_id,
        "not_applicable",
        None,
        column.written_total,
        None,
        triggers=tuple(triggers),
        gaps=tuple(gaps),
    )


def evaluate_column(column: ObservationColumn, context: ChartContext) -> ColumnAudit:
    """Evaluate a typed column only when the exact standard profile is applicable."""
    validate_record(column, ObservationColumn, "observation column")
    validate_record(context, ChartContext, "chart context")
    reasons: list[str] = []
    if context.profile_id not in (QADDS_PROFILE, SAGO_PROFILE):
        reasons.append("rule profile is unsupported")
    if not context.adult_scope_confirmed:
        reasons.append("standard adult scope is unconfirmed")
    if not context.standard_criteria_confirmed:
        reasons.append("unaltered standard calling criteria are unconfirmed")
    if context.profile_id == QADDS_PROFILE and context.bp_reference != "default120":
        reasons.append("the historical default systolic BP reference of 120 mmHg is unconfirmed")
    if reasons:
        gap = _gap(
            column,
            "applicability_unconfirmed",
            "Standard-rule audit withheld: " + "; ".join(reasons) + ".",
        )
        return ColumnAudit(
            column.column_id, "withheld", None, column.written_total, None, gaps=(*column.gaps, gap)
        )
    return _qadds(column) if context.profile_id == QADDS_PROFILE else _sago(column)
