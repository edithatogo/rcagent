"""Synthetic pixel/text integration and adversarial extraction boundaries."""

from __future__ import annotations

import hashlib
import math
import shutil
import subprocess
from dataclasses import replace
from io import BytesIO
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st
from PIL import Image, ImageDraw, PngImagePlugin

from adapters.spirometry_evidence import document, extraction
from adapters.spirometry_evidence.document import read_page
from adapters.spirometry_evidence.extraction import (
    AxisSpec,
    AxisTick,
    OCRIdentity,
    Rect,
    ReportLayout,
    TableSpec,
    TesseractOCR,
    TraceSpec,
    calibrate_axis,
    extract_curve,
    extract_report,
    parse_printed_table,
)
from tests.fixtures.synthetic_spirometry import (
    PRE_COLOUR,
    FixtureKind,
    SyntheticReport,
    generate_report,
    report_layout,
    synthetic_signal,
)


@pytest.fixture(scope="module")
def normal_report(tmp_path_factory: pytest.TempPathFactory) -> SyntheticReport:
    return generate_report(tmp_path_factory.mktemp("synthetic-spirometry"))


@pytest.mark.parametrize("kind", ["normal", "obstructive", "poor_effort", "cough_artifact"])
def test_actual_png_native_pdf_and_scanned_pdf_recover_original_curves(
    tmp_path: Path, kind: FixtureKind
) -> None:
    fixture = generate_report(tmp_path, kind)
    for path in (fixture.png_path, fixture.pdf_path, fixture.scanned_pdf_path):
        result = extract_report(path, fixture.layout, data_class="generated_synthetic")
        assert len(result.curves) == 6
        assert len(result.printed_values) == (8 if path == fixture.pdf_path else 0)
        assert result.source_sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
        assert all(
            len(digest) == 64
            for digest in (result.source_sha256, result.render_sha256, result.configuration_sha256)
        )
        assert result.data_class == "generated_synthetic"
        expected_candidate = {
            "normal": None,
            "obstructive": None,
            "poor_effort": "terminal_expiratory_flow_above_zero_candidate",
            "cough_artifact": "post_peak_expiratory_flow_reversal_candidate",
        }[kind]
        for oracle in fixture.oracle:
            time_curve = next(
                curve
                for curve in result.curves
                if curve.phase == oracle.phase and curve.kind == "volume_time"
            )
            assert time_curve.points[-1].y == pytest.approx(oracle.fvc_l, abs=0.035)
            observed_one_second = min(time_curve.points, key=lambda point: abs(point.x - 1))
            assert observed_one_second.y == pytest.approx(oracle.fev1_l, abs=0.075)
            expiration = next(
                curve
                for curve in result.curves
                if curve.phase == oracle.phase
                and curve.kind == "flow_volume"
                and curve.branch == "expiration"
            )
            assert max(point.y for point in expiration.points) == pytest.approx(
                oracle.pef_l_s, abs=0.25
            )
            inspiration = next(
                curve
                for curve in result.curves
                if curve.phase == oracle.phase and curve.branch == "inspiration"
            )
            assert inspiration.points[0].x > inspiration.points[-1].x
            assert all(point.y < 0 for point in inspiration.points)
            assert all(point.y > 0 for point in expiration.points)
            assert "zero_flow_dead_band_endpoints_not_reconstructed" in expiration.warnings
            actual_candidates = tuple(
                warning for warning in expiration.warnings if warning.endswith("candidate")
            )
            assert actual_candidates == (
                () if expected_candidate is None else (expected_candidate,)
            )
            for point in expiration.points:
                assert point.lower_y is not None
                assert point.upper_y is not None
                assert point.lower_y <= point.y <= point.upper_y


def test_synthetic_fev1_oracle_uses_independent_analytic_ats_time_zero() -> None:
    # The triangular initial rise lasts .12 s, so its peak tangent intersects
    # volume zero at .06 s. These analytic evaluations do not use the analyser.
    normal = synthetic_signal("normal", "pre")
    normal_expected = 4.2 / 0.61 * (0.06 + 0.55 * (1 - math.exp(-0.94 / 0.55)))
    obstructive = synthetic_signal("obstructive", "pre")
    obstructive_expected = (
        4.2
        / (0.06 + 0.4 * 0.35 + 0.6 * 2.38)
        * (
            0.06
            + 0.4 * 0.35 * (1 - math.exp(-0.94 / 0.35))
            + 0.6 * 2.38 * (1 - math.exp(-0.94 / 2.38))
        )
    )
    assert normal.fev1_l == pytest.approx(normal_expected, abs=1e-12)
    assert obstructive.fev1_l == pytest.approx(obstructive_expected, abs=1e-12)
    assert normal.fev1_l > 3.5
    assert obstructive.fev1_l > 1.69
    assert normal.time_volume[0][0] >= -0.3
    assert next(volume for time, volume in normal.time_volume if time == 0) > 0


def test_native_text_retains_units_tokens_phase_and_source_region(
    normal_report: SyntheticReport,
) -> None:
    result = extract_report(
        normal_report.pdf_path, normal_report.layout, data_class="generated_synthetic"
    )
    assert not result.warnings
    assert result.ocr_identity is None
    assert {value.method for value in result.printed_values} == {"pdf_native_text"}
    assert {value.phase for value in result.printed_values} == {"pre", "post"}
    assert {value.unit for value in result.printed_values} == {"L", "L/s", "fraction"}
    assert all(value.raw_token.startswith(value.metric) for value in result.printed_values)
    assert all(
        value.page_index == 0 and value.association == "manoeuvre"
        for value in result.printed_values
    )


def test_missing_ocr_is_explicit_and_does_not_invent_printed_values(
    normal_report: SyntheticReport,
) -> None:
    result = extract_report(
        normal_report.png_path, normal_report.layout, data_class="generated_synthetic"
    )
    assert not result.printed_values
    assert len(result.warnings) == 2
    assert all("unavailable_without_local_ocr" in warning for warning in result.warnings)


def test_pdf_render_scale_and_tick_rescaling_preserve_physical_measurements(
    normal_report: SyntheticReport,
) -> None:
    original = extract_report(
        normal_report.pdf_path, normal_report.layout, data_class="generated_synthetic"
    )
    scaled = extract_report(
        normal_report.pdf_path,
        replace(report_layout(scale=2), render_scale=2),
        data_class="generated_synthetic",
    )
    assert scaled.width_pixels == 2 * original.width_pixels
    assert scaled.height_pixels == 2 * original.height_pixels
    assert original.source_sha256 == scaled.source_sha256
    assert original.render_sha256 != scaled.render_sha256
    assert original.configuration_sha256 != scaled.configuration_sha256
    for a, b in zip(original.curves, scaled.curves, strict=True):
        assert a.points[-1].x == pytest.approx(b.points[-1].x, abs=0.04)
        assert a.points[-1].y == pytest.approx(b.points[-1].y, abs=0.08)
    assert [(v.metric, v.value) for v in scaled.printed_values] == [
        (v.metric, v.value) for v in original.printed_values
    ]


@given(st.floats(min_value=0.5, max_value=4, allow_nan=False, allow_infinity=False))
def test_axis_calibration_is_invariant_under_pixel_scaling(scale: float) -> None:
    original = calibrate_axis(
        AxisSpec("L", (AxisTick(10, 0), AxisTick(50, 2), AxisTick(110, 5))), "L"
    )
    scaled = calibrate_axis(
        AxisSpec("L", (AxisTick(10 * scale, 0), AxisTick(50 * scale, 2), AxisTick(110 * scale, 5))),
        "L",
    )
    assert original.convert(74) == pytest.approx(scaled.convert(74 * scale), abs=1e-12)
    assert original.convert(74) == pytest.approx(3.2)


@pytest.mark.parametrize(
    ("unit", "factor", "target"),
    [("mL", 1000, "L"), ("L/min", 60, "L/s"), ("mL/s", 1000, "L/s"), ("ms", 1000, "s")],
)
def test_axis_units_are_converted_explicitly(
    unit: str, factor: int, target: extraction.Unit
) -> None:
    axis = calibrate_axis(AxisSpec(unit, (AxisTick(20, 0), AxisTick(120, 5 * factor))), target)
    assert axis.convert(60) == pytest.approx(2)
    assert axis.unit == target


def test_inverted_image_y_axis_and_residual_uncertainty() -> None:
    axis = calibrate_axis(AxisSpec("L", (AxisTick(10, 5), AxisTick(110, 0))), "L")
    assert axis.units_per_pixel < 0
    assert axis.convert(50) == pytest.approx(3)
    assert axis.uncertainty_units == pytest.approx(0.025)
    assert axis.residual_units == 0


@pytest.mark.parametrize(
    ("ticks", "reason"),
    [
        ((AxisTick(10, 0), AxisTick(10, 5)), "duplicated"),
        ((AxisTick(10, 0), AxisTick(20, 2), AxisTick(30, 1)), "monotone"),
        ((AxisTick(10, 0), AxisTick(20, 3), AxisTick(30, 4)), "nonlinear"),
        ((AxisTick(10, 0), AxisTick(10.01, 1)), "separation"),
    ],
)
def test_invalid_calibration_is_rejected(ticks: tuple[AxisTick, ...], reason: str) -> None:
    with pytest.raises(ValueError, match=reason):
        calibrate_axis(AxisSpec("L", ticks), "L")


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf"), True])
def test_nonfinite_or_boolean_tick_is_not_numeric_evidence(value: float) -> None:
    with pytest.raises(ValueError, match="finite"):
        AxisTick(value, 0)


@pytest.mark.parametrize(("pixel", "value"), [(-1, 0), (100001, 0), (0, 1000001)])
def test_tick_numeric_bounds_prevent_overflow(pixel: float, value: float) -> None:
    with pytest.raises(ValueError, match="numeric bounds"):
        AxisTick(pixel, value)


def test_unknown_axis_units_and_curve_unit_mismatch_are_rejected() -> None:
    with pytest.raises(ValueError, match="unit"):
        AxisSpec("unknown", (AxisTick(10, 0), AxisTick(30, 1)))
    with pytest.raises(ValueError, match="units do not match"):
        calibrate_axis(AxisSpec("s", (AxisTick(10, 0), AxisTick(30, 1))), "L")
    with pytest.raises(ValueError, match="two and 32"):
        AxisSpec("L", (AxisTick(10, 0),))
    with pytest.raises(ValueError, match="residual bound"):
        AxisSpec("L", (AxisTick(10, 0), AxisTick(30, 1)), max_residual_units=1)


def _simple_trace() -> TraceSpec:
    return TraceSpec(
        "pre",
        "synthetic_1",
        "volume_time",
        "expiration",
        Rect(0, 0, 200, 120),
        AxisSpec("s", (AxisTick(10, 0), AxisTick(190, 6))),
        AxisSpec("L", (AxisTick(100, 0), AxisTick(20, 5))),
        PRE_COLOUR,
    )


def _simple_image() -> Image.Image:
    image = Image.new("RGB", (200, 120), "white")
    ImageDraw.Draw(image).line(((15, 95), (185, 25)), fill=PRE_COLOUR, width=2)
    return image


@pytest.mark.parametrize(("gap", "accepted"), [(1, True), (2, True), (6, False)])
def test_only_explicitly_bounded_gaps_are_interpolated(gap: int, accepted: bool) -> None:
    with _simple_image() as image:
        ImageDraw.Draw(image).rectangle((80, 0, 80 + gap - 1, 119), fill="white")
        if accepted:
            curve = extract_curve(image, _simple_trace())
            assert curve.interpolated_columns == gap
            assert "bounded_pixel_gaps_interpolated" in curve.warnings
        else:
            with pytest.raises(ValueError, match="disconnected gap"):
                extract_curve(image, _simple_trace())


def test_overlapping_same_colour_branches_are_not_averaged() -> None:
    with _simple_image() as image:
        ImageDraw.Draw(image).line(((15, 20), (185, 10)), fill=PRE_COLOUR, width=2)
        with pytest.raises(ValueError, match="ambiguous"):
            extract_curve(image, _simple_trace())


def test_crop_truncation_and_missing_curve_fail_closed() -> None:
    with _simple_image() as image:
        ImageDraw.Draw(image).line(((0, 95), (15, 95)), fill=PRE_COLOUR, width=2)
        with pytest.raises(ValueError, match="crop boundary"):
            extract_curve(image, _simple_trace())
    with Image.new("RGB", (200, 120), "white") as image:
        with pytest.raises(ValueError, match="insufficient"):
            extract_curve(image, _simple_trace())
        with pytest.raises(ValueError, match="outside"):
            extract_curve(image, replace(_simple_trace(), region=Rect(0, 0, 201, 121)))


def test_tick_extrapolation_is_visible_and_negative_values_are_preserved() -> None:
    with _simple_image() as image:
        trace = replace(_simple_trace(), x_axis=AxisSpec("s", (AxisTick(30, 0), AxisTick(170, 6))))
        curve = extract_curve(image, trace)
        assert "trace_extends_beyond_calibrated_tick_support" in curve.warnings
        assert curve.points[0].x < 0


def test_nonmonotone_volume_time_is_an_artifact_candidate_not_cough_diagnosis() -> None:
    with Image.new("RGB", (200, 120), "white") as image:
        ImageDraw.Draw(image).line(
            ((15, 95), (100, 40), (120, 75), (185, 20)), fill=PRE_COLOUR, width=2
        )
        curve = extract_curve(image, _simple_trace())
        assert "nonmonotone_volume_time_candidate_artifact" in curve.warnings
        assert all("cough" not in value for value in curve.warnings)


def test_reversed_time_axis_preserves_chronological_order() -> None:
    with _simple_image() as image:
        curve = extract_curve(
            image,
            replace(_simple_trace(), x_axis=AxisSpec("s", (AxisTick(10, 6), AxisTick(190, 0)))),
        )
        assert curve.points[0].x < curve.points[-1].x


def test_relabelled_identical_curve_cannot_become_repeatability_evidence() -> None:
    trace = _simple_trace()
    with pytest.raises(ValueError, match="relabelled"):
        ReportLayout("synthetic-v1", (trace, replace(trace, manoeuvre_id="synthetic_2")))
    with pytest.raises(ValueError, match="duplicate trace"):
        ReportLayout("synthetic-v1", (trace, trace))
    table = TableSpec(Rect(0, 0, 50, 50), "pre", "summary")
    with pytest.raises(ValueError, match="duplicate table"):
        ReportLayout("synthetic-v1", (trace,), (table, table))
    with pytest.raises(ValueError, match="relabelled"):
        ReportLayout(
            "synthetic-v1", (trace, replace(trace, manoeuvre_id="synthetic_2", colour_tolerance=44))
        )


def test_changed_crop_or_tolerance_cannot_reuse_actual_pixel_support(
    normal_report: SyntheticReport,
) -> None:
    first = normal_report.layout.traces[2]
    second = replace(
        first,
        manoeuvre_id="pre_2",
        colour_tolerance=44,
        region=replace(first.region, left=first.region.left - 1),
    )
    layout = ReportLayout("synthetic-v1", (first, second))
    with pytest.raises(ValueError, match="reuse overlapping source trace pixels"):
        extract_report(normal_report.png_path, layout, data_class="generated_synthetic")


def test_distinct_panels_can_show_identical_physical_values(tmp_path: Path) -> None:
    fixture = generate_report(tmp_path, "poor_effort")
    result = extract_report(fixture.png_path, fixture.layout, data_class="generated_synthetic")
    time_curves = [curve for curve in result.curves if curve.kind == "volume_time"]
    assert time_curves[0].points[-1].y == pytest.approx(time_curves[1].points[-1].y)
    assert time_curves[0].pixel_support_sha256 != time_curves[1].pixel_support_sha256
    assert all(curve.pixel_support for curve in time_curves)


def _table() -> TableSpec:
    return TableSpec(Rect(1, 1, 200, 200), "post", "synthetic_1")


def test_unmatched_manoeuvre_table_cannot_hide_an_extra_attempt() -> None:
    table = TableSpec(Rect(1, 1, 50, 50), "pre", "undeclared_attempt")
    with pytest.raises(ValueError, match="no corresponding declared trace"):
        ReportLayout("synthetic-v1", (_simple_trace(),), (table,))
    summary = replace(table, association="session_summary")
    layout = ReportLayout("synthetic-v1", (_simple_trace(),), (summary,))
    assert layout.tables[0].association == "session_summary"


def test_printed_table_normalises_explicit_units_and_preserves_summary_association() -> None:
    values = parse_printed_table(
        "FEV1 3200 mL\nFVC 4000 mL\nFEV1/FVC 80 %\nPEF 480 L/min",
        replace(_table(), association="session_summary"),
        method="local_ocr",
    )
    assert [value.value for value in values] == pytest.approx([3.2, 4, 0.8, 8])
    assert all(value.association == "session_summary" for value in values)
    assert values[0].raw_token == "FEV1 3200 mL"
    assert values[-1].unit == "L/s"


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        (("FEV1 3.5 L", "FVC 4.0 L", "FEV1/FVC 90 %"), (3.5, 4.0, 0.9)),
        (("FEV1:3500mL", "FVC:4.0L", "FEV1/FVC:0.9fraction"), (3.5, 4.0, 0.9)),
        (("FEV1 3.5 L", "FVC 4000 mL", "FEV1/FVC 88 %"), (3.5, 4.0, 0.88)),
        (("FEV1 0.312 L", "FVC 1 L", "FEV1/FVC 63 %"), (0.312, 1.0, 0.63)),
        (("FEV1 0.0438 L", "FVC 0.2 L", "FEV1/FVC 17 %"), (0.0438, 0.2, 0.17)),
        (("FEV1 1.1 L", "FVC 1.0 L", "FEV1/FVC 100 %"), (1.1, 1.0, 1.0)),
        (("FEV1 1001 mL", "FVC 1.000 L", "FEV1/FVC 100 %"), (1.001, 1.0, 1.0)),
        (("FEV1 15 L", "FVC 15 L", "FEV1/FVC 97 %"), (15.0, 15.0, 0.97)),
    ],
    ids=[
        "reported-coarse-rounding",
        "compact-mixed-units-fraction",
        "mixed-volume-precision",
        "ratio-touches-upper-volume-bound",
        "ratio-touches-lower-volume-bound",
        "physical-ordering-boundary",
        "normalised-millilitre-boundary",
        "volume-maximum-feasible",
    ],
)
def test_printed_ratio_accepts_overlapping_rounding_intervals_and_preserves_source(
    rows: tuple[str, str, str], expected: tuple[float, float, float]
) -> None:
    # Closed rounding intervals retain endpoint ambiguity without inventing a
    # device's tie-breaking rule. The source values themselves must not change.
    values = parse_printed_table(
        "\n".join((*rows, "PEF 8 L/s")), _table(), method="local_ocr", page_index=2
    )
    assert tuple(value.value for value in values[:3]) == pytest.approx(expected)
    assert tuple(value.raw_token for value in values[:3]) == rows
    assert tuple(value.unit for value in values) == ("L", "L", "fraction", "L/s")
    assert all(value.page_index == 2 and value.method == "local_ocr" for value in values)
    assert all(value.region == _table().region for value in values)


@pytest.mark.parametrize(
    "rows",
    [
        ("FEV1 3.500 L", "FVC 4.000 L", "FEV1/FVC 89.00 %"),
        ("FEV1 3.500 L", "FVC 4.000 L", "FEV1/FVC 86.00 %"),
        ("FEV1:3500.000mL", "FVC:4.000000L", "FEV1/FVC:87.510000%"),
        ("FEV1 0.311 L", "FVC 1 L", "FEV1/FVC 63 %"),
        ("FEV1 0.0439 L", "FVC 0.2 L", "FEV1/FVC 17 %"),
        ("FEV1 3.5 L", "FVC 4.0 L", "FEV1/FVC 95 %"),
        ("FEV1 15 L", "FVC 15 L", "FEV1/FVC 96 %"),
    ],
    ids=[
        "precise-ratio-too-high-within-old-tolerance",
        "precise-ratio-too-low-within-old-tolerance",
        "precise-mixed-unit-contradiction",
        "beyond-upper-volume-bound",
        "below-lower-volume-bound",
        "coarse-but-disjoint",
        "overlap-would-require-volume-above-maximum",
    ],
)
def test_printed_ratio_rejects_disjoint_rounding_intervals(rows: tuple[str, str, str]) -> None:
    with pytest.raises(ValueError, match="printed ratio conflicts with the printed volumes"):
        parse_printed_table("\n".join((*rows, "PEF 8 L/s")), _table(), method="pdf_native_text")


@pytest.mark.parametrize("fev1", ["FEV1 4.010 L", "FEV1 4001.0 mL"])
def test_printed_volume_ordering_rejects_disjoint_intervals_within_old_tolerance(
    fev1: str,
) -> None:
    with pytest.raises(ValueError, match="printed FEV1 exceeds FVC"):
        parse_printed_table(
            f"{fev1}\nFVC 4.000 L\nFEV1/FVC 100 %\nPEF 8 L/s", _table(), method="local_ocr"
        )


@pytest.mark.parametrize(
    "rows",
    [
        ("FEV1 15.1 L", "FVC 15 L", "FEV1/FVC 100 %"),
        ("FEV1 3.5 L", "FVC 15.1 L", "FEV1/FVC 23 %"),
        ("FEV1 4.0 L", "FVC 4.0 L", "FEV1/FVC 100.1 %"),
    ],
)
def test_rounding_does_not_admit_centres_outside_physical_ranges(
    rows: tuple[str, str, str],
) -> None:
    with pytest.raises(
        ValueError, match="printed measurement is outside the supported physical range"
    ):
        parse_printed_table("\n".join((*rows, "PEF 8 L/s")), _table(), method="local_ocr")


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("FEV1 3.2\nFVC 4 L\nFEV1/FVC 80 %\nPEF 8 L/s", "ambiguous"),
        ("FEV1 3.2 L\nFVC 4 L\nFVC 4 L\nFEV1/FVC 80 %\nPEF 8 L/s", "duplicate"),
        ("FEV1 3.2 L\nFVC 4 L\nFEV1/FVC 0.8 fraction", "incomplete"),
        ("FEV1 5 L\nFVC 4 L\nFEV1/FVC 80 %\nPEF 8 L/s", "conflicts"),
        ("FEV1 3.2 L\nFVC 4 L\nFEV1/FVC 60 %\nPEF 8 L/s", "conflicts"),
        ("FEV1 0 L\nFVC 4 L\nFEV1/FVC 80 %\nPEF 8 L/s", "physical range"),
        ("FEV1 3.2 L 3.8 L\nFVC 4 L\nFEV1/FVC 80 %\nPEF 8 L/s", "ambiguous"),
        ("FEV1 3.2 L/s\nFVC 4 L\nFEV1/FVC 80 %\nPEF 8 L/s", "incompatible"),
        ("FEV1 3.2 L\nFVC 4 L\nFEV1/FVC 80 L\nPEF 8 L/s", "incompatible"),
        ("FEV1 3.2 L\nFVC 4 L\nFEV1/FVC 80 %\nPEF 8 L", "incompatible"),
    ],
)
def test_ambiguous_incomplete_or_conflicting_table_is_not_partial_success(
    text: str, reason: str
) -> None:
    with pytest.raises(ValueError, match=reason):
        parse_printed_table(text, _table(), method="pdf_native_text")


def test_ocr_spaces_are_not_required_but_numeric_tokens_and_units_are() -> None:
    values = parse_printed_table(
        "FEV13.20L\nFVC4.00L\nFEV1/FVC0.8fraction\nPEF8000mL/s", _table(), method="local_ocr"
    )
    assert values[0].value == 3.2
    assert values[-1].value == 8
    with pytest.raises(ValueError, match="ambiguous"):
        parse_printed_table("FEV1 3,O L", _table(), method="local_ocr")
    with pytest.raises(ValueError, match="text exceeds"):
        parse_printed_table("x" * 8193, _table(), method="local_ocr")


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        (b"", "byte bounds"),
        (b"not a document", "only PNG"),
        (b"%PDF-invalid", "PDF report"),
        (b"\x89PNG\r\n\x1a\ninvalid", "PNG report"),
    ],
)
def test_unsupported_or_malformed_documents_are_rejected(payload: bytes, reason: str) -> None:
    with pytest.raises(ValueError, match=reason):
        read_page(payload, page_index=0, scale=1, text_regions=())


def test_document_bounds_are_enforced_before_rendering(
    normal_report: SyntheticReport, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = normal_report.png_path.read_bytes()
    with pytest.raises(ValueError, match="page zero"):
        read_page(payload, page_index=1, scale=1, text_regions=())
    with pytest.raises(ValueError, match="page zero"):
        read_page(payload, page_index=0, scale=2, text_regions=())
    with pytest.raises(ValueError, match="non-negative"):
        read_page(payload, page_index=-1, scale=1, text_regions=())
    with pytest.raises(ValueError, match="render scale"):
        read_page(payload, page_index=0, scale=5, text_regions=())
    with pytest.raises(ValueError, match="page selection"):
        read_page(normal_report.pdf_path.read_bytes(), page_index=1, scale=1, text_regions=())
    monkeypatch.setattr(document, "MAX_PAGE_PIXELS", 100)
    with pytest.raises(ValueError, match="pixel bounds"):
        read_page(payload, page_index=0, scale=1, text_regions=())
    with pytest.raises(ValueError, match="pixel bounds"):
        read_page(normal_report.pdf_path.read_bytes(), page_index=0, scale=1, text_regions=())


def _local_ocr() -> TesseractOCR:
    executable = shutil.which("tesseract")
    candidates = (
        Path("/usr/share/tesseract-ocr/5/tessdata"),
        Path("/opt/homebrew/share/tessdata"),
        Path("/usr/local/share/tessdata"),
    )
    directory = next(
        (candidate for candidate in candidates if (candidate / "eng.traineddata").is_file()), None
    )
    if executable is None or directory is None:
        pytest.skip(
            "optional local Tesseract/English trained data unavailable; no download attempted"
        )
    executable_path = Path(executable).resolve()
    version_result = subprocess.run(
        [str(executable_path), "--version"], check=True, capture_output=True, text=True, timeout=5
    )
    version = version_result.stdout.splitlines()[0].split()[-1]
    return TesseractOCR(
        executable_path,
        hashlib.sha256(executable_path.read_bytes()).hexdigest(),
        directory,
        hashlib.sha256((directory / "eng.traineddata").read_bytes()).hexdigest(),
        engine_version=version,
    )


def test_explicit_real_local_ocr_recovers_png_and_scanned_pdf_tables(
    normal_report: SyntheticReport,
) -> None:
    ocr = _local_ocr()
    for path in (normal_report.png_path, normal_report.scanned_pdf_path):
        result = extract_report(
            path, normal_report.layout, data_class="generated_synthetic", ocr=ocr
        )
        assert len(result.printed_values) == 8
        assert {value.method for value in result.printed_values} == {"local_ocr"}
        assert result.ocr_identity == ocr.identity
        assert result.ocr_identity is not None
        assert result.ocr_identity.traineddata_sha256 is not None
        assert [value.value for value in result.printed_values[:2]] == pytest.approx(
            [round(normal_report.oracle[0].fev1_l, 2), round(normal_report.oracle[0].fvc_l, 2)]
        )


def test_ocr_executable_and_traineddata_drift_fail_before_process(tmp_path: Path) -> None:
    executable = tmp_path / "synthetic-executable"
    executable.write_bytes(b"invented executable bytes")
    trained = tmp_path / "eng.traineddata"
    trained.write_bytes(b"invented trained-data bytes")
    backend = TesseractOCR(executable, "0" * 64, tmp_path, "0" * 64)
    with pytest.raises(ValueError, match="executable differs"):
        backend.read_text(b"\x89PNG\r\n\x1a\n")
    backend = replace(backend, expected_sha256=hashlib.sha256(executable.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="trained data differs"):
        backend.read_text(b"\x89PNG\r\n\x1a\n")
    backend = replace(backend, traineddata_sha256=hashlib.sha256(trained.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="bounded PNG"):
        backend.read_text(b"not an image")


def test_ocr_identity_is_bounded_and_digest_pinned() -> None:
    with pytest.raises(ValueError, match="artifact digest"):
        OCRIdentity("ocr", "1", "invalid", "local")
    with pytest.raises(ValueError, match="trained-data digest"):
        OCRIdentity("ocr", "1", "0" * 64, "local", "invalid")
    with pytest.raises(ValueError, match="bounded configuration"):
        OCRIdentity("ocr", "1", "0" * 64, "")


def test_source_and_configuration_hashes_change_independently(
    normal_report: SyntheticReport,
) -> None:
    source = extract_report(
        normal_report.pdf_path, normal_report.layout, data_class="generated_synthetic"
    )
    relabelled = extract_report(
        normal_report.pdf_path,
        replace(normal_report.layout, version="synthetic-spirometry-v2"),
        data_class="generated_synthetic",
    )
    assert source.source_sha256 == relabelled.source_sha256
    assert source.render_sha256 == relabelled.render_sha256
    assert source.configuration_sha256 != relabelled.configuration_sha256


def test_raster_roundtrip_is_deterministic(normal_report: SyntheticReport) -> None:
    first = extract_report(
        normal_report.png_path, normal_report.layout, data_class="generated_synthetic"
    )
    second = extract_report(
        normal_report.png_path, normal_report.layout, data_class="generated_synthetic"
    )
    assert first == second
    assert all(
        math.isfinite(point.x) and math.isfinite(point.y)
        for curve in first.curves
        for point in curve.points
    )


def test_raw_png_loader_does_not_copy_filename_or_metadata() -> None:
    with Image.new("RGB", (10, 10), "white") as image:
        data = BytesIO()
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("Title", "invented metadata must not enter a rendered view")
        image.save(data, format="PNG", pnginfo=metadata)
    page = read_page(data.getvalue(), page_index=0, scale=1, text_regions=())
    try:
        assert page.source_format == "png"
        assert page.native_text == ()
        assert page.image.size == (10, 10)
        assert page.image.info == {}
    finally:
        page.image.close()
