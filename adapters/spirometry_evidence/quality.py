"""Evidence-aware, bounded ATS/ERS 2019 spirometry checks.

Source: https://doi.org/10.1164/rccm.201908-1590ST, Tables 7 and 10.
Paper-derived estimates do not establish absent cough, leaks or device errors.
The geometric diagnostics below are unqualified candidate flags, not diagnoses.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import pairwise
from math import isfinite
from typing import Literal

CheckState = Literal["pass", "fail", "unknown"]
Phase = Literal["pre", "post"]
Basis = Literal["reported", "native_signal", "scan_estimate", "synthetic_oracle", "derived"]
Grade = Literal["A", "B", "C", "D", "E", "U", "F"]


def _has_type(value: object, expected: type[object]) -> bool:
    """Check runtime callers without treating Python annotations as validation."""
    return isinstance(value, expected)


def _state(value: object) -> None:
    if value not in ("pass", "fail", "unknown"):
        raise ValueError("quality status must be pass, fail or unknown")


def _description(value: object) -> None:
    if not isinstance(value, str) or not value.strip() or len(value) > 2048:
        raise ValueError("quality description must be a bounded nonempty string")


def _count(value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("quality counts must be nonnegative integers")


def _number(value: object, name: str, *, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result) or (minimum is not None and result < minimum):
        raise ValueError(f"{name} is outside the supported numeric range")
    return result


def _age(age_years: float) -> float:
    age = _number(age_years, "age_years", minimum=0.0)
    if age > 120:
        raise ValueError("age_years is outside the supported numeric range")
    return age


def _decimal(value: float) -> Decimal:
    return Decimal(str(value))


@dataclass(frozen=True, slots=True)
class Estimate:
    """A value with a conservative, symmetric absolute uncertainty interval."""

    value: float
    uncertainty: float = 0.0
    basis: Basis = "reported"

    def __post_init__(self) -> None:
        _number(self.value, "estimate value")
        _number(self.uncertainty, "estimate uncertainty", minimum=0.0)
        if self.basis not in (
            "reported",
            "native_signal",
            "scan_estimate",
            "synthetic_oracle",
            "derived",
        ):
            raise ValueError("unsupported estimate basis")
        if not isfinite(self.low) or not isfinite(self.high):
            raise ValueError("estimate interval must be finite")

    @property
    def low(self) -> float:
        return float(_decimal(self.value) - _decimal(self.uncertainty))

    @property
    def high(self) -> float:
        return float(_decimal(self.value) + _decimal(self.uncertainty))


@dataclass(frozen=True, slots=True)
class OperatorObservations:
    """Explicit observations; None is unobserved, including for clean scans."""

    cough_first_second: bool | None = None
    glottic_closure_first_second: bool | None = None
    glottic_closure_later: bool | None = None
    premature_termination_first_second: bool | None = None
    premature_termination_later: bool | None = None
    faulty_zero_flow: bool | None = None
    leak: bool | None = None
    obstructed_mouthpiece: bool | None = None
    inspiration_complete: bool | None = None

    def __post_init__(self) -> None:
        values = (
            self.cough_first_second,
            self.glottic_closure_first_second,
            self.glottic_closure_later,
            self.premature_termination_first_second,
            self.premature_termination_later,
            self.faulty_zero_flow,
            self.leak,
            self.obstructed_mouthpiece,
            self.inspiration_complete,
        )
        if any(value is not None and not _has_type(value, bool) for value in values):
            raise ValueError("operator observations must be bool or None")


@dataclass(frozen=True, slots=True)
class ManeuverInput:
    manoeuvre_id: str
    phase: Phase
    fev1_l: Estimate | None = None
    fvc_l: Estimate | None = None
    bev_l: Estimate | None = None
    expiration_s: Estimate | None = None
    last_second_change_l: Estimate | None = None
    fivc_l: Estimate | None = None
    observations: OperatorObservations = OperatorObservations()

    def __post_init__(self) -> None:
        if (
            not _has_type(self.manoeuvre_id, str)
            or not self.manoeuvre_id.strip()
            or len(self.manoeuvre_id) > 128
        ):
            raise ValueError("manoeuvre_id must be a nonempty bounded identifier")
        if self.phase not in ("pre", "post"):
            raise ValueError("phase must be pre or post")
        for value in (
            self.fev1_l,
            self.fvc_l,
            self.bev_l,
            self.expiration_s,
            self.last_second_change_l,
            self.fivc_l,
        ):
            if value is not None and (not _has_type(value, Estimate) or value.value < 0):
                raise ValueError("manoeuvre measurements must be nonnegative estimates")
        if self.fvc_l is not None and self.fvc_l.low <= 0:
            raise ValueError("FVC interval must be positive")
        if self.fivc_l is not None and self.fivc_l.low <= 0:
            raise ValueError("FIVC interval must be positive")
        if self.fev1_l is not None and self.fvc_l is not None and self.fev1_l.low > self.fvc_l.high:
            raise ValueError("FEV1 cannot exceed FVC for the same manoeuvre")
        if not _has_type(self.observations, OperatorObservations):
            raise ValueError("operator observations have an invalid type")


@dataclass(frozen=True, slots=True)
class QualityCheck:
    name: str
    status: CheckState
    reason: str
    observed: Estimate | None = None
    threshold_low: float | None = None
    threshold_high: float | None = None

    def __post_init__(self) -> None:
        _description(self.name)
        _description(self.reason)
        _state(self.status)
        if self.observed is not None and not _has_type(self.observed, Estimate):
            raise ValueError("quality observation must be an Estimate")
        for bound in (self.threshold_low, self.threshold_high):
            if bound is not None:
                _number(bound, "quality threshold")
        if (self.threshold_low is None) != (self.threshold_high is None):
            raise ValueError("quality threshold interval requires both bounds")
        if (
            self.threshold_low is not None
            and self.threshold_high is not None
            and self.threshold_low > self.threshold_high
        ):
            raise ValueError("quality threshold bounds must be ordered")


@dataclass(frozen=True, slots=True)
class MetricQuality:
    acceptable: CheckState
    usable: CheckState

    def __post_init__(self) -> None:
        _state(self.acceptable)
        _state(self.usable)
        if self.acceptable == "pass" and self.usable != "pass":
            raise ValueError("an acceptable measurement must be usable")
        if self.usable == "fail" and self.acceptable != "fail":
            raise ValueError("an unusable measurement cannot be acceptable")


@dataclass(frozen=True, slots=True)
class ManeuverAssessment:
    manoeuvre_id: str
    phase: Phase
    fev1: MetricQuality
    fvc: MetricQuality
    checks: tuple[QualityCheck, ...]

    def __post_init__(self) -> None:
        _description(self.manoeuvre_id)
        if self.phase not in ("pre", "post"):
            raise ValueError("phase must be pre or post")
        if not _has_type(self.fev1, MetricQuality) or not _has_type(self.fvc, MetricQuality):
            raise ValueError("manoeuvre assessment requires typed metric quality")
        if (
            not _has_type(self.checks, tuple)
            or not self.checks
            or any(not _has_type(check, QualityCheck) for check in self.checks)
        ):
            raise ValueError("manoeuvre assessment requires typed quality checks")
        if len({check.name for check in self.checks}) != len(self.checks):
            raise ValueError("duplicate quality check identity")


@dataclass(frozen=True, slots=True)
class MetricGrade:
    grade: Grade | None
    repeatability: CheckState
    acceptable_count: int
    usable_count: int
    best_l: Estimate | None
    difference_l: Estimate | None
    tolerance_l: Estimate | None
    reason: str

    def __post_init__(self) -> None:
        if self.grade not in (None, "A", "B", "C", "D", "E", "U", "F"):
            raise ValueError("unsupported technical quality grade")
        _state(self.repeatability)
        _count(self.acceptable_count)
        _count(self.usable_count)
        _description(self.reason)
        if self.acceptable_count > self.usable_count:
            raise ValueError("acceptable count cannot exceed usable count")
        for value in (self.best_l, self.difference_l, self.tolerance_l):
            if value is not None and (not _has_type(value, Estimate) or value.value < 0):
                raise ValueError("grade measurements must be nonnegative Estimates")
        if (self.acceptable_count > 0) != (self.best_l is not None):
            raise ValueError("best value requires acceptable measurements")
        if self.grade == "A" and (self.acceptable_count < 3 or self.repeatability != "pass"):
            raise ValueError("grade A requires at least three repeatable acceptable measurements")
        if self.grade == "B" and (self.acceptable_count != 2 or self.repeatability != "pass"):
            raise ValueError("grade B requires two repeatable acceptable measurements")
        if self.grade in ("C", "D") and (self.acceptable_count < 2 or self.repeatability != "fail"):
            raise ValueError(
                "grade C/D requires at least two acceptable measurements outside A/B repeatability"
            )
        if self.grade == "E" and (
            self.acceptable_count < 1
            or (self.acceptable_count > 1 and self.repeatability != "fail")
        ):
            raise ValueError("grade E requires one acceptable measurement or failed repeatability")
        if self.grade == "U" and (self.acceptable_count != 0 or self.usable_count < 1):
            raise ValueError("grade U requires usable but no acceptable measurements")
        if self.grade == "F" and (self.acceptable_count != 0 or self.usable_count != 0):
            raise ValueError("grade F requires no acceptable or usable measurements")


@dataclass(frozen=True, slots=True)
class SessionQuality:
    phase: Phase
    complete_inventory: bool
    age_years: float
    manoeuvres: tuple[ManeuverAssessment, ...]
    fev1: MetricGrade
    fvc: MetricGrade
    acquisition_order_confirmed: bool = True

    def __post_init__(self) -> None:
        if self.phase not in ("pre", "post"):
            raise ValueError("phase must be pre or post")
        _age(self.age_years)
        if not _has_type(self.complete_inventory, bool) or not _has_type(
            self.acquisition_order_confirmed, bool
        ):
            raise ValueError("session declarations must be bool")
        if not _has_type(self.manoeuvres, tuple) or any(
            not _has_type(item, ManeuverAssessment) for item in self.manoeuvres
        ):
            raise ValueError("session requires typed manoeuvre assessments")
        if any(item.phase != self.phase for item in self.manoeuvres):
            raise ValueError("assessment phase does not match session")
        if len({item.manoeuvre_id for item in self.manoeuvres}) != len(self.manoeuvres):
            raise ValueError("duplicate manoeuvre identity")
        for metric, grade in (("FEV1", self.fev1), ("FVC", self.fvc)):
            if not _has_type(grade, MetricGrade):
                raise ValueError("session requires typed metric grades")
            if grade.grade is not None and (not self.complete_inventory or not self.manoeuvres):
                raise ValueError("technical grades require a complete nonempty inventory")
            qualities = tuple(
                item.fev1 if metric == "FEV1" else item.fvc for item in self.manoeuvres
            )
            if (grade.acceptable_count, grade.usable_count) != (
                sum(item.acceptable == "pass" for item in qualities),
                sum(item.usable == "pass" for item in qualities),
            ):
                raise ValueError(
                    f"{metric} grade counts differ from retained manoeuvre assessments"
                )
            if grade.grade is not None and any(
                item.acceptable == "unknown" or item.usable == "unknown" for item in qualities
            ):
                raise ValueError(
                    f"{metric} grade requires known quality for every retained manoeuvre"
                )


def _all(states: tuple[CheckState, ...]) -> CheckState:
    if "fail" in states:
        return "fail"
    return "unknown" if "unknown" in states else "pass"


def _some(states: tuple[CheckState, ...]) -> CheckState:
    if "pass" in states:
        return "pass"
    return "unknown" if "unknown" in states else "fail"


def _absent(name: str, observed: bool | None) -> QualityCheck:
    if observed is None:
        return QualityCheck(name, "unknown", "operator_or_device_evidence_unavailable")
    return QualityCheck(name, "fail" if observed else "pass", "explicit_observation")


def _at_most(name: str, observed: Estimate | None, low: float, high: float) -> QualityCheck:
    if observed is None:
        return QualityCheck(name, "unknown", "measurement_unavailable", None, low, high)
    if observed.high <= low:
        state: CheckState = "pass"
    elif observed.low > high:
        state = "fail"
    else:
        state = "unknown"
    return QualityCheck(name, state, "interval_comparison", observed, low, high)


def _maximum(values: tuple[Estimate, ...]) -> Estimate:
    value = max(item.value for item in values)
    lower = max(item.low for item in values)
    upper = max(item.high for item in values)
    uncertainty = max(_decimal(value) - _decimal(lower), _decimal(upper) - _decimal(value))
    return Estimate(value, float(uncertainty), "derived")


def _fraction_limit(value: Estimate, fraction: float, minimum: float) -> tuple[float, float]:
    return (
        max(minimum, float(_decimal(value.low) * _decimal(fraction))),
        max(minimum, float(_decimal(value.high) * _decimal(fraction))),
    )


def _repeatability_limit(value: Estimate, age: float, adult: float = 0.150) -> tuple[float, float]:
    if age > 6:
        return adult, adult
    child = float(_decimal(adult) - Decimal("0.05"))
    return _fraction_limit(value, 0.1, child)


def _eofe_reference(
    fvc: Estimate | None, previous: tuple[ManeuverInput, ...], age: float
) -> QualityCheck:
    values = tuple(item.fvc_l for item in previous if item.fvc_l is not None)
    if fvc is None or not values:
        return QualityCheck("eofe_repeatability", "unknown", "prior_fvc_unavailable_or_provisional")
    maximum = _maximum(values)
    low, high = _repeatability_limit(maximum, age)
    lower = float(_decimal(maximum.low) - _decimal(high))
    upper = float(_decimal(maximum.high) - _decimal(low))
    if fvc.low >= upper:
        state: CheckState = "pass"
    elif fvc.high < lower:
        state = "fail"
    else:
        state = "unknown"
    return QualityCheck("eofe_repeatability", state, "prior_same_phase_fvc", fvc, lower, upper)


def assess_manoeuvre(
    evidence: ManeuverInput,
    *,
    age_years: float,
    prior_manoeuvres: tuple[ManeuverInput, ...] = (),
) -> ManeuverAssessment:
    """Assess each outcome separately; unknown evidence cannot become a pass."""
    age = _age(age_years)
    if not _has_type(evidence, ManeuverInput):
        raise ValueError("manoeuvre input has an invalid type")
    _validate_inventory(prior_manoeuvres, evidence.phase)
    if any(item.manoeuvre_id == evidence.manoeuvre_id for item in prior_manoeuvres):
        raise ValueError("duplicate manoeuvre identity")
    observations = evidence.observations
    bev_limits = (
        (0.100, 0.100) if evidence.fvc_l is None else _fraction_limit(evidence.fvc_l, 0.05, 0.100)
    )
    bev = (
        QualityCheck("bev", "unknown", "fvc_unavailable")
        if evidence.fvc_l is None
        else _at_most("bev", evidence.bev_l, *bev_limits)
    )
    zero = _absent("faulty_zero_flow", observations.faulty_zero_flow)
    cough = _absent("cough_first_second", observations.cough_first_second)
    closure = _absent("glottic_closure_first_second", observations.glottic_closure_first_second)
    closure_later = _absent("glottic_closure_later", observations.glottic_closure_later)
    termination = _absent(
        "premature_termination_first_second", observations.premature_termination_first_second
    )
    termination_later = _absent(
        "premature_termination_later", observations.premature_termination_later
    )
    leak = _absent("leak", observations.leak)
    obstruction = _absent("obstructed_mouthpiece", observations.obstructed_mouthpiece)
    plateau = _at_most("eofe_plateau", evidence.last_second_change_l, 0.025, 0.025)
    first_second: CheckState = "unknown"
    if evidence.expiration_s is not None:
        if evidence.expiration_s.low >= 1.0:
            first_second = "pass"
        elif evidence.expiration_s.high < 1.0:
            first_second = "fail"
        if first_second != "pass":
            plateau = QualityCheck(
                "eofe_plateau",
                first_second,
                "full_last_second_unavailable",
                evidence.last_second_change_l,
                0.025,
                0.025,
            )
    first_second_check = QualityCheck(
        "first_second_duration",
        first_second,
        "one_second_measurement_window",
        evidence.expiration_s,
        1.0,
        1.0,
    )
    if evidence.expiration_s is None:
        duration = QualityCheck("eofe_duration", "unknown", "measurement_unavailable")
    else:
        duration_state: CheckState = "unknown"
        if evidence.expiration_s.low >= 15.0:
            duration_state = "pass"
        elif evidence.expiration_s.high < 15.0:
            duration_state = "fail"
        duration = QualityCheck(
            "eofe_duration",
            duration_state,
            "interval_comparison",
            evidence.expiration_s,
            15.0,
            15.0,
        )
    repeat = _eofe_reference(evidence.fvc_l, prior_manoeuvres, age)
    eofe = QualityCheck(
        "eofe",
        _some((plateau.status, duration.status, repeat.status)),
        "alternative_eofe_indicators",
    )
    inspiration = _inspiration(evidence)
    common = (bev.status, zero.status, closure.status, termination.status)
    usable_fev1 = _all(
        (*common, cough.status, first_second, "pass" if evidence.fev1_l is not None else "unknown")
    )
    usable_fvc = _all((*common, "pass" if evidence.fvc_l is not None else "unknown"))
    extra = (leak.status, obstruction.status, inspiration.status)
    return ManeuverAssessment(
        evidence.manoeuvre_id,
        evidence.phase,
        MetricQuality(_all((usable_fev1, *extra)), usable_fev1),
        MetricQuality(
            _all((usable_fvc, *extra, closure_later.status, termination_later.status, eofe.status)),
            usable_fvc,
        ),
        (
            bev,
            zero,
            cough,
            closure,
            closure_later,
            termination,
            termination_later,
            leak,
            obstruction,
            inspiration,
            first_second_check,
            plateau,
            duration,
            repeat,
            eofe,
        ),
    )


def _inspiration(evidence: ManeuverInput) -> QualityCheck:
    observed = evidence.observations.inspiration_complete
    operator = "unknown" if observed is None else "pass" if observed else "fail"
    if evidence.fivc_l is None or evidence.fvc_l is None:
        return QualityCheck("inspiration_complete", operator, "operator_evidence")
    delta = Estimate(
        float(_decimal(evidence.fivc_l.value) - _decimal(evidence.fvc_l.value)),
        float(_decimal(evidence.fivc_l.uncertainty) + _decimal(evidence.fvc_l.uncertainty)),
        "derived",
    )
    limit = _fraction_limit(evidence.fvc_l, 0.05, 0.100)
    numeric = _at_most("inspiration_complete", delta, *limit)
    # A passing difference cannot prove a maximal post-expiratory inspiration.
    state = (
        "fail"
        if numeric.status == "fail" or operator == "fail"
        else _all((numeric.status, operator))
    )
    return QualityCheck(
        "inspiration_complete", state, "fivc_difference_and_operator_evidence", delta, *limit
    )


def _validate_inventory(inputs: tuple[ManeuverInput, ...], phase: Phase) -> None:
    if not _has_type(inputs, tuple):
        raise ValueError("manoeuvre inventory must be a tuple")
    if phase not in ("pre", "post"):
        raise ValueError("phase must be pre or post")
    identifiers: set[str] = set()
    for item in inputs:
        if not _has_type(item, ManeuverInput):
            raise ValueError("manoeuvre inventory contains an invalid input")
        if item.phase != phase:
            raise ValueError("manoeuvre phase does not match the session")
        if item.manoeuvre_id in identifiers:
            raise ValueError("duplicate manoeuvre identity")
        identifiers.add(item.manoeuvre_id)


def grade_session(
    inputs: tuple[ManeuverInput, ...],
    *,
    phase: Phase,
    age_years: float,
    complete_inventory: bool,
    acquisition_order_confirmed: bool = True,
) -> SessionQuality:
    """Table 10 grades only for a known, complete inventory of one phase."""
    age = _age(age_years)
    if not _has_type(complete_inventory, bool):
        raise ValueError("complete_inventory must be bool")
    if not _has_type(acquisition_order_confirmed, bool):
        raise ValueError("acquisition_order_confirmed must be bool")
    _validate_inventory(inputs, phase)
    assessments = tuple(
        assess_manoeuvre(
            item,
            age_years=age,
            prior_manoeuvres=inputs[:index] if acquisition_order_confirmed else (),
        )
        for index, item in enumerate(inputs)
    )
    if complete_inventory and acquisition_order_confirmed and len(inputs) > 1:
        assessments = (_corroborate_first_eofe(inputs, assessments[0], age), *assessments[1:])
    return SessionQuality(
        phase,
        complete_inventory,
        age,
        assessments,
        _grade_metric(inputs, assessments, "fev1", age, complete_inventory),
        _grade_metric(inputs, assessments, "fvc", age, complete_inventory),
        acquisition_order_confirmed,
    )


def _corroborate_first_eofe(
    inputs: tuple[ManeuverInput, ...], first: ManeuverAssessment, age: float
) -> ManeuverAssessment:
    """Resolve a provisional first EOFE only with a later repeatable FVC."""
    eofe = next(check for check in first.checks if check.name == "eofe")
    later = tuple(item.fvc_l for item in inputs[1:] if item.fvc_l is not None)
    initial = inputs[0].fvc_l
    if eofe.status != "unknown" or initial is None or not later:
        return first
    maximum = _maximum(later)
    delta = Estimate(
        float(abs(_decimal(initial.value) - _decimal(maximum.value))),
        float(_decimal(initial.uncertainty) + _decimal(maximum.uncertainty)),
        "derived",
    )
    if (
        _at_most(
            "corroboration", delta, *_repeatability_limit(_maximum((initial, maximum)), age)
        ).status
        != "pass"
    ):
        return first
    result = assess_manoeuvre(inputs[0], age_years=age, prior_manoeuvres=inputs[1:])
    checks = tuple(
        replace(check, reason="subsequent_same_phase_fvc_corroboration")
        if check.name == "eofe_repeatability"
        else check
        for check in result.checks
    )
    return replace(result, checks=checks)


def _grade_metric(
    inputs: tuple[ManeuverInput, ...],
    assessments: tuple[ManeuverAssessment, ...],
    metric: Literal["fev1", "fvc"],
    age: float,
    complete: bool,
) -> MetricGrade:
    qualities = tuple(item.fev1 if metric == "fev1" else item.fvc for item in assessments)
    values = tuple(
        value
        for evidence, quality in zip(inputs, qualities, strict=True)
        if quality.acceptable == "pass"
        and (value := evidence.fev1_l if metric == "fev1" else evidence.fvc_l) is not None
    )
    accepted = len(values)
    usable = sum(item.usable == "pass" for item in qualities)
    best = _maximum(values) if values else None
    if not complete or not inputs:
        return MetricGrade(
            None, "unknown", accepted, usable, best, None, None, "incomplete_session_inventory"
        )
    if any(item.acceptable == "unknown" or item.usable == "unknown" for item in qualities):
        return MetricGrade(
            None, "unknown", accepted, usable, best, None, None, "quality_evidence_incomplete"
        )
    if accepted == 0:
        return MetricGrade(
            "U" if usable else "F",
            "unknown",
            accepted,
            usable,
            None,
            None,
            None,
            "no_acceptable_measurements",
        )
    if accepted == 1 or best is None:
        return MetricGrade(
            "E", "unknown", accepted, usable, best, None, None, "one_acceptable_measurement"
        )
    ordered = sorted(values, key=lambda value: value.value, reverse=True)
    difference = float(_decimal(ordered[0].value) - _decimal(ordered[1].value))
    lowers = sorted((item.low for item in values), reverse=True)
    uppers = sorted((item.high for item in values), reverse=True)
    difference_low = max(0.0, float(_decimal(lowers[0]) - _decimal(uppers[1])))
    difference_high = max(0.0, float(_decimal(uppers[0]) - _decimal(lowers[1])))
    uncertainty = max(
        _decimal(difference) - _decimal(difference_low),
        _decimal(difference_high) - _decimal(difference),
    )
    delta = Estimate(difference, float(uncertainty), "derived")
    low, high = _repeatability_limit(best, age)
    tolerance = Estimate((low + high) / 2.0, (high - low) / 2.0, "derived")
    repeatability = _at_most("repeatability", delta, low, high).status
    for adult, grade in ((0.150, "A" if accepted >= 3 else "B"), (0.200, "C"), (0.250, "D")):
        current_low, current_high = _repeatability_limit(best, age, adult)
        comparison = _at_most("grade", delta, current_low, current_high).status
        if comparison == "unknown":
            return MetricGrade(
                None,
                repeatability,
                accepted,
                usable,
                best,
                delta,
                tolerance,
                "grade_boundary_uncertain",
            )
        if comparison == "pass":
            chosen: Grade = (
                "A" if grade == "A" else "B" if grade == "B" else "C" if grade == "C" else "D"
            )
            return MetricGrade(
                chosen,
                repeatability,
                accepted,
                usable,
                best,
                delta,
                tolerance,
                "complete_session_table_10",
            )
    return MetricGrade(
        "E",
        repeatability,
        accepted,
        usable,
        best,
        delta,
        tolerance,
        "outside_grade_d_repeatability",
    )


@dataclass(frozen=True, slots=True)
class CurveDiagnostics:
    """Geometric estimates; flags are candidates and never operator evidence."""

    fev1_l: Estimate | None
    fvc_l: Estimate | None
    pef_l_s: Estimate | None
    bev_l: Estimate | None
    expiration_s: Estimate | None
    last_second_change_l: Estimate | None
    time_zero_s: Estimate | None
    flags: tuple[str, ...]

    def __post_init__(self) -> None:
        for value in (
            self.fev1_l,
            self.fvc_l,
            self.pef_l_s,
            self.bev_l,
            self.expiration_s,
            self.last_second_change_l,
            self.time_zero_s,
        ):
            if value is not None and not _has_type(value, Estimate):
                raise ValueError("curve diagnostics require typed estimates")
        if not _has_type(self.flags, tuple):
            raise ValueError("curve diagnostic flags must be a tuple")
        for flag in self.flags:
            _description(flag)


def _interpolate(samples: tuple[tuple[float, float], ...], time: float) -> float | None:
    if time < samples[0][0] or time > samples[-1][0]:
        return None
    for (left_t, left_v), (right_t, right_v) in pairwise(samples):
        if left_t <= time <= right_t:
            return left_v + (right_v - left_v) * (time - left_t) / (right_t - left_t)
    return None


def analyse_volume_time(
    samples: tuple[tuple[float, float], ...],
    *,
    baseline_complete: bool,
    time_zero_s: float | None = None,
    volume_uncertainty_l: float = 0.0,
    time_uncertainty_s: float = 0.0,
) -> CurveDiagnostics:
    """Analyse explicitly calibrated expiratory samples, without time resampling.

    Volumes must use the maximal-inspiration baseline. With a verified baseline,
    the maximum-slope tangent estimates time zero. FEV1 includes BEV. A 25 ms
    maximum start-region gap is an engineering refusal threshold, not an ATS
    claim about scanner qualification. Unresolved uncertainty withholds BEV.
    """
    if not _has_type(baseline_complete, bool):
        raise ValueError("baseline_complete must be bool")
    vu = _number(volume_uncertainty_l, "volume uncertainty", minimum=0.0)
    tu = _number(time_uncertainty_s, "time uncertainty", minimum=0.0)
    if time_zero_s is not None:
        _number(time_zero_s, "time zero")
    if not _has_type(samples, tuple) or not 3 <= len(samples) <= 200_000:
        raise ValueError("samples must be a bounded tuple of at least three points")
    for point in samples:
        if not _has_type(point, tuple) or len(point) != 2:
            raise ValueError("each sample must contain time and volume")
        _number(point[0], "sample time")
        _number(point[1], "sample volume", minimum=-vu)
    intervals = tuple(right[0] - left[0] for left, right in pairwise(samples))
    if any(interval <= 0 for interval in intervals):
        raise ValueError("sample times must increase strictly")
    slopes = tuple(
        (right[1] - left[1]) / interval
        for left, right, interval in zip(samples, samples[1:], intervals, strict=False)
    )
    if any(not isfinite(slope) for slope in slopes):
        raise ValueError("sample slopes must be finite")
    flags: list[str] = []
    if any(point[1] < 0 for point in samples):
        flags.append("signed_volume_within_uncertainty")
    if not baseline_complete:
        flags.append("baseline_unverified")
    nonmonotonic = any(right[1] + 2 * vu < left[1] for left, right in pairwise(samples))
    if nonmonotonic:
        flags.append("non_monotonic_volume")
    peak = max(slopes)
    peak_index = slopes.index(peak)
    minimum_dt = min(intervals)
    pef = None
    if minimum_dt > 2 * tu and peak > 0:
        uncertainty = (2 * vu + 2 * tu * peak) / (minimum_dt - 2 * tu)
        pef = Estimate(peak, uncertainty, "scan_estimate")
    else:
        flags.append("flow_resolution_insufficient")
    zero = time_zero_s
    uncertain_inference = zero is None and (vu > 0 or tu > 0)
    if uncertain_inference:
        # Competing peak segments can move the tangent origin far more than the
        # raw axis errors. No qualified interval propagation is implemented.
        flags.append("inferred_time_zero_uncertainty_unresolved")
    if (
        zero is None
        and baseline_complete
        and peak > 0
        and not nonmonotonic
        and not uncertain_inference
    ):
        left, right = samples[peak_index], samples[peak_index + 1]
        zero = (left[0] + right[0]) / 2 - (left[1] + right[1]) / (2 * peak)
    if zero is not None and not samples[0][0] <= zero <= samples[-1][0]:
        zero = None
    start_intervals = tuple(
        interval
        for point, interval in zip(samples, intervals, strict=False)
        if zero is None or point[0] <= zero + 1.0
    )
    coarse = bool(start_intervals) and max(start_intervals) > 0.025000000001
    if coarse:
        flags.append("start_time_resolution_insufficient")
    if zero is None:
        flags.append("time_zero_unavailable")
    zero_estimate = Estimate(zero, tu, "scan_estimate") if zero is not None else None
    fev1 = None
    bev = None
    duration = None
    if zero is not None:
        duration = Estimate(samples[-1][0] - zero, 2 * tu, "scan_estimate")
        one_second_volume = _interpolate(samples, zero + 1.0)
        timing_flow_bound = max(0.0, peak) if pef is None else max(0.0, pef.high)
        if baseline_complete and one_second_volume is not None and not nonmonotonic:
            fev1 = Estimate(one_second_volume, vu + timing_flow_bound * 2 * tu, "scan_estimate")
        before_zero = _interpolate(samples, zero)
        if (
            baseline_complete
            and before_zero is not None
            and before_zero >= 0
            and not coarse
            and not nonmonotonic
            and pef is not None
            and pef.low > 0
        ):
            bev = Estimate(before_zero, vu + timing_flow_bound * 2 * tu, "scan_estimate")
        else:
            flags.append("bev_unresolved")
    last_second = _interpolate(samples, samples[-1][0] - 1.0)
    plateau = None
    if last_second is not None and not nonmonotonic:
        plateau = Estimate(
            max(0.0, samples[-1][1] - last_second),
            2 * vu + 2 * max(0.0, peak) * tu,
            "scan_estimate",
        )
    if peak > 0:
        noise = 2 * vu / minimum_dt
        for index in range(1, len(slopes) - 1):
            before, current, after = slopes[index - 1 : index + 2]
            spike = current > max(before, after, 0.2) * 2.5 + noise
            dip = current + noise < min(before, after) * 0.25 and min(before, after) > 0.5
            if (spike or dip) and (zero is None or 0 <= samples[index][0] - zero < 1.0):
                flags.append(
                    "cough_like_first_second" if zero is not None else "cough_like_timing_unknown"
                )
                break
        if slopes[-1] > max(0.1, 0.02 * peak) + noise:
            flags.append("possible_early_termination")
        for index in range(1, len(slopes) - 1):
            if (
                slopes[index - 1] > max(0.5, peak * 0.25) + noise
                and abs(slopes[index]) <= noise + 0.02
                and abs(slopes[index + 1]) <= noise + 0.02
            ):
                flags.append("abrupt_cutoff_before_plateau")
                break
    fvc = (
        Estimate(samples[-1][1], vu, "scan_estimate")
        if baseline_complete and not nonmonotonic and samples[-1][1] > vu
        else None
    )
    return CurveDiagnostics(fev1, fvc, pef, bev, duration, plateau, zero_estimate, tuple(flags))
