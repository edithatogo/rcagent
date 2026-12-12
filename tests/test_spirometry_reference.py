"""Invented reference coefficients only; no GLI source tables or patient data."""

from dataclasses import replace
from math import exp, inf, nan

import pytest
from hypothesis import given
from hypothesis import strategies as st

from adapters.spirometry_evidence.quality import (
    Estimate,
    ManeuverInput,
    OperatorObservations,
    Phase,
    SessionQuality,
    grade_session,
)
from adapters.spirometry_evidence.reference import (
    LMSParameters,
    PatternLabel,
    ReferenceValues,
    assess_bronchodilator,
    assess_pattern,
    lms_quantile,
    lms_z_score,
)


def reference() -> ReferenceValues:
    return ReferenceValues(
        "invented-equation",
        "synthetic-v1",
        "synthetic://reference-fixture",
        True,
        True,
        0.7,
        3.0,
        3.0,
        4.0,
    )


def session(
    fev1: float = 3.5,
    fvc: float = 4.0,
    *,
    phase: Phase = "pre",
    uncertainty: float = 0.0,
    complete: bool = True,
) -> SessionQuality:
    inputs = tuple(
        ManeuverInput(
            f"{phase}-synthetic-{i}",
            phase,
            Estimate(fev1, uncertainty),
            Estimate(fvc, uncertainty),
            Estimate(0.02),
            Estimate(5.0),
            Estimate(0.01),
            observations=OperatorObservations(
                False, False, False, False, False, False, False, False, True
            ),
        )
        for i in range(3)
    )
    return grade_session(inputs, phase=phase, age_years=40, complete_inventory=complete)


@pytest.mark.parametrize(
    ("fev1", "fvc", "label"),
    [
        (3.5, 4.0, "within_supplied_reference_range"),
        (2.0, 4.0, "low_ratio"),
        (2.0, 2.5, "preserved_ratio_low_fvc"),
        (1.0, 2.5, "low_ratio_low_fvc"),
    ],
)
def test_lln_observations_never_confirm_restriction_or_mixed_disease(
    fev1: float,
    fvc: float,
    label: PatternLabel,
) -> None:
    result = assess_pattern(session(fev1, fvc), reference())
    assert result.label == label
    assert result.phase == "pre"
    assert result.clinician_interpretation == "not_performed"
    assert "requires_lung_volumes" in result.reason


def test_no_fixed_ratio_or_eighty_percent_rule_is_used() -> None:
    # Same observed ratio changes its reference comparison only with supplied LLN.
    observed = session(2.6, 4.0)
    low_lln = replace(reference(), lln_fev1_fvc=0.6)
    assert assess_pattern(observed, low_lln).label == "within_supplied_reference_range"
    assert assess_pattern(observed, reference()).label == "low_ratio"
    high_prediction = replace(reference(), predicted_fvc_l=10.0)
    assert assess_pattern(session(), high_prediction).label == "within_supplied_reference_range"


def test_lln_equality_and_measurement_uncertainty() -> None:
    exact = assess_pattern(session(2.8, 4.0), reference())
    assert exact.ratio_below_lln == "fail"
    uncertain = assess_pattern(session(2.8, 4.0, uncertainty=0.01), reference())
    assert uncertain.label == "indeterminate"
    assert uncertain.ratio_below_lln == "unknown"
    assert assess_pattern(session(2.5, 3.0), reference()).fvc_below_lln == "fail"


def test_missing_quality_reference_provenance_and_applicability_abstain() -> None:
    complete = session()
    incomplete = session(complete=False)
    assert assess_pattern(incomplete, reference()).label == "not_assessed"
    uncertain_grade = replace(complete, fev1=replace(complete.fev1, grade=None))
    assert assess_pattern(uncertain_grade, reference()).label == "not_assessed"
    for supplied in (
        None,
        replace(reference(), rights_confirmed=False),
        replace(reference(), applicability_confirmed=False),
    ):
        assert assess_pattern(complete, supplied).label == "not_assessed"
    assert assess_pattern(complete, replace(reference(), lln_fev1_fvc=None)).label == "not_assessed"
    assert assess_pattern(complete, replace(reference(), lln_fvc_l=None)).label == "not_assessed"


def test_lms_closed_forms_and_default_fifth_percentile() -> None:
    # Invented median=4, coefficient of variation=0.1, L=1 gives (x/4 - 1)/.1.
    linear = LMSParameters(1.0, 4.0, 0.1)
    assert lms_z_score(4.4, linear) == pytest.approx(1.0)
    assert lms_quantile(linear, 1.0) == pytest.approx(4.4)
    assert lms_quantile(linear) == pytest.approx(3.342058549219411)
    logarithmic = LMSParameters(0.0, 4.0, 0.1)
    assert lms_z_score(4 * exp(0.1), logarithmic) == pytest.approx(1.0)
    assert lms_quantile(logarithmic, 1.0) == pytest.approx(4 * exp(0.1))
    negative = LMSParameters(-1.0, 4.0, 0.1)
    assert lms_quantile(negative, 1.0) == pytest.approx(4 / 0.9)
    for tiny_power in (5e-324, -5e-324, 1e-300):
        almost_logarithmic = LMSParameters(tiny_power, 4.0, 0.1)
        assert lms_quantile(almost_logarithmic, 1.0) == pytest.approx(4 * exp(0.1))
        assert lms_z_score(4 * exp(0.1), almost_logarithmic) == pytest.approx(1.0)


@given(
    power=st.floats(min_value=-0.5, max_value=0.5, allow_nan=False, allow_infinity=False),
    median=st.floats(min_value=0.1, max_value=10, allow_nan=False, allow_infinity=False),
    cv=st.floats(min_value=0.02, max_value=0.2, allow_nan=False, allow_infinity=False),
    z=st.floats(min_value=-3, max_value=3, allow_nan=False, allow_infinity=False),
)
def test_lms_round_trip_across_zero_power(power: float, median: float, cv: float, z: float) -> None:
    parameters = LMSParameters(power, median, cv)
    assert lms_z_score(lms_quantile(parameters, z), parameters) == pytest.approx(z, abs=2e-12)


def test_bronchodilator_threshold_is_strictly_greater_than_predicted_ten_percent() -> None:
    pre = session(2.0, 3.5)
    exact = assess_bronchodilator(
        pre, session(2.3, 3.5, phase="post"), reference(), comparable=True
    )
    assert exact.fev1.status == exact.exceeds_threshold == "fail"
    assert exact.fev1.change_percent_predicted == Estimate(10.0, basis="derived")
    # 0.3 L is 15% of baseline but only 10% of predicted: cannot use baseline.
    positive = assess_bronchodilator(
        pre, session(2.301, 3.5, phase="post"), reference(), comparable=True
    )
    assert positive.fev1.status == positive.exceeds_threshold == "pass"
    fvc_only = assess_bronchodilator(
        pre, session(2.0, 4.0, phase="post"), reference(), comparable=True
    )
    assert fvc_only.fev1.status == "fail"
    assert fvc_only.fvc.status == fvc_only.exceeds_threshold == "pass"
    negative = assess_bronchodilator(
        pre, session(1.8, 3.4, phase="post"), reference(), comparable=True
    )
    assert negative.fev1.change_percent_predicted is not None
    assert negative.fev1.change_percent_predicted.value < 0
    assert negative.exceeds_threshold == "fail"


def test_bronchodilator_uncertainty_and_eligibility_are_per_metric() -> None:
    pre, post = session(2.0, 3.5), session(2.3, 3.5, phase="post", uncertainty=0.01)
    uncertain = assess_bronchodilator(pre, post, reference(), comparable=True)
    assert uncertain.fev1.status == uncertain.exceeds_threshold == "unknown"
    unqualified_fev = replace(post, fev1=replace(post.fev1, grade=None))
    result = assess_bronchodilator(pre, unqualified_fev, reference(), comparable=True)
    assert result.fev1.status == "unknown"
    assert result.fvc.status == "fail"
    no_predicted_fvc = replace(reference(), predicted_fvc_l=None)
    positive = assess_bronchodilator(
        pre, session(2.4, 3.5, phase="post"), no_predicted_fvc, comparable=True
    )
    assert positive.fvc.status == "unknown"
    assert positive.exceeds_threshold == "pass"


def test_bronchodilator_requires_complete_comparable_correct_phases() -> None:
    pre, post = session(), session(phase="post")
    assert (
        assess_bronchodilator(pre, post, reference(), comparable=False).exceeds_threshold
        == "unknown"
    )
    assert assess_bronchodilator(pre, post, None, comparable=True).exceeds_threshold == "unknown"
    assert (
        assess_bronchodilator(
            session(complete=False), post, reference(), comparable=True
        ).exceeds_threshold
        == "unknown"
    )
    with pytest.raises(ValueError, match="requires pre then post"):
        assess_bronchodilator(post, pre, reference(), comparable=True)
    with pytest.raises(ValueError, match="matching reference context"):
        assess_bronchodilator(pre, replace(post, age_years=41), reference(), comparable=True)


@pytest.mark.parametrize("value", [nan, inf, -inf, True])
def test_invalid_reference_and_coefficient_inputs(value: float) -> None:
    with pytest.raises(ValueError, match=r"finite number|numeric range"):
        replace(reference(), lln_fvc_l=value)
    with pytest.raises(ValueError, match=r"finite number|numeric range"):
        LMSParameters(value, 4, 0.1)
    with pytest.raises(ValueError, match=r"finite number|numeric range"):
        lms_z_score(value, LMSParameters(1, 4, 0.1))
    with pytest.raises(ValueError, match=r"finite number|numeric range"):
        lms_quantile(LMSParameters(1, 4, 0.1), value)


def test_reference_domain_provenance_and_lms_overflow_fail_closed() -> None:
    with pytest.raises(ValueError, match="bounded nonempty"):
        replace(reference(), source="")
    with pytest.raises(ValueError, match="ratio must use a fraction"):
        replace(reference(), lln_fev1_fvc=70.0)
    with pytest.raises(ValueError, match="LLN must be below"):
        replace(reference(), lln_fvc_l=4.0)
    with pytest.raises(ValueError, match="numeric range"):
        LMSParameters(0, 0, 0.1)
    with pytest.raises(ValueError, match="numeric range"):
        LMSParameters(0, 4, -0.1)
    with pytest.raises(ValueError, match="transform domain"):
        lms_quantile(LMSParameters(1, 4, 1), -1)
    with pytest.raises(ValueError, match="supported numeric range"):
        lms_quantile(LMSParameters(0, 4, 1e308), 2)
    with pytest.raises(ValueError, match="supported numeric range"):
        lms_z_score(1e308, LMSParameters(10, 1, 0.1))


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"clinician_interpretation": "performed"}, "must remain not_performed"),
        ({"label": "confirmed_restriction"}, "unsupported physiological"),
        ({"phase": "invented"}, "phase must be"),
        ({"ratio_below_lln": "positive"}, "reference status"),
        ({"ratio": 0.8}, "typed Estimate"),
        ({"ratio": None}, "require an observed ratio"),
        ({"ratio": Estimate(-0.1)}, "ratio must be nonnegative"),
        ({"reason": ""}, "bounded nonempty"),
        ({"label": "low_ratio"}, "label conflicts"),
        ({"label": "indeterminate"}, "requires an uncertain comparison"),
        ({"label": "not_assessed"}, "cannot contain comparison conclusions"),
    ],
)
def test_pattern_runtime_rejects_authority_and_schema_forgery(
    changes: dict[str, object],
    message: str,
) -> None:
    original = assess_pattern(session(), reference())
    with pytest.raises(ValueError, match=message):
        replace(original, **changes)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"clinician_interpretation": "performed"}, "must remain not_performed"),
        ({"threshold_percent_predicted": 9.0}, "threshold must remain"),
        ({"threshold_percent_predicted": True}, "finite number"),
        ({"fev1": True}, "typed metric observations"),
        ({"exceeds_threshold": "positive"}, "reference status"),
        ({"exceeds_threshold": "pass"}, "conflicts with metric observations"),
    ],
)
def test_bronchodilator_authority_and_threshold_cannot_be_overridden(
    changes: dict[str, object],
    message: str,
) -> None:
    original = assess_bronchodilator(session(), session(phase="post"), reference(), comparable=True)
    with pytest.raises(ValueError, match=message):
        replace(original, **changes)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"status": "positive"}, "reference status"),
        ({"change_percent_predicted": None}, "requires a measured change"),
        ({"change_percent_predicted": 0.0}, "typed Estimate"),
        ({"status": "pass"}, "strictly above ten percent"),
        ({"change_percent_predicted": Estimate(20.0)}, "conflicts with measurement uncertainty"),
    ],
)
def test_bronchodilator_metric_must_agree_with_measured_interval(
    changes: dict[str, object],
    message: str,
) -> None:
    original = assess_bronchodilator(session(), session(phase="post"), reference(), comparable=True)
    with pytest.raises(ValueError, match=message):
        replace(original.fev1, **changes)
