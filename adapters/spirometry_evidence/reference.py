"""Provenance-tagged reference arithmetic, separate from test quality.

Interpretation source: https://doi.org/10.1183/13993003.01499-2021.
GLI rights: https://www.ersnet.org/science-and-research/ongoing-clinical-research-collaborations/the-global-lung-function-initiative/.
No GLI coefficients, demographic selection, network calls or diagnoses reside here.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from math import exp, expm1, isfinite, log, log1p
from typing import Literal

from .quality import CheckState, Estimate, MetricGrade, Phase, SessionQuality

LOWER_FIFTH_PERCENTILE_Z = -1.6448536269514722
PatternLabel = Literal[
    "not_assessed",
    "within_supplied_reference_range",
    "low_ratio",
    "preserved_ratio_low_fvc",
    "low_ratio_low_fvc",
    "indeterminate",
]


def _finite(value: object, name: str, *, positive: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result) or (positive and result <= 0):
        raise ValueError(f"{name} is outside the supported numeric range")
    return result


def _text(value: object) -> None:
    if not isinstance(value, str) or not value.strip() or len(value) > 2048:
        raise ValueError("reference provenance must contain bounded nonempty strings")


def _boolean(value: object, name: str) -> None:
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be bool")


def _state(value: object) -> None:
    if value not in ("pass", "fail", "unknown"):
        raise ValueError("reference status must be pass, fail or unknown")


def _estimate(value: object) -> None:
    if value is not None and not isinstance(value, Estimate):
        raise ValueError("reference measurement must be a typed Estimate")


def _metric(value: object) -> None:
    if not isinstance(value, BronchodilatorMetric):
        raise ValueError("bronchodilator result requires typed metric observations")


@dataclass(frozen=True, slots=True)
class ReferenceValues:
    """Explicitly supplied references; provenance does not prove applicability."""

    equation_family: str
    equation_version: str
    source: str
    applicability_confirmed: bool
    rights_confirmed: bool
    lln_fev1_fvc: float | None = None
    lln_fvc_l: float | None = None
    predicted_fev1_l: float | None = None
    predicted_fvc_l: float | None = None

    def __post_init__(self) -> None:
        for value in (self.equation_family, self.equation_version, self.source):
            _text(value)
        _boolean(self.applicability_confirmed, "applicability_confirmed")
        _boolean(self.rights_confirmed, "rights_confirmed")
        for value in (
            self.lln_fev1_fvc,
            self.lln_fvc_l,
            self.predicted_fev1_l,
            self.predicted_fvc_l,
        ):
            if value is not None:
                _finite(value, "reference value", positive=True)
        if self.lln_fev1_fvc is not None and self.lln_fev1_fvc > 1:
            raise ValueError("reference ratio must use a fraction at most one")
        if (
            self.lln_fvc_l is not None
            and self.predicted_fvc_l is not None
            and self.lln_fvc_l >= self.predicted_fvc_l
        ):
            raise ValueError("FVC LLN must be below its predicted value")


@dataclass(frozen=True, slots=True)
class LMSParameters:
    """Caller-supplied Box-Cox power, median and coefficient of variation."""

    power: float
    m: float
    s: float

    def __post_init__(self) -> None:
        _finite(self.power, "L")
        _finite(self.m, "M", positive=True)
        _finite(self.s, "S", positive=True)


def lms_z_score(value: float, parameters: LMSParameters) -> float:
    """LMS transform, with the logarithmic limit at L=0; no reference selection."""
    observed = _finite(value, "observed value", positive=True)
    logarithm = log(observed) - log(parameters.m)
    try:
        exponent = parameters.power * logarithm
        correction = 1.0 if exponent == 0 else expm1(exponent) / exponent
        result = correction * logarithm / parameters.s
    except (OverflowError, ZeroDivisionError) as error:
        raise ValueError("LMS transform is outside the supported numeric range") from error
    return _finite(result, "LMS z-score")


def lms_quantile(parameters: LMSParameters, z_score: float = LOWER_FIFTH_PERCENTILE_Z) -> float:
    """Inverse LMS transform; unsupported quantiles fail instead of extrapolating."""
    z = _finite(z_score, "z-score")
    if parameters.power == 0:
        exponent = parameters.s * z
    else:
        product = parameters.power * parameters.s * z
        if not isfinite(product) or product <= -1:
            raise ValueError("LMS quantile is outside the transform domain")
        correction = 1.0 if product == 0 else log1p(product) / product
        exponent = correction * parameters.s * z
    try:
        value = parameters.m * exp(exponent)
    except OverflowError as error:
        raise ValueError("LMS quantile is outside the supported numeric range") from error
    return _finite(value, "LMS quantile", positive=True)


@dataclass(frozen=True, slots=True)
class PatternAssessment:
    phase: Phase
    label: PatternLabel
    ratio: Estimate | None
    ratio_below_lln: CheckState
    fvc_below_lln: CheckState
    reason: str
    clinician_interpretation: Literal["not_performed"] = "not_performed"

    def __post_init__(self) -> None:
        if self.phase not in ("pre", "post"):
            raise ValueError("pattern phase must be pre or post")
        if self.label not in (
            "not_assessed",
            "within_supplied_reference_range",
            "low_ratio",
            "preserved_ratio_low_fvc",
            "low_ratio_low_fvc",
            "indeterminate",
        ):
            raise ValueError("unsupported physiological observation label")
        if self.clinician_interpretation != "not_performed":
            raise ValueError("clinician interpretation must remain not_performed")
        _state(self.ratio_below_lln)
        _state(self.fvc_below_lln)
        _estimate(self.ratio)
        _text(self.reason)
        if self.label == "not_assessed":
            if (
                self.ratio is not None
                or self.ratio_below_lln != "unknown"
                or self.fvc_below_lln != "unknown"
            ):
                raise ValueError("unassessed patterns cannot contain comparison conclusions")
        elif self.ratio is None:
            raise ValueError("assessed patterns require an observed ratio")
        elif self.ratio.value < 0:
            raise ValueError("observed ratio must be nonnegative")
        comparisons = (self.ratio_below_lln, self.fvc_below_lln)
        expected: dict[str, tuple[CheckState, CheckState]] = {
            "within_supplied_reference_range": ("fail", "fail"),
            "low_ratio": ("pass", "fail"),
            "preserved_ratio_low_fvc": ("fail", "pass"),
            "low_ratio_low_fvc": ("pass", "pass"),
        }
        if self.label in expected and comparisons != expected[self.label]:
            raise ValueError("pattern label conflicts with reference comparisons")
        if self.label == "indeterminate" and "unknown" not in comparisons:
            raise ValueError("indeterminate pattern requires an uncertain comparison")


def _eligible(grade: MetricGrade) -> bool:
    return grade.grade in ("A", "B") and grade.repeatability == "pass" and grade.best_l is not None


def _admitted(reference: ReferenceValues | None) -> bool:
    return (
        reference is not None and reference.applicability_confirmed and reference.rights_confirmed
    )


def _below(value: Estimate, limit: float) -> CheckState:
    if value.high < limit:
        return "pass"
    if value.low >= limit:
        return "fail"
    return "unknown"


def _ratio(numerator: Estimate, denominator: Estimate) -> Estimate | None:
    if denominator.low <= 0:
        return None
    value = numerator.value / denominator.value
    lower = max(0.0, numerator.low) / denominator.high
    upper = numerator.high / denominator.low
    return Estimate(value, max(value - lower, upper - value), "derived")


def assess_pattern(session: SessionQuality, reference: ReferenceValues | None) -> PatternAssessment:
    """Conservative LLN observations only after complete A/B-quality evidence.

    The A/B gate is this adapter's conservative engineering policy. It does not
    imply that lower-quality clinical spirometry is useless to a clinician.
    """
    if not session.complete_inventory or not _eligible(session.fev1) or not _eligible(session.fvc):
        return PatternAssessment(
            session.phase,
            "not_assessed",
            None,
            "unknown",
            "unknown",
            "technical_quality_incomplete_or_not_repeatable",
        )
    if not _admitted(reference) or reference is None:
        return PatternAssessment(
            session.phase,
            "not_assessed",
            None,
            "unknown",
            "unknown",
            "reference_provenance_rights_or_applicability_unavailable",
        )
    if reference.lln_fev1_fvc is None or reference.lln_fvc_l is None:
        return PatternAssessment(
            session.phase,
            "not_assessed",
            None,
            "unknown",
            "unknown",
            "required_reference_values_unavailable",
        )
    fev1, fvc = session.fev1.best_l, session.fvc.best_l
    if fev1 is None or fvc is None:
        return PatternAssessment(
            session.phase, "not_assessed", None, "unknown", "unknown", "accepted_values_unavailable"
        )
    ratio = _ratio(fev1, fvc)
    if ratio is None:
        return PatternAssessment(
            session.phase, "not_assessed", None, "unknown", "unknown", "ratio_denominator_uncertain"
        )
    ratio_state, fvc_state = _below(ratio, reference.lln_fev1_fvc), _below(fvc, reference.lln_fvc_l)
    if "unknown" in (ratio_state, fvc_state):
        label: PatternLabel = "indeterminate"
    elif ratio_state == "pass":
        label = "low_ratio_low_fvc" if fvc_state == "pass" else "low_ratio"
    else:
        label = (
            "preserved_ratio_low_fvc" if fvc_state == "pass" else "within_supplied_reference_range"
        )
    return PatternAssessment(
        session.phase,
        label,
        ratio,
        ratio_state,
        fvc_state,
        "reference_comparison_not_diagnosis_restriction_requires_lung_volumes",
    )


@dataclass(frozen=True, slots=True)
class BronchodilatorMetric:
    status: CheckState
    change_percent_predicted: Estimate | None
    reason: str

    def __post_init__(self) -> None:
        _state(self.status)
        _estimate(self.change_percent_predicted)
        _text(self.reason)
        if self.status != "unknown" and self.change_percent_predicted is None:
            raise ValueError("bronchodilator conclusion requires a measured change")
        if self.change_percent_predicted is not None:
            if self.status == "pass" and self.change_percent_predicted.low <= 10.0:
                raise ValueError(
                    "positive response requires an interval strictly above ten percent"
                )
            if self.status == "fail" and self.change_percent_predicted.high > 10.0:
                raise ValueError("negative response conflicts with measurement uncertainty")


@dataclass(frozen=True, slots=True)
class BronchodilatorAssessment:
    fev1: BronchodilatorMetric
    fvc: BronchodilatorMetric
    exceeds_threshold: CheckState
    threshold_percent_predicted: float = 10.0
    clinician_interpretation: Literal["not_performed"] = "not_performed"

    def __post_init__(self) -> None:
        _metric(self.fev1)
        _metric(self.fvc)
        _state(self.exceeds_threshold)
        threshold = _finite(self.threshold_percent_predicted, "bronchodilator threshold")
        if threshold != 10.0:
            raise ValueError("bronchodilator threshold must remain ten percent predicted")
        if self.clinician_interpretation != "not_performed":
            raise ValueError("clinician interpretation must remain not_performed")
        statuses = (self.fev1.status, self.fvc.status)
        expected = "pass" if "pass" in statuses else "unknown" if "unknown" in statuses else "fail"
        if self.exceeds_threshold != expected:
            raise ValueError("overall bronchodilator response conflicts with metric observations")


def _response(
    before: MetricGrade, after: MetricGrade, predicted: float | None
) -> BronchodilatorMetric:
    if not _eligible(before) or not _eligible(after):
        return BronchodilatorMetric(
            "unknown", None, "technical_quality_incomplete_or_not_repeatable"
        )
    if predicted is None:
        return BronchodilatorMetric("unknown", None, "predicted_value_unavailable")
    first, second = before.best_l, after.best_l
    if first is None or second is None:
        return BronchodilatorMetric("unknown", None, "accepted_values_unavailable")
    # Decimal arithmetic preserves exact printed boundary examples such as 10%.
    value = float(
        (Decimal(str(second.value)) - Decimal(str(first.value))) * 100 / Decimal(str(predicted))
    )
    uncertainty = float(
        (Decimal(str(second.uncertainty)) + Decimal(str(first.uncertainty)))
        * 100
        / Decimal(str(predicted))
    )
    change = Estimate(value, uncertainty, "derived")
    status: CheckState = "unknown"
    if change.low > 10.0:
        status = "pass"
    elif change.high <= 10.0:
        status = "fail"
    return BronchodilatorMetric(status, change, "strictly_greater_than_10_percent_predicted")


def assess_bronchodilator(
    pre: SessionQuality,
    post: SessionQuality,
    reference: ReferenceValues | None,
    *,
    comparable: bool,
) -> BronchodilatorAssessment:
    """Compare eligible phases only when the caller establishes comparability."""
    _boolean(comparable, "comparable")
    if pre.phase != "pre" or post.phase != "post":
        raise ValueError("bronchodilator comparison requires pre then post phases")
    if pre.age_years != post.age_years:
        raise ValueError("bronchodilator comparison requires matching reference context")
    unknown = BronchodilatorMetric(
        "unknown", None, "comparability_or_reference_or_complete_inventory_unavailable"
    )
    if (
        not comparable
        or not pre.complete_inventory
        or not post.complete_inventory
        or not _admitted(reference)
        or reference is None
    ):
        return BronchodilatorAssessment(unknown, unknown, "unknown")
    fev1 = _response(pre.fev1, post.fev1, reference.predicted_fev1_l)
    fvc = _response(pre.fvc, post.fvc, reference.predicted_fvc_l)
    overall: CheckState = (
        "pass"
        if "pass" in (fev1.status, fvc.status)
        else "unknown"
        if "unknown" in (fev1.status, fvc.status)
        else "fail"
    )
    return BronchodilatorAssessment(fev1, fvc, overall)
