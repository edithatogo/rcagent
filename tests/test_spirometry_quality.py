"""Invented physiological examples and adversarial evidence-boundary tests."""

from dataclasses import FrozenInstanceError, replace
from math import exp, inf, nan, nextafter

import pytest
from hypothesis import given
from hypothesis import strategies as st

from adapters.spirometry_evidence.quality import (
    CheckState,
    Estimate,
    Grade,
    ManeuverAssessment,
    ManeuverInput,
    MetricGrade,
    OperatorObservations,
    Phase,
    SessionQuality,
    analyse_volume_time,
    assess_manoeuvre,
    grade_session,
)


def observations() -> OperatorObservations:
    return OperatorObservations(False, False, False, False, False, False, False, False, True)


def manoeuvre(
    identifier: str = "invented-1",
    *,
    phase: Phase = "pre",
    fev1: float = 3.5,
    fvc: float = 4.0,
) -> ManeuverInput:
    return ManeuverInput(
        identifier,
        phase,
        Estimate(fev1),
        Estimate(fvc),
        Estimate(0.02),
        Estimate(5.0),
        Estimate(0.01),
        observations=observations(),
    )


def state(result: ManeuverAssessment, name: str) -> CheckState:
    return next(check.status for check in result.checks if check.name == name)


def test_unknown_operator_evidence_cannot_be_inferred_from_clean_curves() -> None:
    supplied = replace(manoeuvre(), observations=OperatorObservations())
    result = assess_manoeuvre(supplied, age_years=40)
    assert result.fev1.acceptable == result.fvc.acceptable == "unknown"
    assert result.fev1.usable == result.fvc.usable == "unknown"
    assert state(result, "bev") == "pass"
    attribute = "phase"
    with pytest.raises(FrozenInstanceError):
        setattr(supplied, attribute, "post")


@pytest.mark.parametrize(
    ("changed", "fev_accept", "fvc_accept", "fev_usable", "fvc_usable"),
    [
        (replace(observations(), cough_first_second=True), "fail", "pass", "fail", "pass"),
        (
            replace(observations(), glottic_closure_first_second=True),
            "fail",
            "fail",
            "fail",
            "fail",
        ),
        (
            replace(observations(), premature_termination_first_second=True),
            "fail",
            "fail",
            "fail",
            "fail",
        ),
        (replace(observations(), glottic_closure_later=True), "pass", "fail", "pass", "pass"),
        (replace(observations(), premature_termination_later=True), "pass", "fail", "pass", "pass"),
        (replace(observations(), leak=True), "fail", "fail", "pass", "pass"),
        (replace(observations(), obstructed_mouthpiece=True), "fail", "fail", "pass", "pass"),
        (replace(observations(), faulty_zero_flow=True), "fail", "fail", "fail", "fail"),
        (replace(observations(), inspiration_complete=False), "fail", "fail", "pass", "pass"),
        (replace(observations(), inspiration_complete=None), "unknown", "unknown", "pass", "pass"),
    ],
)
def test_metric_specific_ats_table_7(
    changed: OperatorObservations,
    fev_accept: CheckState,
    fvc_accept: CheckState,
    fev_usable: CheckState,
    fvc_usable: CheckState,
) -> None:
    result = assess_manoeuvre(replace(manoeuvre(), observations=changed), age_years=40)
    assert (result.fev1.acceptable, result.fvc.acceptable) == (fev_accept, fvc_accept)
    assert (result.fev1.usable, result.fvc.usable) == (fev_usable, fvc_usable)


def test_known_failure_dominates_other_missing_evidence() -> None:
    result = assess_manoeuvre(
        ManeuverInput(
            "invented", "pre", observations=OperatorObservations(cough_first_second=True)
        ),
        age_years=40,
    )
    assert result.fev1.acceptable == result.fev1.usable == "fail"
    assert result.fvc.acceptable == "unknown"


@pytest.mark.parametrize(("fvc", "limit"), [(2.0, 0.1), (4.0, 0.2), (5.0, 0.25)])
def test_bev_threshold_is_inclusive_and_uses_greater_limit(fvc: float, limit: float) -> None:
    base = replace(manoeuvre(fev1=fvc * 0.8, fvc=fvc), bev_l=Estimate(limit))
    assert state(assess_manoeuvre(base, age_years=40), "bev") == "pass"
    too_high = replace(base, bev_l=Estimate(nextafter(limit, inf)))
    assert state(assess_manoeuvre(too_high, age_years=40), "bev") == "fail"
    uncertain = replace(base, bev_l=Estimate(limit, 0.001, "scan_estimate"))
    assert state(assess_manoeuvre(uncertain, age_years=40), "bev") == "unknown"


def test_bev_fvc_uncertainty_changes_threshold_without_optimistic_choice() -> None:
    base = replace(manoeuvre(), fvc_l=Estimate(4.0, 0.2), bev_l=Estimate(0.2))
    assert state(assess_manoeuvre(base, age_years=40), "bev") == "unknown"
    assert state(assess_manoeuvre(replace(base, bev_l=None), age_years=40), "bev") == "unknown"
    assert state(assess_manoeuvre(replace(base, fvc_l=None), age_years=40), "bev") == "unknown"


def test_inspiration_difference_needs_operator_and_respects_equality() -> None:
    good = replace(manoeuvre(), fivc_l=Estimate(4.2))
    assert state(assess_manoeuvre(good, age_years=40), "inspiration_complete") == "pass"
    failed = replace(good, fivc_l=Estimate(4.201))
    assert state(assess_manoeuvre(failed, age_years=40), "inspiration_complete") == "fail"
    unknown = replace(good, observations=replace(observations(), inspiration_complete=None))
    assert state(assess_manoeuvre(unknown, age_years=40), "inspiration_complete") == "unknown"
    uncertain = replace(good, fivc_l=Estimate(4.2, 0.01))
    assert state(assess_manoeuvre(uncertain, age_years=40), "inspiration_complete") == "unknown"


def test_eofe_alternatives_include_exact_limits_and_no_six_second_minimum() -> None:
    plateau = replace(manoeuvre(), expiration_s=Estimate(1.5), last_second_change_l=Estimate(0.025))
    result = assess_manoeuvre(plateau, age_years=6)
    assert state(result, "eofe") == "pass"
    assert result.fvc.acceptable == "pass"
    prolonged = replace(
        manoeuvre(), expiration_s=Estimate(15.0), last_second_change_l=Estimate(0.5)
    )
    assert state(assess_manoeuvre(prolonged, age_years=40), "eofe") == "pass"
    uncertain_duration = replace(prolonged, expiration_s=Estimate(15.0, 0.01))
    assert state(assess_manoeuvre(uncertain_duration, age_years=40), "eofe") == "unknown"
    no_plateau = replace(manoeuvre("later"), last_second_change_l=Estimate(0.2))
    assert (
        state(assess_manoeuvre(no_plateau, age_years=40, prior_manoeuvres=(manoeuvre(),)), "eofe")
        == "pass"
    )


def test_early_cutoff_keeps_fev1_separate_from_fvc() -> None:
    evidence = replace(
        manoeuvre("later", fvc=3.5, fev1=3.0),
        last_second_change_l=Estimate(0.2),
        expiration_s=Estimate(2.0),
    )
    result = assess_manoeuvre(evidence, age_years=40, prior_manoeuvres=(manoeuvre(),))
    assert result.fev1.acceptable == "pass"
    assert result.fvc.acceptable == "fail"
    assert result.fvc.usable == "pass"
    short = replace(evidence, expiration_s=Estimate(0.8))
    short_result = assess_manoeuvre(short, age_years=40)
    assert short_result.fev1.usable == "fail"
    assert state(short_result, "eofe_plateau") == "fail"


def test_missing_and_uncertain_timing_and_plateau_are_not_zero() -> None:
    missing = replace(manoeuvre(), expiration_s=None, last_second_change_l=None)
    result = assess_manoeuvre(missing, age_years=40)
    assert result.fev1.usable == "unknown"
    assert result.fvc.acceptable == "unknown"
    uncertain = replace(
        manoeuvre(), expiration_s=Estimate(1.0, 0.1), last_second_change_l=Estimate(0.01)
    )
    assert state(assess_manoeuvre(uncertain, age_years=40), "eofe_plateau") == "unknown"
    assert (
        state(
            assess_manoeuvre(
                replace(manoeuvre(), last_second_change_l=Estimate(0.025, 0.002)), age_years=40
            ),
            "eofe_plateau",
        )
        == "unknown"
    )


@pytest.mark.parametrize(
    ("count", "difference", "expected"),
    [(3, 0.15, "A"), (2, 0.15, "B"), (3, 0.2, "C"), (2, 0.25, "D"), (3, 0.251, "E"), (1, 0.0, "E")],
)
def test_independent_session_grades(count: int, difference: float, expected: Grade) -> None:
    inputs = tuple(
        manoeuvre(f"trial-{i}", fev1=3.5 if i == 0 else 3.5 - difference, fvc=4.0)
        for i in range(count)
    )
    result = grade_session(inputs, phase="pre", age_years=40, complete_inventory=True)
    assert result.fev1.grade == expected
    assert result.fvc.grade == ("A" if count >= 3 else "B" if count == 2 else "E")


@pytest.mark.parametrize(
    ("age", "difference", "expected"),
    [(6, 0.10, "A"), (6, 0.15, "C"), (6, 0.20, "D"), (6, 0.201, "E"), (6.001, 0.15, "A")],
)
def test_child_and_adult_boundaries(age: float, difference: float, expected: Grade) -> None:
    inputs = tuple(
        manoeuvre(f"child-{i}", fev1=0.9 if i == 0 else 0.9 - difference, fvc=1.2) for i in range(3)
    )
    result = grade_session(inputs, phase="pre", age_years=age, complete_inventory=True)
    assert result.fev1.grade == expected


def test_child_repeatability_uses_ten_percent_when_greater() -> None:
    inputs = (manoeuvre("a", fev1=2.0), manoeuvre("b", fev1=1.8))
    result = grade_session(inputs, phase="pre", age_years=6, complete_inventory=True)
    assert result.fev1.grade == "B"
    assert result.fev1.tolerance_l == Estimate(0.2, basis="derived")


def test_session_grades_u_f_and_incomplete_are_distinct() -> None:
    usable = replace(manoeuvre(), observations=replace(observations(), leak=True))
    result = grade_session((usable,), phase="pre", age_years=40, complete_inventory=True)
    assert result.fev1.grade == result.fvc.grade == "U"
    failed = replace(manoeuvre(), bev_l=Estimate(0.3))
    result = grade_session((failed,), phase="pre", age_years=40, complete_inventory=True)
    assert result.fev1.grade == result.fvc.grade == "F"
    selected = grade_session((manoeuvre(),), phase="pre", age_years=40, complete_inventory=False)
    assert selected.fev1.grade is None
    unknown = replace(manoeuvre(), observations=OperatorObservations())
    result = grade_session((unknown,), phase="pre", age_years=40, complete_inventory=True)
    assert result.fev1.grade is None
    empty = grade_session((), phase="pre", age_years=40, complete_inventory=True)
    assert empty.fvc.grade is None


def test_uncertain_session_boundary_cannot_receive_definitive_grade() -> None:
    inputs = (
        replace(manoeuvre("a", fev1=3.5), fev1_l=Estimate(3.5, 0.01)),
        manoeuvre("b", fev1=3.35),
    )
    result = grade_session(inputs, phase="pre", age_years=40, complete_inventory=True)
    assert result.fev1.grade is None
    assert result.fev1.repeatability == "unknown"


def test_first_provisional_eofe_requires_order_and_subsequent_corroboration() -> None:
    inputs = tuple(
        replace(manoeuvre(f"trial-{i}"), last_second_change_l=Estimate(0.2)) for i in range(3)
    )
    assessed = grade_session(inputs, phase="pre", age_years=40, complete_inventory=True)
    assert assessed.fvc.grade == "A"
    assert any(
        check.reason == "subsequent_same_phase_fvc_corroboration"
        for check in assessed.manoeuvres[0].checks
    )
    unknown_order = grade_session(
        inputs,
        phase="pre",
        age_years=40,
        complete_inventory=True,
        acquisition_order_confirmed=False,
    )
    assert unknown_order.fvc.grade is None
    assert not unknown_order.acquisition_order_confirmed
    inconsistent = (inputs[0], manoeuvre("much-lower", fev1=2.0, fvc=2.5))
    assert (
        grade_session(inconsistent, phase="pre", age_years=40, complete_inventory=True).fvc.grade
        is None
    )


def test_inventory_identity_and_phase_collisions_fail_closed() -> None:
    with pytest.raises(ValueError, match="duplicate manoeuvre identity"):
        grade_session(
            (manoeuvre(), manoeuvre()), phase="pre", age_years=40, complete_inventory=True
        )
    with pytest.raises(ValueError, match="phase does not match"):
        grade_session(
            (manoeuvre(phase="post"),), phase="pre", age_years=40, complete_inventory=True
        )
    with pytest.raises(ValueError, match="duplicate manoeuvre identity"):
        assess_manoeuvre(manoeuvre(), age_years=40, prior_manoeuvres=(manoeuvre(),))


def smooth_samples(stop: float = 5.0, step: float = 0.01) -> tuple[tuple[float, float], ...]:
    return tuple(
        (round(i * step, 8), 4 * (1 - exp(-2 * max(0, i * step))))
        for i in range(-20, int(stop / step) + 1)
    )


def test_curve_estimates_have_units_and_fev1_includes_bev() -> None:
    samples = tuple(
        (
            i / 100,
            0.0
            if i < 0
            else 20 * (i / 100) ** 2
            if i < 10
            else 0.2 + 4 * (i / 100 - 0.1)
            if i < 100
            else 3.8,
        )
        for i in range(-20, 301)
    )
    result = analyse_volume_time(samples, baseline_complete=True)
    assert result.time_zero_s is not None
    assert result.time_zero_s.value == pytest.approx(0.05)
    assert result.bev_l is not None
    assert result.bev_l.value == pytest.approx(0.05)
    assert result.fev1_l is not None
    assert result.fev1_l.value == pytest.approx(3.8)
    assert result.fvc_l is not None
    assert result.fvc_l.value == pytest.approx(3.8)
    assert result.pef_l_s is not None
    assert result.pef_l_s.value == pytest.approx(4.0)
    assert result.last_second_change_l == Estimate(0.0, basis="scan_estimate")


def test_curve_refuses_missing_baseline_timing_resolution_and_flat_signal() -> None:
    missing = analyse_volume_time(smooth_samples(), baseline_complete=False)
    assert missing.bev_l is missing.fev1_l is missing.fvc_l is None
    assert "baseline_unverified" in missing.flags
    coarse = analyse_volume_time(smooth_samples(step=0.1), baseline_complete=True)
    assert coarse.bev_l is None
    assert "start_time_resolution_insufficient" in coarse.flags
    flat = analyse_volume_time(((0.0, 0.0), (0.1, 0.0), (0.2, 0.0)), baseline_complete=True)
    assert flat.pef_l_s is flat.time_zero_s is flat.fvc_l is None
    outside = analyse_volume_time(smooth_samples(), baseline_complete=True, time_zero_s=100)
    assert outside.bev_l is None
    unresolved = analyse_volume_time(
        smooth_samples(), baseline_complete=True, volume_uncertainty_l=0.1
    )
    assert unresolved.bev_l is None
    time_uncertain = analyse_volume_time(
        smooth_samples(), baseline_complete=True, time_uncertainty_s=0.1
    )
    assert time_uncertain.pef_l_s is time_uncertain.bev_l is None


def test_inferred_tangent_uncertainty_cannot_be_laundered_into_bev() -> None:
    # Reviewer counterexample: bounded changes to two peak-segment endpoints
    # move t0 and BEV outside the former reported +/-0.003 L BEV interval.
    samples = tuple((i / 100, 4 * (1 - exp(-i / 100)) * (1 - exp(-i / 10))) for i in range(601))
    peak_index = max(
        range(len(samples) - 1),
        key=lambda i: (samples[i + 1][1] - samples[i][1]) / 0.01,
    )
    changed = tuple(
        (
            time,
            volume - 0.003
            if i == peak_index
            else volume + 0.003
            if i == peak_index + 1
            else volume,
        )
        for i, (time, volume) in enumerate(samples)
    )
    exact = analyse_volume_time(samples, baseline_complete=True)
    perturbation = analyse_volume_time(changed, baseline_complete=True)
    assert exact.bev_l is not None
    assert perturbation.bev_l is not None
    assert abs(perturbation.bev_l.value - exact.bev_l.value) > 0.003
    for trace in (samples, changed):
        uncertain = analyse_volume_time(trace, baseline_complete=True, volume_uncertainty_l=0.003)
        assert uncertain.time_zero_s is uncertain.bev_l is uncertain.fev1_l is None
        assert "inferred_time_zero_uncertainty_unresolved" in uncertain.flags
    supplied_origin = analyse_volume_time(
        samples,
        baseline_complete=True,
        time_zero_s=0.04,
        volume_uncertainty_l=0.003,
        time_uncertainty_s=0.001,
    )
    assert supplied_origin.bev_l is not None
    assert supplied_origin.bev_l.uncertainty > 0.003


def test_signed_volume_quantisation_is_preserved_and_bounded() -> None:
    trace = ((-0.02, -0.002), (-0.01, -0.001), (0.0, 0.0), (0.01, 0.02))
    result = analyse_volume_time(trace, baseline_complete=False, volume_uncertainty_l=0.002)
    assert "signed_volume_within_uncertainty" in result.flags
    assert result.fvc_l is result.fev1_l is result.bev_l is None
    assert trace[0][1] == -0.002
    with pytest.raises(ValueError, match=r"sample volume.*numeric range"):
        analyse_volume_time(trace, baseline_complete=False, volume_uncertainty_l=0.0019)


def test_cough_like_spike_and_cutoff_are_flags_without_operator_conclusions() -> None:
    cough = tuple((time, value + (0.3 if time >= 0.5 else 0)) for time, value in smooth_samples())
    flagged = analyse_volume_time(cough, baseline_complete=True, time_zero_s=0)
    assert "cough_like_first_second" in flagged.flags
    unknown_time = analyse_volume_time(cough, baseline_complete=False)
    assert "cough_like_timing_unknown" in unknown_time.flags
    cutoff = analyse_volume_time(smooth_samples(stop=0.8), baseline_complete=True, time_zero_s=0)
    assert "possible_early_termination" in cutoff.flags
    assert cutoff.fev1_l is None
    stopped = tuple(
        (time, value if time < 0.5 else 4 * (1 - exp(-1))) for time, value in smooth_samples()
    )
    abrupt = analyse_volume_time(stopped, baseline_complete=True, time_zero_s=0)
    assert "abrupt_cutoff_before_plateau" in abrupt.flags
    assert abrupt.last_second_change_l is not None
    assert abrupt.last_second_change_l.value == 0


def test_nonmonotonic_trace_cannot_supply_monotonic_volume_measurements() -> None:
    corrupted = tuple(
        (time, value - (0.3 if time == 0.5 else 0)) for time, value in smooth_samples()
    )
    result = analyse_volume_time(corrupted, baseline_complete=True, time_zero_s=0)
    assert "non_monotonic_volume" in result.flags
    assert result.fev1_l is result.fvc_l is result.bev_l is result.last_second_change_l is None


@given(shift=st.floats(min_value=-50, max_value=50, allow_nan=False, allow_infinity=False))
def test_curve_time_translation_preserves_physical_measurements(shift: float) -> None:
    base = analyse_volume_time(smooth_samples(), baseline_complete=True, time_zero_s=0)
    shifted = analyse_volume_time(
        tuple((time + shift, volume) for time, volume in smooth_samples()),
        baseline_complete=True,
        time_zero_s=shift,
    )
    assert shifted.fev1_l is not None
    assert base.fev1_l is not None
    assert shifted.fev1_l.value == pytest.approx(base.fev1_l.value)
    assert shifted.fvc_l == base.fvc_l


@pytest.mark.parametrize("value", [nan, inf, -inf, True])
def test_nonfinite_and_boolean_numeric_inputs_are_rejected(value: float) -> None:
    with pytest.raises(ValueError, match=r"finite number|numeric range"):
        Estimate(value)
    with pytest.raises(ValueError, match=r"finite number|numeric range"):
        assess_manoeuvre(manoeuvre(), age_years=value)
    with pytest.raises(ValueError, match=r"finite number|numeric range"):
        analyse_volume_time(((0.0, 0.0), (0.1, 0.2), (0.2, value)), baseline_complete=True)


def test_domain_errors_are_explicit() -> None:
    with pytest.raises(ValueError, match=r"uncertainty.*range"):
        Estimate(1.0, -0.1)
    with pytest.raises(ValueError, match="interval must be finite"):
        Estimate(1e308, 1e308)
    with pytest.raises(ValueError, match="FVC interval must be positive"):
        replace(manoeuvre(), fvc_l=Estimate(0))
    with pytest.raises(ValueError, match="FIVC interval must be positive"):
        replace(manoeuvre(), fivc_l=Estimate(0))
    with pytest.raises(ValueError, match="FEV1 cannot exceed"):
        replace(manoeuvre(), fev1_l=Estimate(5))
    with pytest.raises(ValueError, match="nonnegative estimates"):
        replace(manoeuvre(), bev_l=Estimate(-0.1))
    with pytest.raises(ValueError, match="bounded identifier"):
        replace(manoeuvre(), manoeuvre_id="")
    with pytest.raises(ValueError, match=r"age_years.*range"):
        assess_manoeuvre(manoeuvre(), age_years=121)
    with pytest.raises(ValueError, match="increase strictly"):
        analyse_volume_time(((0.0, 0.0), (0.0, 0.1), (1.0, 0.2)), baseline_complete=True)
    with pytest.raises(ValueError, match="at least three points"):
        analyse_volume_time((), baseline_complete=True)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"status": "positive"}, "quality status"),
        ({"observed": 0.1}, "must be an Estimate"),
        ({"threshold_low": 1.0, "threshold_high": None}, "requires both bounds"),
        ({"threshold_low": 2.0, "threshold_high": 1.0}, "must be ordered"),
        ({"name": ""}, "bounded nonempty"),
    ],
)
def test_quality_check_runtime_schema(changes: dict[str, object], message: str) -> None:
    original = assess_manoeuvre(manoeuvre(), age_years=40).checks[0]
    with pytest.raises(ValueError, match=message):
        replace(original, **changes)


def test_runtime_metric_quality_and_assessment_consistency() -> None:
    assessed = assess_manoeuvre(manoeuvre(), age_years=40)
    with pytest.raises(ValueError, match="acceptable measurement must be usable"):
        replace(assessed.fev1, usable="unknown")
    with pytest.raises(ValueError, match="unusable measurement cannot be acceptable"):
        replace(assessed.fev1, usable="fail", acceptable="unknown")
    with pytest.raises(ValueError, match="phase must be"):
        replace(assessed, phase="unknown")
    with pytest.raises(ValueError, match="typed metric quality"):
        replace(assessed, fev1=True)
    with pytest.raises(ValueError, match="typed quality checks"):
        replace(assessed, checks=())
    with pytest.raises(ValueError, match="duplicate quality check"):
        replace(assessed, checks=(assessed.checks[0], assessed.checks[0]))


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"grade": "certified"}, "unsupported technical"),
        ({"acceptable_count": True}, "counts must be"),
        ({"usable_count": 0}, "cannot exceed usable"),
        ({"best_l": True}, "must be nonnegative Estimates"),
        ({"best_l": None}, "best value requires"),
        ({"acceptable_count": 2}, "grade A requires"),
        ({"grade": "B"}, "grade B requires"),
        ({"grade": "C"}, "grade C/D requires"),
        ({"grade": "E"}, "grade E requires"),
        ({"grade": "U"}, "grade U requires"),
        ({"grade": "F"}, "grade F requires"),
    ],
)
def test_runtime_grade_cannot_claim_unsupported_quality(
    changes: dict[str, object],
    message: str,
) -> None:
    original = grade_session(
        tuple(manoeuvre(f"m-{i}") for i in range(3)),
        phase="pre",
        age_years=40,
        complete_inventory=True,
    )
    with pytest.raises(ValueError, match=message):
        replace(original.fev1, **changes)


def test_runtime_session_schema_rejects_conflicting_and_incomplete_grade() -> None:
    original = grade_session(
        tuple(manoeuvre(f"m-{i}") for i in range(3)),
        phase="pre",
        age_years=40,
        complete_inventory=True,
    )
    with pytest.raises(ValueError, match="phase must be"):
        replace(original, phase="unknown")
    with pytest.raises(ValueError, match="declarations must be bool"):
        replace(original, complete_inventory=1)
    with pytest.raises(ValueError, match="typed manoeuvre assessments"):
        replace(original, manoeuvres=(True,))
    with pytest.raises(ValueError, match="phase does not match"):
        replace(original, phase="post")
    with pytest.raises(ValueError, match="duplicate manoeuvre identity"):
        replace(original, manoeuvres=(original.manoeuvres[0], original.manoeuvres[0]))
    with pytest.raises(ValueError, match="typed metric grades"):
        replace(original, fev1=True)
    with pytest.raises(ValueError, match="complete nonempty inventory"):
        replace(original, complete_inventory=False)


def _session_from_observations(
    declared: tuple[OperatorObservations, ...], *, complete_inventory: bool = True
) -> SessionQuality:
    return grade_session(
        tuple(
            replace(manoeuvre(f"retained-{index}"), observations=item)
            for index, item in enumerate(declared)
        ),
        phase="pre",
        age_years=40,
        complete_inventory=complete_inventory,
    )


def test_session_cannot_promote_unknown_assessments_with_forged_b_grades() -> None:
    known = _session_from_observations((observations(), observations()))
    unknown = _session_from_observations((OperatorObservations(), OperatorObservations()))
    assert known.fev1.grade == known.fvc.grade == "B"
    assert unknown.fev1.grade is unknown.fvc.grade is None
    assert all(
        item.fev1.acceptable == item.fvc.acceptable == "unknown" for item in unknown.manoeuvres
    )
    with pytest.raises(ValueError, match="grade counts differ from retained manoeuvre assessments"):
        replace(unknown, fev1=known.fev1, fvc=known.fvc)


@pytest.mark.parametrize("complete_inventory", [False, True])
@pytest.mark.parametrize("metric", ["fev1", "fvc"])
@pytest.mark.parametrize(("acceptable", "usable"), [(0, 2), (2, 2), (1, 1), (1, 3)])
def test_session_counts_match_retained_outcomes_even_without_a_grade(
    complete_inventory: bool, metric: str, acceptable: int, usable: int
) -> None:
    result = _session_from_observations(
        (
            observations(),
            replace(observations(), leak=True),
            replace(observations(), faulty_zero_flow=True),
        ),
        complete_inventory=complete_inventory,
    )
    original = result.fev1 if metric == "fev1" else result.fvc
    assert (original.acceptable_count, original.usable_count) == (1, 2)
    # Each altered summary is valid in isolation, including its optional best
    # value, but it overstates or understates the retained assessment counts.
    altered = MetricGrade(
        None,
        "unknown",
        acceptable,
        usable,
        original.best_l if acceptable else None,
        None,
        None,
        "invented_summary_for_a_different_inventory",
    )
    with pytest.raises(ValueError, match="grade counts differ from retained manoeuvre assessments"):
        replace(result, **{metric: altered})


@pytest.mark.parametrize("metric", ["fev1", "fvc"])
def test_matching_counts_cannot_hide_an_additional_unknown_attempt(metric: str) -> None:
    known = _session_from_observations((observations(), observations()))
    incomplete_quality = _session_from_observations(
        (observations(), observations(), OperatorObservations())
    )
    original = incomplete_quality.fev1 if metric == "fev1" else incomplete_quality.fvc
    altered = known.fev1 if metric == "fev1" else known.fvc
    assert original.grade is None
    assert original.acceptable_count == altered.acceptable_count == 2
    assert original.usable_count == altered.usable_count == 2
    with pytest.raises(
        ValueError, match="grade requires known quality for every retained manoeuvre"
    ):
        replace(incomplete_quality, **{metric: altered})


@pytest.mark.parametrize("metric", ["fev1", "fvc"])
@pytest.mark.parametrize(
    ("uncertain", "known", "forged_grade"),
    [
        (
            replace(observations(), inspiration_complete=None),
            replace(observations(), inspiration_complete=False),
            "U",
        ),
        (
            replace(observations(), leak=True, faulty_zero_flow=None),
            replace(observations(), leak=True, faulty_zero_flow=True),
            "F",
        ),
    ],
)
def test_unknown_quality_cannot_be_relabelled_as_usable_or_failed(
    metric: str, uncertain: OperatorObservations, known: OperatorObservations, forged_grade: Grade
) -> None:
    original = _session_from_observations((uncertain, uncertain))
    donor = _session_from_observations((known, known))
    before = original.fev1 if metric == "fev1" else original.fvc
    altered = donor.fev1 if metric == "fev1" else donor.fvc
    assert before.grade is None
    assert altered.grade == forged_grade
    assert (before.acceptable_count, before.usable_count) == (
        altered.acceptable_count,
        altered.usable_count,
    )
    with pytest.raises(
        ValueError, match="grade requires known quality for every retained manoeuvre"
    ):
        replace(original, **{metric: altered})


@pytest.mark.parametrize("complete_inventory", [False, True])
@pytest.mark.parametrize(
    ("declared", "fev1", "fvc"),
    [
        (observations(), ("B", 2, 2), ("B", 2, 2)),
        (OperatorObservations(), (None, 0, 0), (None, 0, 0)),
        (OperatorObservations(faulty_zero_flow=True), ("F", 0, 0), ("F", 0, 0)),
        (replace(observations(), leak=True), ("U", 0, 2), ("U", 0, 2)),
        (replace(observations(), inspiration_complete=None), (None, 0, 2), (None, 0, 2)),
        (replace(observations(), cough_first_second=True), ("F", 0, 0), ("B", 2, 2)),
        (replace(observations(), cough_first_second=None), (None, 0, 0), ("B", 2, 2)),
        (replace(observations(), glottic_closure_later=True), ("B", 2, 2), ("U", 0, 2)),
        (replace(observations(), glottic_closure_later=None), ("B", 2, 2), (None, 0, 2)),
    ],
)
def test_assessed_sessions_preserve_metric_specific_counts_and_eligibility(
    complete_inventory: bool,
    declared: OperatorObservations,
    fev1: tuple[Grade | None, int, int],
    fvc: tuple[Grade | None, int, int],
) -> None:
    result = _session_from_observations((declared, declared), complete_inventory=complete_inventory)
    for actual, expected in ((result.fev1, fev1), (result.fvc, fvc)):
        assert actual.grade == (expected[0] if complete_inventory else None)
        assert (actual.acceptable_count, actual.usable_count) == expected[1:]


def test_runtime_curve_schema_is_typed_and_input_flags_are_boolean() -> None:
    original = analyse_volume_time(smooth_samples(), baseline_complete=True)
    with pytest.raises(ValueError, match="typed estimates"):
        replace(original, bev_l=0.1)
    with pytest.raises(ValueError, match="flags must be a tuple"):
        replace(original, flags=[])
    with pytest.raises(ValueError, match="unsupported estimate basis"):
        replace(Estimate(0.1), basis="invented")
    with pytest.raises(ValueError, match="observations must be bool"):
        replace(observations(), cough_first_second=1)
    with pytest.raises(ValueError, match="phase must be"):
        replace(manoeuvre(), phase="unknown")
    with pytest.raises(ValueError, match="observations have an invalid type"):
        replace(manoeuvre(), observations=True)
