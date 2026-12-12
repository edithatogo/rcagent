"""Synthetic image provenance, real local OCR and hostile image/TSV boundaries."""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import pytest
from PIL import Image

from adapters.blood_gas_evidence import imaging
from adapters.blood_gas_evidence.imaging import (
    ImageExtraction,
    OCRLine,
    extract_image,
    parse_tsv,
    preprocess_image,
)
from tests.fixtures.synthetic_blood_gas import corrupt_ph, render_slip

HEADER = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"


def _word(
    text: str = "pH",
    *,
    confidence: str = "93.5",
    left: int = 10,
    top: int = 10,
    width: int = 20,
    height: int = 15,
    line: int = 1,
) -> str:
    return f"5\t1\t1\t1\t{line}\t1\t{left}\t{top}\t{width}\t{height}\t{confidence}\t{text}\n"


def _extraction() -> ImageExtraction:
    text = "pH 7.18"
    return ImageExtraction(
        "0" * 64,
        "1" * 64,
        sha256(text.encode()).hexdigest(),
        (OCRLine(text, 95, (10, 10, 70, 30)),),
        100,
        60,
        0,
        "tesseract 5.synthetic",
    )


def _source(path: Path) -> Path:
    Image.new("L", (100, 60), 255).save(path)
    return path


def test_tsv_preserves_words_confidence_and_processed_coordinates() -> None:
    text = HEADER + _word() + _word("7.18", confidence="82.25", left=40, width=35)
    lines = parse_tsv(text, width=100, height=60)
    assert lines == (OCRLine("pH 7.18", 82.25, (10, 10, 75, 25)),)


def test_tsv_does_not_correct_case_or_ocr_digit_like_characters() -> None:
    lines = parse_tsv(HEADER + _word("PH") + _word("7.l8", left=40), width=100, height=60)
    assert lines[0].text == "PH 7.l8"


@pytest.mark.parametrize("confidence", ["nan", "inf", "-1", "100.01", "not-a-number"])
def test_tsv_rejects_invalid_confidence(confidence: str) -> None:
    with pytest.raises(ValueError, match="invalid word data"):
        parse_tsv(HEADER + _word(confidence=confidence), width=100, height=60)


@pytest.mark.parametrize(
    ("field", "value"), [("left", -1), ("top", -1), ("width", 0), ("height", 0)]
)
def test_tsv_rejects_nonpositive_rectangles(field: str, value: int) -> None:
    options = {"left": 10, "top": 10, "width": 20, "height": 15}
    options[field] = value
    with pytest.raises(ValueError, match="invalid word data"):
        parse_tsv(
            HEADER
            + _word(
                left=options["left"],
                top=options["top"],
                width=options["width"],
                height=options["height"],
            ),
            width=100,
            height=60,
        )


def test_tsv_rejects_coordinates_outside_image() -> None:
    with pytest.raises(ValueError, match="bounding box exceeds processed image"):
        parse_tsv(HEADER + _word(left=95), width=100, height=60)


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("not TSV", "header is unsupported"),
        (HEADER, "no usable text"),
        (HEADER + "5\t1\n", "rows are malformed"),
        (HEADER + _word().replace("5\t1", "9\t1", 1), "invalid word data"),
        (HEADER + _word().replace("5\t1", "5\t2", 1), "invalid word data"),
        (HEADER + _word(line=0), "invalid word data"),
    ],
)
def test_tsv_requires_supported_word_table(text: str, reason: str) -> None:
    with pytest.raises(ValueError, match=reason):
        parse_tsv(text, width=100, height=60)


def test_tsv_ignores_structural_rows_but_preserves_line_order() -> None:
    structural = "1\t1\t0\t0\t0\t0\t0\t0\t100\t60\t-1\t\n"
    text = HEADER + structural + _word("second", line=2) + _word("first", line=1)
    assert [line.text for line in parse_tsv(text, width=100, height=60)] == ["second", "first"]


@pytest.mark.parametrize("kind", ["bytes", "rows", "words", "lines"])
def test_tsv_enforces_work_limits(kind: str) -> None:
    if kind == "bytes":
        text = "x" * (imaging.MAX_TSV_BYTES + 1)
        reason = "exceeds 2 MiB"
    elif kind == "rows":
        structural = "1\t1\t0\t0\t0\t0\t0\t0\t100\t60\t-1\t\n"
        text = HEADER + structural * 4097
        reason = "rows are malformed or exceed"
    elif kind == "words":
        text = HEADER + _word() * 1025
        reason = "words or lines exceed"
    else:
        text = HEADER + "".join(_word(line=number) for number in range(1, 66))
        reason = "words or lines exceed"
    with pytest.raises(ValueError, match=reason):
        parse_tsv(text, width=100, height=60)


@pytest.mark.parametrize("score", [math.nan, math.inf, -0.1, 100.1, True])
def test_line_rejects_invalid_score(score: float) -> None:
    with pytest.raises(ValueError, match="confidence must be finite"):
        OCRLine("pH 7.18", score, (0, 0, 20, 20))


@pytest.mark.parametrize("text", ["", "x" * 2049, "pH\n7.18", "pH\r7.18", "pH\x007.18"])
def test_line_rejects_unsafe_text(text: str) -> None:
    with pytest.raises(ValueError, match="OCR line text"):
        OCRLine(text, 95, (0, 0, 20, 20))


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("source_sha256", "wrong", "requires lowercase SHA-256"),
        ("tsv_sha256", "wrong", "TSV digest"),
        ("width", 0, "image dimensions"),
        ("source_width", 12, "image dimensions"),
        ("lines", (), "nonempty OCR lines"),
        ("lines", ("pH 7.18",), "must be OCRLine"),
        ("lines", (OCRLine("pH 7.18", 95, (0, 0, 101, 20)),), "exceeds processed image"),
        ("transcript_sha256", "0" * 64, "digest does not match"),
        ("rotation_degrees", math.nan, "rotation must be finite"),
        ("rotation_degrees", 4.5, "rotation must be finite"),
        ("engine_version", "", "engine version is missing"),
        ("simulation", "unknown", "simulation is unsupported"),
        ("simulation", "ph_digit_corruption", "distinct original transcript digest"),
        ("parent_transcript_sha256", "2" * 64, "must not declare a parent transcript"),
    ],
)
def test_extraction_rejects_tampering(field: str, value: object, reason: str) -> None:
    with pytest.raises(ValueError, match=reason):
        replace(_extraction(), **{field: value})


def test_blank_preprocessing_does_not_invent_text_or_rotation() -> None:
    original = Image.new("L", (100, 60), 240)
    before = original.tobytes()
    processed, angle = preprocess_image(original)
    assert angle == 0
    assert processed.mode == "1"
    assert processed.getextrema() == (255, 255)
    assert original.tobytes() == before


def test_synthetic_fading_deskew_and_reproducibility(tmp_path: Path) -> None:
    first = render_slip(tmp_path / "first.png")
    second = render_slip(tmp_path / "second.png")
    assert first.read_bytes() == second.read_bytes()
    with Image.open(first) as source:
        processed, correction = preprocess_image(source)
        assert abs(correction + 2) <= 0.5
        darkest = source.getextrema()[0]
        assert isinstance(darkest, (int, float))
        assert darkest > 0
        assert processed.getextrema() == (0, 255)


def test_synthetic_clock_is_separate_from_ph_corruption(tmp_path: Path) -> None:
    normal = render_slip(tmp_path / "normal.png")
    injected = render_slip(tmp_path / "injected.png", scenario="ocr_digit_corruption")
    clock = render_slip(tmp_path / "clock.png", scenario="uncalibrated_clock")
    assert normal.read_bytes() == injected.read_bytes()
    assert normal.read_bytes() != clock.read_bytes()
    extraction = _extraction()
    corrupted = corrupt_ph(extraction)
    assert corrupted.lines[0].text == "pH 7.48"
    assert corrupted.source_sha256 == extraction.source_sha256
    assert corrupted.processed_sha256 == extraction.processed_sha256
    assert corrupted.transcript_sha256 != extraction.transcript_sha256
    assert corrupted.engine_version == extraction.engine_version
    assert corrupted.simulation == "ph_digit_corruption"
    assert corrupted.parent_transcript_sha256 == extraction.transcript_sha256
    with pytest.raises(ValueError, match=r"exactly one observed pH 7\.18"):
        corrupt_ph(corrupted)


def test_generator_rejects_unknown_scenario_and_bad_rotation(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unsupported synthetic"):
        render_slip(tmp_path / "bad.png", scenario="real-patient")
    with pytest.raises(ValueError, match="synthetic skew must be finite"):
        render_slip(tmp_path / "bad.png", skew_degrees=math.inf)
    assert render_slip(tmp_path / "sharp.png", fade=False, skew_degrees=0).is_file()


def test_image_bytes_and_dimensions_are_bounded_before_ocr(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "oversized.png"
    path.write_bytes(b"x" * 101)
    monkeypatch.setattr(imaging, "MAX_SOURCE_BYTES", 100)
    with pytest.raises(ValueError, match="empty or exceeds 8 MiB"):
        extract_image(path)
    Image.new("L", (4097, 1)).save(path)
    monkeypatch.setattr(imaging, "MAX_SOURCE_BYTES", 8 * 1024 * 1024)
    with pytest.raises(ValueError, match="image dimensions exceed"):
        extract_image(path)


def test_multiple_frames_and_unsupported_formats_are_rejected(tmp_path: Path) -> None:
    frame = Image.new("L", (100, 60))
    path = tmp_path / "multi.tiff"
    frame.save(path, save_all=True, append_images=[Image.new("L", (100, 60), 255)])
    with pytest.raises(ValueError, match="multiple image frames"):
        extract_image(path)
    frame.save(tmp_path / "unsupported.gif")
    with pytest.raises(ValueError, match="source must be PNG"):
        extract_image(tmp_path / "unsupported.gif")


def test_missing_local_engine_fails_without_network_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def absent(_name: str) -> None:
        return None

    monkeypatch.setattr(imaging.shutil, "which", absent)
    with pytest.raises(ValueError, match="local Tesseract is not installed"):
        extract_image(_source(tmp_path / "source.png"))


@pytest.mark.parametrize(
    ("failure", "line_ending"),
    [
        ("old_engine", "\n"),
        ("missing_tsv", "\n"),
        ("raced_directory", "\n"),
        ("", "\n"),
        ("", "\r\n"),
    ],
)
def test_engine_contract_and_hashes_with_controlled_process_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
    line_ending: str,
) -> None:
    def available(_name: str) -> str:
        return "synthetic-tesseract"

    monkeypatch.setattr(imaging.shutil, "which", available)
    raw_tsv = (HEADER + _word() + _word("7.18", left=40)).replace("\n", line_ending)
    retained = tmp_path / "evidence"

    def fake_process(
        command: list[str],
        *,
        stdout: Path,
        stderr: Path,
        output: Path | None = None,
        timeout_seconds: float = 30,
    ) -> None:
        del stderr, timeout_seconds
        if command[1] == "--version":
            stdout.write_text(
                "tesseract 4.synthetic" if failure == "old_engine" else "tesseract 5.synthetic"
            )
        elif output is not None and failure != "missing_tsv":
            output.write_bytes(raw_tsv.encode("utf-8"))
            if failure == "raced_directory":
                retained.mkdir()
                (retained / "processed.png").write_bytes(b"pre-existing evidence")

    monkeypatch.setattr(imaging, "run_ocr_process", fake_process)
    path = _source(tmp_path / "source.png")
    if failure:
        with pytest.raises(
            ValueError,
            match=r"requires a local Tesseract 5|did not produce TSV|must be a fresh path",
        ):
            extract_image(path, evidence_directory=retained)
        if failure == "raced_directory":
            assert (retained / "processed.png").read_bytes() == b"pre-existing evidence"
            assert not (retained / "ocr.tsv").exists()
        else:
            assert not retained.exists()
        return
    result = extract_image(path, evidence_directory=retained)
    assert result.source_sha256 == sha256(path.read_bytes()).hexdigest()
    assert result.tsv_sha256 == sha256(raw_tsv.encode()).hexdigest()
    assert result.transcript_sha256 == sha256(b"pH 7.18").hexdigest()
    assert (result.source_width, result.source_height) == (100, 60)
    assert sorted(item.name for item in retained.iterdir()) == ["ocr.tsv", "processed.png"]
    assert (retained / "ocr.tsv").read_bytes() == raw_tsv.encode("utf-8")
    assert sha256((retained / "processed.png").read_bytes()).hexdigest() == result.processed_sha256
    with Image.open(retained / "processed.png") as inspected:
        assert inspected.size == (result.width, result.height)
    assert (
        parse_tsv(
            (retained / "ocr.tsv").read_text(encoding="utf-8"),
            width=result.width,
            height=result.height,
        )
        == result.lines
    )


@pytest.mark.parametrize("existing_kind", ["directory", "file"])
def test_evidence_retention_never_overwrites_an_existing_path(
    tmp_path: Path,
    existing_kind: str,
) -> None:
    retained = tmp_path / "evidence"
    if existing_kind == "directory":
        retained.mkdir()
        canary = retained / "processed.png"
    else:
        canary = retained
    canary.write_bytes(b"retain existing evidence")
    # Even a missing source cannot delay the output-collision check until OCR.
    with pytest.raises(ValueError, match="must be a fresh path"):
        extract_image(tmp_path / "absent.png", evidence_directory=retained)
    assert canary.read_bytes() == b"retain existing evidence"


@pytest.mark.skipif(
    shutil.which("tesseract") is None, reason="optional local Tesseract is unavailable"
)
def test_real_local_ocr_reads_faded_skewed_synthetic_triplet(tmp_path: Path) -> None:
    path = render_slip(tmp_path / "faded.png")
    original = path.read_bytes()
    extraction = extract_image(path)
    transcript = "\n".join(line.text for line in extraction.lines)
    assert "ph 7.18" in transcript.lower()
    assert "pCO2 40 mmHg" in transcript
    assert "HCO3 actual 14.9 mmol/L" in transcript
    assert extraction.source_sha256 == sha256(original).hexdigest()
    assert extraction.transcript_sha256 == sha256(transcript.encode()).hexdigest()
    assert path.read_bytes() == original
    assert extraction.engine_version.startswith("tesseract 5.")
    assert extraction.rotation_degrees == -2
    assert len(extraction.tsv_sha256) == 64
    # Deliberate injection follows actual recognition and keeps source identity.
    corrupted = corrupt_ph(extraction)
    assert any("7.48" in line.text for line in corrupted.lines)
    assert corrupted.source_sha256 == extraction.source_sha256


def test_process_exit_during_cleanup_preserves_timeout_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original_kill = subprocess.Popen[bytes].kill
    killed = False

    def exit_before_kill_returns(process: subprocess.Popen[bytes]) -> None:
        nonlocal killed
        original_kill(process)
        killed = True
        raise ProcessLookupError("process exited during cleanup")

    monkeypatch.setattr(subprocess.Popen, "kill", exit_before_kill_returns)
    with pytest.raises(ValueError, match="local OCR process timed out"):
        imaging.run_ocr_process(
            [sys.executable, "-c", "import time; time.sleep(10)"],
            stdout=tmp_path / "stdout",
            stderr=tmp_path / "stderr",
            timeout_seconds=0.03,
        )
    assert killed


@pytest.mark.parametrize("kind", ["exit", "timeout", "output"])
def test_local_process_failure_limits_are_enforced(tmp_path: Path, kind: str) -> None:
    program = {
        "exit": "raise SystemExit(9)",
        "timeout": "import time; time.sleep(1)",
        "output": "print('x' * 70000)",
    }[kind]
    reason = {"exit": "process failed", "timeout": "process timed out", "output": "output exceeds"}[
        kind
    ]
    with pytest.raises(ValueError, match=reason):
        imaging.run_ocr_process(
            [sys.executable, "-c", program],
            stdout=tmp_path / "out.log",
            stderr=tmp_path / "err.log",
            timeout_seconds=0.03 if kind == "timeout" else 5,
        )
