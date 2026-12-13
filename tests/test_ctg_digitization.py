"""Numerical recovery checks against separately retained invented waveforms."""

from __future__ import annotations

import math
from hashlib import sha256
from io import BytesIO

import pytest

from adapters.ctg_evidence import digitize_ctg
from adapters.ctg_evidence._raster import image_module
from tests.fixtures.synthetic_ctg import GridColour, Pattern, generate_ctg


@pytest.fixture(autouse=True)
def require_optional_image_dependency() -> None:
    pytest.importorskip("PIL")


def _mean_error(observed: list[float | None], expected: tuple[float, ...]) -> float:
    assert len(observed) == len(expected)
    errors = [
        abs(value - truth)
        for value, truth in zip(observed, expected, strict=True)
        if value is not None
    ]
    assert errors
    return sum(errors) / len(errors)


@pytest.mark.parametrize("grid_colour", ["pink", "green"])
@pytest.mark.parametrize("pattern", ["normal", "decelerative"])
@pytest.mark.parametrize("skew", [0.0, 0.04])
def test_recovers_independent_waveforms_from_coloured_skewed_noisy_raster(
    grid_colour: GridColour, pattern: Pattern, skew: float
) -> None:
    fixture = generate_ctg(pattern=pattern, grid_colour=grid_colour, skew=skew, noise=25)
    result = digitize_ctg(
        fixture.png, calibration=fixture.calibration, data_class="generated_synthetic"
    )
    waveform = result.receipt["waveform"]
    assert result.receipt["status"] == "accepted_synthetic"
    assert waveform is not None
    assert waveform["sample_rate_hz"] == 4
    assert waveform["relative_seconds"] == list(fixture.seconds)
    assert _mean_error(waveform["fhr"]["values"], fixture.fhr_bpm) < 1.0
    assert _mean_error(waveform["toco"]["values"], fixture.toco_relative) < 1.0
    assert waveform["fhr"]["signal_loss_percent"] < 1.0
    assert waveform["toco"]["signal_loss_percent"] < 1.0
    # The scan's time-axis vector has length sqrt(1 + (skew/2)**2).
    assert waveform["effective_pixel_rate_hz"] == pytest.approx(4 * math.sqrt(1 + (skew / 2) ** 2))
    assert waveform["output_oversamples_pixels"] is False
    assert result.receipt["model"]["status"] == "not_run"
    if pattern == "decelerative":
        recovered = [value for value in waveform["fhr"]["values"] if value is not None]
        assert min(recovered) < 100
    else:
        assert all(value is None or value > 130 for value in waveform["fhr"]["values"])


def test_generator_and_receipt_are_deterministic_with_seeded_scan_noise() -> None:
    fixture = generate_ctg(pattern="decelerative", skew=-0.03, noise=20, seed=17)
    repeated = generate_ctg(pattern="decelerative", skew=-0.03, noise=20, seed=17)
    different = generate_ctg(pattern="decelerative", skew=-0.03, noise=20, seed=18)
    assert fixture == repeated
    assert fixture.png != different.png
    first = digitize_ctg(
        fixture.png, calibration=fixture.calibration, data_class="generated_synthetic"
    )
    second = digitize_ctg(
        repeated.png, calibration=repeated.calibration, data_class="generated_synthetic"
    )
    assert first == second
    assert first.receipt["source"]["source_sha256"] == f"sha256:{sha256(fixture.png).hexdigest()}"
    assert first.overlay_png is not None
    overlay_evidence = first.receipt["overlay"]
    assert overlay_evidence is not None
    assert overlay_evidence["overlay_sha256"] == f"sha256:{sha256(first.overlay_png).hexdigest()}"
    overlay = image_module().open(BytesIO(first.overlay_png), "r", ["PNG"])
    assert overlay.size == fixture.size
    overlay.close()


def test_channel_specific_signal_loss_preserves_missing_values() -> None:
    fixture = generate_ctg(fhr_dropout=((20, 40),), toco_dropout=((60, 70),))
    result = digitize_ctg(
        fixture.png, calibration=fixture.calibration, data_class="generated_synthetic"
    )
    waveform = result.receipt["waveform"]
    assert waveform is not None
    assert all(value is None for value in waveform["fhr"]["values"][84:156])
    assert all(value is not None for value in waveform["toco"]["values"][84:156])
    assert all(value is None for value in waveform["toco"]["values"][244:276])
    assert all(value is not None for value in waveform["fhr"]["values"][244:276])
    for name in ("fhr", "toco"):
        channel = waveform[name]
        missing = sum(value is None for value in channel["values"])
        assert channel["sample_count"] == len(fixture.seconds)
        assert channel["signal_loss_percent"] == pytest.approx(100 * missing / len(fixture.seconds))
        assert channel["missing_samples"] == missing
        assert channel["ambiguous_samples"] == 0


def test_competing_fhr_ink_is_ambiguous_instead_of_selecting_a_curve() -> None:
    fixture = generate_ctg(competing_fhr=True)
    result = digitize_ctg(
        fixture.png, calibration=fixture.calibration, data_class="generated_synthetic"
    )
    waveform = result.receipt["waveform"]
    assert waveform is not None
    assert result.receipt["status"] == "negative_evidence"
    assert "channel_extraction_failed" in result.receipt["reasons"]
    assert result.overlay_png is None
    assert all(value is None for value in waveform["fhr"]["values"])
    assert set(waveform["fhr"]["sample_status"]) == {"ambiguous"}
    assert waveform["fhr"]["ambiguous_percent"] == 100
    assert waveform["toco"]["signal_loss_percent"] == 0


@pytest.mark.parametrize("speed", [2.0, 3.0])
def test_explicit_alternative_speed_retains_duration(speed: float) -> None:
    fixture = generate_ctg(paper_speed_cm_min=speed, duration_seconds=60)
    waveform = digitize_ctg(
        fixture.png, calibration=fixture.calibration, data_class="generated_synthetic"
    ).receipt["waveform"]
    assert waveform is not None
    assert waveform["relative_seconds"] == list(fixture.seconds)
    assert _mean_error(waveform["fhr"]["values"], fixture.fhr_bpm) < 1
    assert waveform["effective_pixel_rate_hz"] == 4 * speed


def test_explicit_vertical_range_and_low_resolution_are_disclosed() -> None:
    fixture = generate_ctg(fhr_range=(50, 210), pixels_per_cm=120)
    waveform = digitize_ctg(
        fixture.png, calibration=fixture.calibration, data_class="generated_synthetic"
    ).receipt["waveform"]
    assert waveform is not None
    assert _mean_error(waveform["fhr"]["values"], fixture.fhr_bpm) < 1
    assert waveform["effective_pixel_rate_hz"] == 2
    assert waveform["output_oversamples_pixels"] is True


@pytest.mark.parametrize("skew", [0.0, 0.04, -0.03])
def test_overlay_marks_independent_waveform_coordinates(skew: float) -> None:
    fixture = generate_ctg(pattern="decelerative", grid_colour="green", skew=skew, noise=25)
    result = digitize_ctg(
        fixture.png, calibration=fixture.calibration, data_class="generated_synthetic"
    )
    assert result.overlay_png is not None
    overlay = image_module().open(BytesIO(result.overlay_png), "r", ["PNG"])
    try:
        pixels = overlay.tobytes()
        width, height = overlay.size
        for index in (20, 80, 160, 220, 300, 400):
            # Independently apply the fixture's physical scale and scan geometry;
            # do not use the recovered values or the digitiser's mapping helper.
            x = 60 + 4 * fixture.seconds[index]
            for channel, y, colour in (
                ("fhr", 470 - (fixture.fhr_bpm[index] - 30) * 2, (0, 74, 255)),
                ("toco", 720 - fixture.toco_relative[index] * 2, (255, 104, 0)),
            ):
                scan_x = round(x + skew * y + 64)
                scan_y = round(-skew * x / 2 + y + 64)
                matched = False
                for xx in range(max(0, scan_x - 2), min(width, scan_x + 3)):
                    for yy in range(max(0, scan_y - 2), min(height, scan_y + 3)):
                        offset = 3 * (yy * width + xx)
                        matched |= tuple(pixels[offset : offset + 3]) == colour
                assert matched, (skew, index, channel)
    finally:
        overlay.close()
