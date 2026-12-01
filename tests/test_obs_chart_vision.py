"""Discriminating pixel/OCR, provenance and abstention tests using invented input."""

from __future__ import annotations

import hashlib
import shutil
import struct
import subprocess
import time
import zlib
from datetime import date, timedelta
from pathlib import Path

import cv2
import numpy as np
import pytest

from adapters.obs_chart_evidence import vision
from adapters.obs_chart_evidence.models import ChartContext
from adapters.obs_chart_evidence.rules import evaluate_column
from adapters.obs_chart_evidence.template import (
    COLUMN_WIDTH,
    GRID_LEFT,
    GRID_RIGHT,
    HEIGHT,
    LEGEND_REGION,
    PANELS,
    ROW_HEIGHT,
    TITLE_REGION,
    WIDTH,
)
from adapters.obs_chart_evidence.vision import (
    CapabilityUnavailableError,
    ChartExtractionError,
    Image,
    extract_chart,
)
from tests.fixtures.synthetic_obs_chart import generate_chart

NATIVE_OCR = pytest.mark.skipif(
    shutil.which("tesseract") is None,
    reason="native Tesseract unavailable; no actual OCR qualification claimed",
)


@pytest.fixture(scope="module")
def invented_chart(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return generate_chart(tmp_path_factory.mktemp("synthetic-obs") / "invented.png")


def _write_pixels(path: Path, pixels: Image) -> Path:
    success, encoded = cv2.imencode(".png", pixels)
    assert success
    path.write_bytes(encoded.tobytes())
    return path


@NATIVE_OCR
def test_actual_pixels_and_local_ocr_retain_intervals_and_blur_gaps(invented_chart: Path) -> None:
    receipt = extract_chart(invented_chart, synthetic=True)
    assert receipt.image_sha256 == hashlib.sha256(invented_chart.read_bytes()).hexdigest()
    assert (receipt.width, receipt.height, receipt.template_id) == (1800, 2280, "synthetic-obs-v1")
    assert receipt.gaps == ()
    normal, deterioration, emergency, blurred = receipt.columns
    assert normal.written_total == 0
    assert normal.oxygen_mode == "RA"
    normal_oxygen = next(point for point in normal.points if point.vital == "oxygen_flow")
    assert (normal_oxygen.lower, normal_oxygen.upper) == (0, 0)
    context = ChartContext("qadds-sw150-v6-default120", True, True, "default120")
    normal_audit = evaluate_column(normal, context)
    assert normal_audit.score_status == "complete"
    assert normal_audit.calculated_total == 0
    assert deterioration.written_total == 2
    assert deterioration.raw_written_total == "2"
    assert deterioration.raw_oxygen_mode == "NP"
    deterioration_audit = evaluate_column(deterioration, context)
    assert deterioration_audit.calculated_total == 4
    assert deterioration_audit.discrepancy == 2
    assert deterioration.timestamp is not None
    assert deterioration.timestamp.isoformat() == "2000-01-01T08:15:00+10:00"
    points = {point.vital: point for point in deterioration.points}
    # Independent labels: the reader cannot inspect these expected values.
    assert (points["rr"].lower, points["rr"].upper) == (21, 24)
    assert (points["spo2"].lower, points["spo2"].upper) == (90, 94)
    assert (points["oxygen_flow"].lower, points["oxygen_flow"].upper) == (2, 5)
    assert (points["sbp"].lower, points["sbp"].upper) == (120, 129)
    assert (points["dbp"].lower, points["dbp"].upper) == (70, 79)
    assert (points["hr"].lower, points["hr"].upper) == (100, 109)
    assert (points["temperature"].lower, points["temperature"].upper) == (37, 37.4)
    assert points["consciousness"].category == "A"
    assert points["sedation"].lower == 0
    assert len(emergency.points) == 9
    assert next(point for point in emergency.points if point.vital == "rr").lower == 35
    assert (
        next(point for point in emergency.points if point.vital == "consciousness").category == "P"
    )
    assert blurred.points == ()
    assert {gap.vital for gap in blurred.gaps if gap.code == "plot_illegible"} == {
        "rr",
        "spo2",
        "oxygen_flow",
        "sbp",
        "dbp",
        "hr",
        "temperature",
        "consciousness",
        "sedation",
    }
    for column in receipt.columns:
        assert len(column.timestamp_anchor_regions) == 2
        for point in column.points:
            assert point.region.source_sha256 == receipt.image_sha256
            assert 0 <= point.region.x0 < point.region.x1 <= receipt.width
            assert 0 <= point.region.y0 < point.region.y1 <= receipt.height
            assert point.method == "plot"
    fingerprints = dict(receipt.engine_versions)
    assert fingerprints["tesseract"].startswith("tesseract ")
    assert all(
        len(fingerprints[name]) == 64
        for name in (
            "vision-source-sha256",
            "template-source-sha256",
            "ocr-config-sha256",
        )
    )


@NATIVE_OCR
def test_column_pixel_swap_changes_extraction_without_a_fixture_oracle(
    invented_chart: Path,
    tmp_path: Path,
) -> None:
    pixels, _ = vision.load_bounded_png(invented_chart)
    first = pixels[180:2200, GRID_LEFT : GRID_LEFT + COLUMN_WIDTH].copy()
    second = pixels[180:2200, GRID_LEFT + COLUMN_WIDTH : GRID_LEFT + 2 * COLUMN_WIDTH].copy()
    pixels[180:2200, GRID_LEFT : GRID_LEFT + COLUMN_WIDTH] = second
    pixels[180:2200, GRID_LEFT + COLUMN_WIDTH : GRID_LEFT + 2 * COLUMN_WIDTH] = first
    result = extract_chart(_write_pixels(tmp_path / "swapped.png", pixels), synthetic=True)
    assert result.columns[0].written_total == 2
    assert result.columns[1].written_total == 0
    assert result.columns[0].timestamp is not None
    assert result.columns[0].timestamp.minute == 15
    assert next(point for point in result.columns[0].points if point.vital == "rr").lower == 21
    assert result.image_sha256 != hashlib.sha256(invented_chart.read_bytes()).hexdigest()


@NATIVE_OCR
def test_png_metadata_cannot_supply_an_observation(invented_chart: Path, tmp_path: Path) -> None:
    payload = invented_chart.read_bytes()
    contents = b"expected_total\x0099"
    chunk_body = b"tEXt" + contents
    chunk = (
        struct.pack(">I", len(contents)) + chunk_body + struct.pack(">I", zlib.crc32(chunk_body))
    )
    path = tmp_path / "untrusted-metadata.png"
    path.write_bytes(payload[:-12] + chunk + payload[-12:])
    receipt = extract_chart(path, synthetic=True)
    assert receipt.columns[1].written_total == 2
    assert receipt.image_sha256 == hashlib.sha256(path.read_bytes()).hexdigest()


@NATIVE_OCR
@pytest.mark.parametrize(
    ("variant", "gap"),
    [
        ("missing_date", "date_anchor_unreadable"),
        ("missing_timezone", "timezone_anchor_unreadable"),
    ],
)
def test_missing_page_anchor_withholds_all_times(tmp_path: Path, variant: str, gap: str) -> None:
    receipt = extract_chart(
        generate_chart(tmp_path / "missing-anchor.png", variant=variant), synthetic=True
    )
    assert gap in {item.code for item in receipt.gaps}
    assert all(column.timestamp is None for column in receipt.columns)
    assert all(
        "timestamp_anchor_unavailable" in {item.code for item in column.gaps}
        for column in receipt.columns
    )


@NATIVE_OCR
@pytest.mark.parametrize(
    ("variant", "gap"),
    [
        ("missing_time", "timestamp_unreadable"),
        ("missing_mode", "oxygen_mode_unreadable"),
        ("missing_total", "written_total_unreadable"),
    ],
)
def test_missing_ocr_fields_stay_unknown(tmp_path: Path, variant: str, gap: str) -> None:
    column = extract_chart(
        generate_chart(tmp_path / "missing-field.png", variant=variant), synthetic=True
    ).columns[1]
    assert gap in {item.code for item in column.gaps}
    if variant == "missing_time":
        assert column.timestamp is None
    elif variant == "missing_mode":
        assert column.oxygen_mode is None
    else:
        assert column.written_total is None


@NATIVE_OCR
def test_clock_reversal_does_not_infer_midnight_rollover(tmp_path: Path) -> None:
    columns = extract_chart(
        generate_chart(tmp_path / "clock.png", variant="midnight"), synthetic=True
    ).columns
    moments = [column.timestamp for column in columns]
    assert all(moment is not None and moment.date() == date(2000, 1, 1) for moment in moments)
    before, after = moments[1], moments[2]
    assert before is not None
    assert after is not None
    assert after < before


@NATIVE_OCR
@pytest.mark.parametrize(
    ("variant", "vital", "gap"),
    [
        ("ambiguous", "rr", "plot_ambiguous"),
        ("off_grid", "rr", "plot_off_grid"),
        ("missing", "rr", "plot_missing"),
        ("bp_symbol_conflict", "sbp", "plot_ambiguous"),
    ],
)
def test_unreadable_mark_does_not_coexist_with_a_selected_value(
    tmp_path: Path,
    variant: str,
    vital: str,
    gap: str,
) -> None:
    column = extract_chart(
        generate_chart(tmp_path / "marks.png", variant=variant), synthetic=True
    ).columns[1]
    assert any(item.code == gap and item.vital == vital for item in column.gaps)
    assert not any(point.vital == vital for point in column.points)


def test_explicit_synthetic_boundary_and_registration(invented_chart: Path, tmp_path: Path) -> None:
    with pytest.raises(ChartExtractionError, match="explicit generated-synthetic"):
        extract_chart(invented_chart)
    bad = generate_chart(tmp_path / "bad.png", variant="bad_registration")
    with pytest.raises(ChartExtractionError, match="anchors are missing or displaced"):
        extract_chart(bad, synthetic=True)
    pixels, _ = vision.load_bounded_png(invented_chart)
    pixels[PANELS[0].y0, GRID_LEFT : GRID_LEFT + 200] = 255
    with pytest.raises(ChartExtractionError, match="grid registration failed"):
        vision.validate_registration(pixels)
    pixels, _ = vision.load_bounded_png(invented_chart)
    pixels[PANELS[0].y0 : PANELS[0].y1, GRID_LEFT] = 255
    with pytest.raises(ChartExtractionError, match="column registration failed"):
        vision.validate_registration(pixels)


@pytest.mark.parametrize(
    ("direction", "bright_pixels", "accepted"),
    [("row", 27, True), ("row", 28, False), ("column", 3, True), ("column", 4, False)],
)
def test_registration_brightness_and_density_boundaries(
    invented_chart: Path, direction: str, bright_pixels: int, accepted: bool
) -> None:
    pixels, _ = vision.load_bounded_png(invented_chart)
    panel = PANELS[0]
    if direction == "row":
        line = pixels[panel.y0, GRID_LEFT:GRID_RIGHT]
        error = "grid registration failed"
    else:
        line = pixels[panel.y0 : panel.y1, GRID_LEFT]
        assert not line.flags.c_contiguous
        error = "column registration failed"
    # Unequal channels distinguish the mean criterion from per-channel tests.
    # Sums 629 and 630 straddle the strict brightness boundary without overflow.
    line[:] = (255, 255, 119)
    line[:bright_pixels] = (255, 255, 120)
    if accepted:
        vision.validate_registration(pixels)
    else:
        with pytest.raises(ChartExtractionError, match=error):
            vision.validate_registration(pixels)


@pytest.mark.parametrize("alteration", ["erased", "changed"])
def test_unreadable_or_changed_axis_labels_invalidate_the_template(
    invented_chart: Path,
    tmp_path: Path,
    alteration: str,
) -> None:
    pixels, _ = vision.load_bounded_png(invented_chart)
    if alteration == "erased":
        x0, y0, x1, y1 = LEGEND_REGION
        pixels[y0:y1, x0:x1] = 255
    else:
        panel = next(panel for panel in PANELS if panel.vital == "oxygen_flow")
        y0 = panel.y1 - ROW_HEIGHT
        pixels[y0 : y0 + ROW_HEIGHT, 145:330] = 255
        cv2.putText(
            pixels,
            "99",
            (160, y0 + 16),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (20, 20, 20),
            1,
            cv2.LINE_AA,
        )
    path = _write_pixels(tmp_path / "altered-legend.png", pixels)
    with pytest.raises(ChartExtractionError, match="printed legend does not match"):
        extract_chart(path, synthetic=True)


@NATIVE_OCR
def test_clinical_or_unknown_identity_is_refused(tmp_path: Path) -> None:
    path = generate_chart(tmp_path / "unknown.png", variant="unknown_template")
    with pytest.raises(ChartExtractionError, match="unsupported chart identity"):
        extract_chart(path, synthetic=True)


def test_missing_tesseract_is_a_controlled_capability_error(
    invented_chart: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable(_executable: str) -> None:
        return None

    monkeypatch.setattr(vision.shutil, "which", unavailable)
    with pytest.raises(CapabilityUnavailableError, match="local Tesseract is not installed"):
        extract_chart(invented_chart, synthetic=True)


@pytest.mark.parametrize("version", [b"", b"unexpected version\n"])
def test_unknown_native_version_is_refused(
    invented_chart: Path,
    monkeypatch: pytest.MonkeyPatch,
    version: bytes,
) -> None:
    def locate(_executable: str) -> str:
        return "/synthetic/tesseract"

    def fake_run(_argv: list[str], _payload: bytes | None, _deadline: float) -> bytes:
        return version

    monkeypatch.setattr(vision.shutil, "which", locate)
    monkeypatch.setattr(vision, "run_local_ocr", fake_run)
    with pytest.raises(CapabilityUnavailableError, match="version could not be established"):
        extract_chart(invented_chart, synthetic=True)


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"not a PNG", "valid PNG header"),
        (
            b"\x89PNG\r\n\x1a\n"
            b"\x00\x00\x00\rIHDR" + struct.pack(">IIBBBBB", 20000, 20000, 8, 2, 0, 0, 0) + b"xxxx",
            "dimensions or pixel budget",
        ),
        (
            b"\x89PNG\r\n\x1a\n"
            b"\x00\x00\x00\rIHDR"
            + struct.pack(">IIBBBBB", WIDTH, HEIGHT, 16, 2, 0, 0, 0)
            + b"xxxx",
            "unsupported PNG encoding",
        ),
        (
            b"\x89PNG\r\n\x1a\n"
            b"\x00\x00\x00\rIHDR" + struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0) + b"xxxx",
            "pixels could not be decoded",
        ),
    ],
)
def test_png_is_bounded_before_decode(tmp_path: Path, data: bytes, message: str) -> None:
    path = tmp_path / "invalid.png"
    path.write_bytes(data)
    with pytest.raises(ChartExtractionError, match=message):
        vision.load_bounded_png(path)


def test_input_file_boundaries(tmp_path: Path) -> None:
    with pytest.raises(ChartExtractionError, match="PNG input could not be read"):
        vision.load_bounded_png(tmp_path / "absent.png")
    with pytest.raises(ChartExtractionError, match="bounded regular file"):
        vision.load_bounded_png(tmp_path)
    big = tmp_path / "big.png"
    with big.open("wb") as handle:
        handle.truncate(vision.MAX_FILE_BYTES + 1)
    with pytest.raises(ChartExtractionError, match="bounded regular file"):
        vision.load_bounded_png(big)


def test_invisible_alpha_ink_is_not_extracted(invented_chart: Path, tmp_path: Path) -> None:
    pixels, _ = vision.load_bounded_png(invented_chart)
    rgba = np.asarray(cv2.cvtColor(pixels, cv2.COLOR_BGR2BGRA), dtype=np.uint8)
    rgba[:, :, 3] = 0
    path = _write_pixels(tmp_path / "invisible.png", rgba)
    with pytest.raises(ChartExtractionError, match="unsupported PNG encoding"):
        vision.load_bounded_png(path)


@pytest.mark.parametrize(
    "payload",
    [
        b"wrong\tcolumns\n",
        b"level\tconf\ttext\n5\tNaN\t08:00\n",
        b"level\tconf\ttext\n5\t101\t08:00\n",
        b"level\tconf\ttext\n5\t0\n",
        b"level\tconf\ttext\n5\t90\t" + b"A" * 97 + b"\n",
        b"\xff",
        b"level\tconf\ttext\n5\t90\tA\textra\n",
    ],
)
def test_corrupt_ocr_output_is_not_treated_as_evidence(payload: bytes) -> None:
    with pytest.raises(CapabilityUnavailableError, match="invalid TSV"):
        vision.parse_tesseract_tsv(payload)


def test_ocr_confidence_floor_and_empty_tokens() -> None:
    assert not vision.parse_tesseract_tsv(b"level\tconf\ttext\n1\t-1\t\n5\t90\t\n").readable
    poor = vision.parse_tesseract_tsv(b"level\tconf\ttext\n5\t69.99\t08:00\n")
    assert poor.raw == "08:00"
    assert not poor.readable
    assert vision.parse_tesseract_tsv(b"level\tconf\ttext\n5\t70\t08:00\n").readable


@pytest.mark.parametrize("value", ["", "2000-02-30", "20000132", "2000/01/01", "00-01-01"])
def test_invalid_date_is_not_repaired(value: str) -> None:
    assert vision.parse_date_anchor(vision.OcrText(value, 99)) is None


@pytest.mark.parametrize("value", ["", "Australia/Brisbane", "10:00", "+14:01", "+10:60"])
def test_invalid_timezone_is_not_guessed(value: str) -> None:
    assert vision.parse_offset_anchor(vision.OcrText(value, 99)) is None


def test_explicit_negative_timezone_is_preserved() -> None:
    zone = vision.parse_offset_anchor(vision.OcrText("-03:30", 99))
    assert zone is not None
    assert zone.utcoffset(None) == timedelta(hours=-3, minutes=-30)
    assert vision.parse_date_anchor(vision.OcrText("2000-01-01", 99)) == date(2000, 1, 1)


@pytest.mark.parametrize("failure", ["timeout", "missing", "exit", "large"])
def test_local_process_failures_are_bounded_and_sanitised(
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    def fake_run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        assert argv == ["synthetic-ocr"]
        assert kwargs["input"] == b"invented pixels"
        assert isinstance(kwargs["timeout"], float)
        if failure == "timeout":
            raise subprocess.TimeoutExpired(argv, 3)
        if failure == "missing":
            raise OSError("private executable path must not be exposed")
        return subprocess.CompletedProcess(
            argv,
            1 if failure == "exit" else 0,
            stdout=b"x" * (vision.MAX_OCR_BYTES + 1) if failure == "large" else b"",
            stderr=b"private local path must not be exposed",
        )

    monkeypatch.setattr(vision.subprocess, "run", fake_run)
    error = ChartExtractionError if failure == "timeout" else CapabilityUnavailableError
    with pytest.raises(error, match=r"local (OCR process budget|Tesseract)") as caught:
        vision.run_local_ocr(["synthetic-ocr"], b"invented pixels", time.monotonic() + 10)
    assert "private" not in str(caught.value)


def test_whole_page_budget_does_not_restart_per_field() -> None:
    with pytest.raises(ChartExtractionError, match="whole-page extraction budget exceeded"):
        vision.remaining_budget(time.monotonic() - 1)


def test_crop_encoding_failure_is_controlled(
    invented_chart: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    image, _ = vision.load_bounded_png(invented_chart)

    def cannot_encode(_suffix: str, _image: Image) -> tuple[bool, Image]:
        return False, np.zeros(0, dtype=np.uint8)

    monkeypatch.setattr(vision.cv2, "imencode", cannot_encode)
    with pytest.raises(ChartExtractionError, match="crop encoding failed"):
        vision.read_text_crop(image, TITLE_REGION, "unused", time.monotonic() + 10)


def test_missing_source_fingerprint_blocks_receipt(monkeypatch: pytest.MonkeyPatch) -> None:
    def cannot_read(_path: Path) -> bytes:
        raise OSError("source unavailable")

    monkeypatch.setattr(Path, "read_bytes", cannot_read)
    with pytest.raises(CapabilityUnavailableError, match="source fingerprints are unavailable"):
        vision.extractor_fingerprints()


def test_generator_refuses_unknown_scenarios(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown synthetic chart variant"):
        generate_chart(tmp_path / "unused.png", variant="real-patient")
