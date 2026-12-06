"""Invented line geometry; never patient data or a physical-calibration oracle."""

from __future__ import annotations

import json
import struct
from hashlib import sha256
from io import BytesIO
from unittest.mock import Mock

import pytest

from adapters.ctg_evidence import grid
from adapters.ctg_evidence._raster import Colour, draw_module, image_module

PNG_HEADER = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
PINK = (245, 180, 200)
GREEN = (170, 225, 190)


def scan(
    *,
    pitch: float = 20,
    colour: Colour = PINK,
    skew: float = 0.0,
    fault: str = "none",
    label: str = "",
) -> bytes:
    image = image_module().new("RGB", (360, 320), (255, 255, 255))
    try:
        draw = draw_module().Draw(image)
        if fault != "blank":
            for index in range(9):
                x = 35 + index * pitch
                if fault == "irregular" and index == 4:
                    x += 5
                if fault == "missing_line" and index == 4:
                    continue
                ink = GREEN if fault == "mixed" and index == 4 else colour
                if fault == "major" and index % 4 == 0:
                    ink = (220, 140, 170) if colour == PINK else (140, 195, 160)
                draw.line([(x, 30), (x + skew * 220, 250)], ink)
            if fault != "vertical_only":
                for y in (*range(30, 131, 10), *range(170, 251, 10)):
                    draw.line(
                        [(35 + skew * (y - 30), y), (35 + 8 * pitch + skew * (y - 30), y)],
                        colour,
                    )
            if fault == "occluded":
                draw.line([(30, 90), (340, 90)], (20, 20, 20), 5)
                draw.line([(30, 180), (340, 180)], (20, 20, 20), 5)
        if label:
            draw.text((15, 7), label, (20, 20, 20))
        out = BytesIO()
        image.save(out, "PNG")
        return out.getvalue()
    finally:
        image.close()


@pytest.mark.parametrize(("pitch", "colour"), [(6, PINK), (12, GREEN), (20, PINK), (30, GREEN)])
def test_regular_grid_recovers_pixel_geometry(pitch: int, colour: Colour) -> None:
    png = scan(pitch=pitch, colour=colour)
    result = grid.inspect_grid(png, data_class="generated_synthetic")
    assert result["status"] == "detected_synthetic_grid"
    assert result["source_sha256"] == "sha256:" + sha256(png).hexdigest()
    assert result["source_bytes"] == len(png)
    evidence = result["grid"]
    assert evidence is not None
    assert evidence["colour_family"] == ("pink" if colour == PINK else "green")
    assert evidence["vertical_line_x_px"] == list(range(35, 35 + 9 * pitch, pitch))
    assert evidence["horizontal_line_y_px"] == [*range(30, 131, 10), *range(170, 251, 10)]
    assert evidence["x_repeat_px"] == pitch
    assert evidence["y_repeat_px"] == 10
    assert evidence["y_gaps_px"].count(40) == 1
    assert result["physical_calibration"] is None
    assert result["calibration_admission"] == "blocked"
    assert result["clinical_interpretation"] == "disabled"
    assert result["timeline_admission"] == "blocked"
    body = {key: value for key, value in result.items() if key != "receipt_sha256"}
    encoded = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    expected = sha256(encoded).hexdigest()
    assert result["receipt_sha256"] == "sha256:" + expected
    assert result == grid.inspect_grid(png, data_class="generated_synthetic")


def test_occlusion_retains_visible_line_spacing_and_missing_rows() -> None:
    result = grid.inspect_grid(scan(fault="occluded"), data_class="generated_synthetic")
    evidence = result["grid"]
    assert evidence is not None
    assert evidence["x_repeat_px"] == 20
    assert evidence["y_repeat_px"] == 10
    assert 90 not in evidence["horizontal_line_y_px"]
    assert 180 not in evidence["horizontal_line_y_px"]
    assert 20 in evidence["y_gaps_px"]


@pytest.mark.parametrize(
    ("fault", "skew", "colour", "reason"),
    [
        ("blank", 0.0, PINK, "grid_palette_not_found"),
        ("none", 0.0, (100, 100, 100), "grid_palette_not_found"),
        ("mixed", 0.0, PINK, "mixed_grid_palettes"),
        ("none", 0.06, PINK, "insufficient_straight_grid_lines"),
        ("vertical_only", 0.0, PINK, "insufficient_straight_grid_lines"),
        ("irregular", 0.0, PINK, "irregular_grid_spacing"),
        ("missing_line", 0.0, PINK, "irregular_grid_spacing"),
    ],
)
def test_unsupported_grid_abstains(fault: str, skew: float, colour: Colour, reason: str) -> None:
    result = grid.inspect_grid(
        scan(fault=fault, skew=skew, colour=colour), data_class="generated_synthetic"
    )
    assert result["status"] == "negative_evidence"
    assert result["reason"] == reason
    assert result["grid"] is None
    assert result["physical_calibration"] is None


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        (b"not PNG", "unsupported_media"),
        (PNG_HEADER, "invalid_or_oversized_png"),
        (b"\x89PNG\r\n\x1a\n" + b"x" * 16, "invalid_or_oversized_png"),
        (PNG_HEADER + struct.pack(">II", 4097, 1), "unsupported_raster_dimensions"),
        (PNG_HEADER + struct.pack(">II", 4096, 4096), "unsupported_raster_dimensions"),
        (PNG_HEADER + struct.pack(">II", 0, 100), "unsupported_raster_dimensions"),
        (PNG_HEADER + struct.pack(">II", 100, 100), "invalid_png"),
    ],
)
def test_malformed_and_resource_limited_sources(payload: bytes, reason: str) -> None:
    result = grid.inspect_grid(payload, data_class="generated_synthetic")
    assert result["reason"] == reason
    assert result["grid"] is None
    assert result["source_sha256"] == "sha256:" + sha256(payload).hexdigest()


def test_data_class_and_bytes_gate() -> None:
    with pytest.raises(
        ValueError, match=r"^grid inspection accepts generated synthetic inputs only$"
    ):
        grid.inspect_grid(b"PNG", data_class="clinical")
    with pytest.raises(ValueError, match=r"^scan must be bytes$"):
        grid.inspect_grid(bytearray(b"PNG"), data_class="generated_synthetic")


def test_decoder_unavailable_and_wrong_raster_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    png = scan()
    monkeypatch.setattr(grid, "open_png", Mock(side_effect=ImportError("invented missing decoder")))
    result = grid.inspect_grid(png, data_class="generated_synthetic")
    assert result["reason"] == "optional_dependency_unavailable"
    image = Mock(mode="RGBA", size=(360, 320), n_frames=1)
    monkeypatch.setattr(grid, "open_png", Mock(return_value=image))
    result = grid.inspect_grid(png, data_class="generated_synthetic")
    assert result["reason"] == "unsupported_raster_format"
    image.close.assert_called_once()


@pytest.mark.parametrize("colour", [PINK, GREEN])
def test_major_lines_share_palette_without_asserting_physical_units(colour: Colour) -> None:
    result = grid.inspect_grid(
        scan(pitch=12.5, colour=colour, fault="major"), data_class="generated_synthetic"
    )
    evidence = result["grid"]
    assert evidence is not None
    assert evidence["x_repeat_px"] == 12.5
    assert evidence["vertical_line_x_px"] == [35, 47, 60, 72, 85, 97, 110, 122, 135]
    assert result["data_class"] == "generated_synthetic"
    assert result["physical_calibration"] is None


@pytest.mark.parametrize("pitch", [2, 3])
def test_unsupported_dense_spacing_abstains(pitch: int) -> None:
    result = grid.inspect_grid(scan(pitch=pitch), data_class="generated_synthetic")
    assert result["reason"] == "irregular_grid_spacing"


@pytest.mark.parametrize("fault", ["dimensions", "frames", "read_error", "short_payload"])
def test_invalid_decoded_raster_is_closed(fault: str, monkeypatch: pytest.MonkeyPatch) -> None:
    png = scan()
    image = Mock(mode="RGB", size=(360, 320), n_frames=1)
    if fault == "dimensions":
        image.size = (320, 360)
    elif fault == "frames":
        image.n_frames = 2
    elif fault == "read_error":
        image.tobytes.side_effect = OSError("invented read failure")
    else:
        image.tobytes.return_value = b"short"
    monkeypatch.setattr(grid, "open_png", Mock(return_value=image))
    result = grid.inspect_grid(png, data_class="generated_synthetic")
    expected = "unsupported_raster_format" if fault in ("dimensions", "frames") else "invalid_png"
    assert result["reason"] == expected
    assert result["grid"] is None
    image.close.assert_called_once()


def test_unsupported_decoder_interface(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(grid, "open_png", Mock(side_effect=RuntimeError("invented interface")))
    result = grid.inspect_grid(scan(), data_class="generated_synthetic")
    assert result["reason"] == "decoder_interface_mismatch"
    assert result["grid"] is None


def test_different_printed_scales_never_become_physical_calibration() -> None:
    first = grid.inspect_grid(scan(label="1 cm/min; 30-240 bpm"), data_class="generated_synthetic")
    second = grid.inspect_grid(scan(label="3 cm/min; 50-210 bpm"), data_class="generated_synthetic")
    assert first["grid"] is not None
    assert first["grid"] == second["grid"]
    assert first["source_sha256"] != second["source_sha256"]
    assert first["receipt_sha256"] != second["receipt_sha256"]
    for receipt in (first, second):
        assert receipt["physical_calibration"] is None
        assert receipt["calibration_admission"] == "blocked"
