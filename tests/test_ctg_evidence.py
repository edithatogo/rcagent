"""Synthetic CTG provenance, rejection and anti-hindsight boundary regressions."""

from __future__ import annotations

import json
import math
import os
import struct
import subprocess
import sys
import zlib
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import pytest

import adapters.ctg_evidence._raster as raster
from adapters.ctg_evidence import (
    Calibration,
    PanelReview,
    StickerAnnotation,
    digitize_ctg,
    prepare_model_input,
    receipt_bytes,
)
from adapters.ctg_evidence._raster import Images
from adapters.ctg_evidence._sampling import sample_channel
from tests.fixtures.synthetic_ctg import SyntheticCtg, generate_ctg
from tools.json_shapes import JsonObject, is_array, require_object

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="module")
def synthetic_scan() -> SyntheticCtg:
    pytest.importorskip("PIL")
    return generate_ctg(duration_seconds=30, noise=5, skew=0.02, seed=5)


@pytest.fixture(scope="module")
def accepted(synthetic_scan: SyntheticCtg) -> JsonObject:
    result = digitize_ctg(
        synthetic_scan.png,
        calibration=synthetic_scan.calibration,
        data_class="generated_synthetic",
    )
    assert result.receipt["status"] == "accepted_synthetic"
    return require_object(json.loads(receipt_bytes(result.receipt)), context="synthetic receipt")


def _digest(value: bytes) -> str:
    return f"sha256:{sha256(value).hexdigest()}"


def _copy(receipt: JsonObject) -> JsonObject:
    return require_object(json.loads(receipt_bytes(receipt)), context="copied receipt")


def _rehash(receipt: JsonObject) -> None:
    """Make hashes consistent, without repairing the deliberately invalid domain field."""
    calibration = require_object(receipt["calibration"], context="test calibration")
    parameters = require_object(calibration["parameters"], context="test parameters")
    calibration["calibration_sha256"] = _digest(receipt_bytes(parameters))
    waveform = require_object(receipt["waveform"], context="test waveform")
    waveform["waveform_sha256"] = _digest(
        receipt_bytes({key: value for key, value in waveform.items() if key != "waveform_sha256"})
    )
    overlay = require_object(receipt["overlay"], context="test overlay")
    overlay["waveform_sha256"] = waveform["waveform_sha256"]
    overlay["calibration_sha256"] = calibration["calibration_sha256"]
    receipt["receipt_sha256"] = _digest(
        receipt_bytes({key: value for key, value in receipt.items() if key != "receipt_sha256"})
    )


def _mutate(receipt: JsonObject, path: tuple[str | int, ...], value: object) -> None:
    container: object = receipt
    for key in path[:-1]:
        if isinstance(key, int):
            assert is_array(container)
            container = container[key]
        else:
            container = require_object(container, context="test path")[key]
    if isinstance(path[-1], int):
        assert is_array(container)
        container[path[-1]] = value
    else:
        require_object(container, context="test mutation")[path[-1]] = value


def test_receipt_is_deterministic_across_processes_and_json_round_trips(
    accepted: JsonObject,
) -> None:
    script = """
from adapters.ctg_evidence import digitize_ctg, receipt_bytes
from tests.fixtures.synthetic_ctg import generate_ctg
strip = generate_ctg(duration_seconds=30, noise=5, skew=0.02, seed=5)
result = digitize_ctg(strip.png, calibration=strip.calibration, data_class='generated_synthetic')
print(receipt_bytes(result.receipt).decode('utf-8'))
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=ROOT,
        env={**os.environ, "PYTHONHASHSEED": "231"},
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert result.stdout.rstrip("\n").encode() == receipt_bytes(accepted)
    copied = _copy(accepted)
    assert prepare_model_input(copied) == prepare_model_input(accepted)
    _rehash(copied)
    assert copied == accepted


def test_base_import_requires_neither_pillow_nor_jsonschema() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-S",
            "-c",
            (
                "import sys; import adapters.ctg_evidence; "
                "assert not any(name == 'PIL' or name.startswith('PIL.') for name in sys.modules); "
                "assert 'jsonschema' not in sys.modules; print('base import clean')"
            ),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert result.stdout == "base import clean\n"


def test_missing_calibration_preserves_source_hash_and_abstains(
    synthetic_scan: SyntheticCtg,
) -> None:
    result = digitize_ctg(synthetic_scan.png, calibration=None, data_class="generated_synthetic")
    assert result.receipt["status"] == "negative_evidence"
    assert result.receipt["reasons"] == ["calibration_missing"]
    assert result.receipt["source"]["source_sha256"] == _digest(synthetic_scan.png)
    assert result.receipt["calibration"]["confidence"] is None
    assert result.receipt["waveform"] is None
    assert result.overlay_png is None
    with pytest.raises(ValueError, match="requires accepted synthetic waveform"):
        prepare_model_input(result.receipt)


def test_changed_scan_bytes_cannot_reuse_calibration(synthetic_scan: SyntheticCtg) -> None:
    changed = synthetic_scan.png + b"\n"
    result = digitize_ctg(
        changed, calibration=synthetic_scan.calibration, data_class="generated_synthetic"
    )
    assert result.receipt["reasons"] == ["calibration_source_mismatch"]
    assert result.receipt["source"]["source_sha256"] == _digest(changed)
    assert result.receipt["waveform"] is None


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("paper_speed_cm_min", None, "calibration_missing_scale"),
        ("axes_visible", False, "calibration_axes_cropped_or_unverified"),
        ("confidence", 0.5, "insufficient_calibration_confidence"),
        ("pixels_per_cm", math.nan, "invalid_calibration"),
        ("affine", (1.0, 0.3, 64.0, 0.0, 1.0, 64.0), "unsupported_scan_transform"),
        ("toco_top", 400.0, "overlapping_channel_bands"),
        ("affine", (1.0, 0.0, 4000.0, 0.0, 1.0, 64.0), "calibration_outside_scan"),
        ("paper_speed_cm_min", 0.5, "unsupported_calibration"),
    ],
)
def test_unresolved_or_invalid_calibration_is_negative_evidence(
    synthetic_scan: SyntheticCtg, field: str, value: object, reason: str
) -> None:
    changed: Calibration = replace(synthetic_scan.calibration, **{field: value})
    result = digitize_ctg(synthetic_scan.png, calibration=changed, data_class="generated_synthetic")
    assert result.receipt["status"] == "negative_evidence"
    assert result.receipt["reasons"] == [reason]
    assert result.receipt["source"]["source_sha256"] == _digest(synthetic_scan.png)
    assert result.receipt["waveform"] is None
    assert result.overlay_png is None
    # Even nonfinite caller input must yield serialisable negative evidence.
    assert b"NaN" not in receipt_bytes(result.receipt)


def test_calibrated_speed_controls_time_and_is_not_guessed(synthetic_scan: SyntheticCtg) -> None:
    first = digitize_ctg(
        synthetic_scan.png, calibration=synthetic_scan.calibration, data_class="generated_synthetic"
    )
    explicit_three = replace(synthetic_scan.calibration, paper_speed_cm_min=3.0)
    changed = digitize_ctg(
        synthetic_scan.png, calibration=explicit_three, data_class="generated_synthetic"
    )
    first_wave, changed_wave = first.receipt["waveform"], changed.receipt["waveform"]
    assert first_wave is not None
    assert changed_wave is not None
    assert first_wave["relative_seconds"][-1] == 30
    assert changed_wave["relative_seconds"][-1] == 10
    assert first_wave["waveform_sha256"] != changed_wave["waveform_sha256"]
    # Calibration is a declaration: this prototype neither reads nor validates
    # the printed speed label. Removing the declaration must not infer that label.
    absent = digitize_ctg(
        synthetic_scan.png,
        calibration=replace(synthetic_scan.calibration, paper_speed_cm_min=None),
        data_class="generated_synthetic",
    )
    assert absent.receipt["reasons"] == ["calibration_missing_scale"]


def test_offset_clock_correction_and_relative_origin_are_separate(
    synthetic_scan: SyntheticCtg,
) -> None:
    result = digitize_ctg(
        synthetic_scan.png,
        calibration=synthetic_scan.calibration,
        data_class="generated_synthetic",
        time_anchor="2000-01-01T23:59:00+10:00",
        strip_offset_seconds=120,
        clock_correction_seconds=-30,
        correction_evidence_ref="synthetic-clock-check-v1",
    )
    assert result.receipt["timing"]["start_utc"] == "2000-01-01T14:00:30Z"
    assert result.receipt["timing"]["strip_offset_seconds"] == 120
    assert result.receipt["timing"]["clock_correction_seconds"] == -30
    waveform = result.receipt["waveform"]
    assert waveform is not None
    assert waveform["relative_seconds"][0] == 0
    assert waveform["relative_time_origin"] == "first_digitized_sample"


@pytest.mark.parametrize(
    "anchor",
    [
        "2000-01-01T23:59:00",
        "2000-01-01T23:59:00-00:00",
        "2000-01-01T23:59:00 Australia/Brisbane",
        "2000-01-01T23:59+10:00",
    ],
)
def test_imprecise_or_unknown_clock_never_acquires_a_utc_anchor(
    synthetic_scan: SyntheticCtg, anchor: str
) -> None:
    result = digitize_ctg(
        synthetic_scan.png,
        calibration=synthetic_scan.calibration,
        data_class="generated_synthetic",
        time_anchor=anchor,
    )
    assert result.receipt["timing"]["start_utc"] is None
    assert result.receipt["timing"]["status"] == "unresolved"
    assert "absolute_time_unresolved" in result.receipt["reasons"]
    assert result.receipt["waveform"] is not None


def test_clock_correction_needs_its_own_evidence(synthetic_scan: SyntheticCtg) -> None:
    with pytest.raises(ValueError, match="clock correction requires an evidence reference"):
        digitize_ctg(
            synthetic_scan.png,
            calibration=synthetic_scan.calibration,
            data_class="generated_synthetic",
            clock_correction_seconds=1,
        )


def test_annotations_and_retrospective_review_cannot_change_model_input(
    synthetic_scan: SyntheticCtg,
) -> None:
    digest = synthetic_scan.calibration.source_sha256
    sticker = StickerAnnotation(
        digest,
        (20, 20, 60, 40),
        "Synthetic midwife sticker A",
        "midwife",
        recorded_at="2000-01-01T00:00:00+10:00",
    )
    panel = PanelReview(digest, "Synthetic panel appraisal A", "2000-01-02T00:00:00+10:00")
    first = digitize_ctg(
        synthetic_scan.png,
        calibration=synthetic_scan.calibration,
        data_class="generated_synthetic",
        contemporaneous_annotations=(sticker,),
        retrospective_panel_review=(panel,),
    )
    later = digitize_ctg(
        synthetic_scan.png,
        calibration=synthetic_scan.calibration,
        data_class="generated_synthetic",
        contemporaneous_annotations=(replace(sticker, text="Changed synthetic sticker"),),
        retrospective_panel_review=(replace(panel, text="Changed synthetic later outcome"),),
    )
    assert first.receipt["contemporaneous_annotations"][0]["text"] == sticker.text
    assert first.receipt["retrospective_panel_review"][0]["text"] == panel.text
    assert first.receipt["contemporaneous_annotations"][0]["available_at"]["status"] == "unknown"
    assert first.receipt["waveform"] == later.receipt["waveform"]
    assert first.receipt["overlay"] == later.receipt["overlay"]
    assert first.overlay_png == later.overlay_png
    assert first.receipt["receipt_sha256"] != later.receipt["receipt_sha256"]
    assert prepare_model_input(first.receipt) == prepare_model_input(later.receipt)
    assert first.receipt["model"]["reason"] == "no_qualified_backend"
    assert all(value is None for value in first.receipt["model"]["features"].values())


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("source", "data_class"), "clinical", "source or calibration binding invalid"),
        (
            ("source", "source_sha256"),
            "sha256:" + "b" * 64,
            "source or calibration binding invalid",
        ),
        (("waveform", "sample_rate_hz"), 1, "unsupported CTG sample rate or resolution"),
        (("waveform", "fhr", "values", 0), "140", "invalid CTG sample"),
        (("waveform", "fhr", "values"), [], "invalid CTG channel dimensions or units"),
        (("waveform", "fhr", "sample_status", 0), "missing", "missing CTG sample must be null"),
        (("waveform", "fhr", "sample_count"), 1, "invalid CTG channel dimensions or units"),
        (("waveform", "fhr", "signal_loss_percent"), 80, "quality inconsistent with masks"),
        (("waveform", "fhr", "missing_samples"), 8, "quality inconsistent with masks"),
        (("waveform", "fhr", "units"), "mmHg", "invalid CTG channel dimensions or units"),
        (("waveform", "relative_seconds", 1), 10, "inconsistent CTG channel or time dimensions"),
        (("calibration", "parameters", "paper_speed_cm_min"), None, "calibration"),
        (("calibration", "parameters", "paper_speed_cm_min"), True, "calibration speed"),
        (("calibration", "parameters", "pixels_per_cm"), False, "calibration pixel scale"),
        (("waveform", "effective_pixel_rate_hz"), 200, "resolution"),
    ],
)
def test_rehashed_invalid_receipts_cannot_prepare_model_input(
    accepted: JsonObject, path: tuple[str | int, ...], value: object, message: str
) -> None:
    changed = _copy(accepted)
    _mutate(changed, path, value)
    _rehash(changed)
    with pytest.raises(ValueError, match=message):
        prepare_model_input(changed)


def test_empty_receipt_is_a_validation_error() -> None:
    with pytest.raises(ValueError, match="CTG receipt"):
        prepare_model_input({})


@pytest.mark.parametrize("kind", ["pdf", "corrupt_png"])
def test_unsupported_or_corrupt_media_retains_exact_source_binding(
    synthetic_scan: SyntheticCtg, kind: str
) -> None:
    scan = b"%PDF-1.4\n% GENERATED SYNTHETIC\n%%EOF\n" if kind == "pdf" else synthetic_scan.png[:33]
    calibration = replace(synthetic_scan.calibration, source_sha256=_digest(scan))
    result = digitize_ctg(scan, calibration=calibration, data_class="generated_synthetic")
    assert result.receipt["status"] == "negative_evidence"
    assert result.receipt["source"]["source_sha256"] == _digest(scan)
    assert result.receipt["reasons"] == ["unsupported_media" if kind == "pdf" else "invalid_png"]
    assert result.receipt["waveform"] is None


def test_missing_pillow_has_a_negative_receipt(
    synthetic_scan: SyntheticCtg, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unavailable() -> Images:
        raise ImportError("synthetic missing optional dependency")

    monkeypatch.setattr(raster, "image_module", unavailable)
    result = digitize_ctg(
        synthetic_scan.png, calibration=synthetic_scan.calibration, data_class="generated_synthetic"
    )
    assert result.receipt["reasons"] == ["optional_dependency_unavailable"]
    assert result.receipt["source"]["source_sha256"] == _digest(synthetic_scan.png)
    assert result.receipt["waveform"] is None


def test_duplicate_png_header_cannot_bypass_decoder_resource_guard(
    synthetic_scan: SyntheticCtg,
) -> None:
    payload = struct.pack(">II", 20_000, 20_000) + synthetic_scan.png[24:29]
    typed_payload = b"IHDR" + payload
    second_header = (
        struct.pack(">I", len(payload))
        + typed_payload
        + struct.pack(">I", zlib.crc32(typed_payload))
    )
    altered = synthetic_scan.png[:33] + second_header + synthetic_scan.png[33:]
    calibration = replace(synthetic_scan.calibration, source_sha256=_digest(altered))
    result = digitize_ctg(altered, calibration=calibration, data_class="generated_synthetic")
    assert result.receipt["reasons"] == ["invalid_png"]
    assert result.receipt["source"]["source_sha256"] == _digest(altered)
    assert result.receipt["waveform"] is None


@pytest.mark.parametrize(
    ("x", "shift_y", "expected"),
    [
        (1.0, 0.0, "observed"),
        (0.0, 0.0, "missing"),
        (-1.0, 0.0, "ambiguous"),
        (3.0, 0.0, "ambiguous"),
        (1.0, -1.0, "ambiguous"),
        (1.0, 1.0, "ambiguous"),
    ],
)
def test_channel_bounds_preserve_observed_missing_and_ambiguous(
    synthetic_scan: SyntheticCtg, x: float, shift_y: float, expected: str
) -> None:
    # Direct helper fault injection: public affine calibration has a separate guard.
    calibration = replace(synthetic_scan.calibration, affine=(1.0, 0.0, 0.0, 0.0, 1.0, shift_y))
    pixels = b"\xff" * 12 + b"\x00" * 3 + b"\xff" * 12
    channel = sample_channel(pixels, 3, calibration, [x], 0.0, 2.0, 0.0, 200.0, "bpm")
    assert channel["sample_status"] == [expected]
    assert channel["values"] == ([100.0] if expected == "observed" else [None])
    assert channel["ambiguous_samples"] == int(expected == "ambiguous")
    assert channel["missing_samples"] == int(expected == "missing")
    assert channel["signal_loss_percent"] == (0 if expected == "observed" else 100)


def test_outside_column_cannot_alias_the_next_raster_row(synthetic_scan: SyntheticCtg) -> None:
    calibration = replace(synthetic_scan.calibration, affine=(1.0, 0.0, 0.0, 0.0, 1.0, 0.0))
    # Four rows, with ink only in row two, column zero. Column three is outside.
    pixels = b"\xff" * 18 + b"\x00" * 3 + b"\xff" * 15
    channel = sample_channel(pixels, 3, calibration, [3.0], 0.0, 2.0, 0.0, 200.0, "bpm")
    assert channel["sample_status"] == ["ambiguous"]
    assert channel["values"] == [None]
    assert channel["ambiguous_samples"] == 1
    assert channel["missing_samples"] == 0
