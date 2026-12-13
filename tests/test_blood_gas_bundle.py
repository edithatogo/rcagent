"""Synthetic physical-evidence integrity and bounded-reader regressions."""

from __future__ import annotations

import io
import struct
import warnings
import zlib
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from adapters.blood_gas_evidence import imaging
from adapters.blood_gas_evidence.adapter import build_receipt, validate_receipt
from adapters.blood_gas_evidence.contracts import (
    BloodGasEvidenceReceipt,
    Calibration,
    ClockRole,
    Context,
    Profile,
    TemperatureBasis,
)
from adapters.blood_gas_evidence.evidence import verify_evidence_bundle
from adapters.blood_gas_evidence.imaging import (
    MAX_SOURCE_BYTES,
    MAX_TSV_BYTES,
    ImageExtraction,
    extract_image,
    parse_tsv,
    preprocess_image,
)
from tests.fixtures.synthetic_blood_gas import corrupt_ph

HEADER = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"


def _oversized_png_header(pixels: int = 200_000_000) -> bytes:
    encoded = io.BytesIO()
    Image.new("L", (1, 1), 255).save(encoded, format="PNG")
    raw = bytearray(encoded.getvalue())
    raw[16:24] = struct.pack(">II", pixels, 1)
    raw[29:33] = struct.pack(">I", zlib.crc32(raw[12:29]) & 0xFFFFFFFF)
    return bytes(raw)


def test_tsv_oversized_cell_is_a_bounded_input_error() -> None:
    row = "5\t1\t1\t1\t1\t1\t10\t10\t20\t15\t95\t" + "x" * 131_073 + "\n"
    with pytest.raises(ValueError, match="OCR TSV fields"):
        parse_tsv(HEADER + row, width=100, height=60)


@pytest.mark.parametrize("pixels", [100_000_000, 200_000_000])
def test_oversized_image_header_is_a_bounded_input_error(tmp_path: Path, pixels: int) -> None:
    source = tmp_path / "oversized-header.png"
    source.write_bytes(_oversized_png_header(pixels))
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with pytest.raises(ValueError, match="image dimensions exceed"):
            extract_image(source)


@dataclass(frozen=True)
class Bundle:
    receipt: BloodGasEvidenceReceipt
    extraction: ImageExtraction
    source: Path
    directory: Path


def _bundle(root: Path, line_ending: str = "\n") -> Bundle:
    source = root / "source.png"
    image = Image.new("L", (220, 120), 240)
    ImageDraw.Draw(image).rectangle((10, 10, 90, 20), fill=30)
    image.save(source, format="PNG")
    processed, angle = preprocess_image(image)
    directory = root / "evidence"
    directory.mkdir()
    processed_path = directory / "processed.png"
    processed.save(processed_path, format="PNG", compress_level=0, dpi=(300, 300))
    words = (
        ("pH", "7.18"),
        ("pCO2", "40", "mmHg"),
        ("HCO3", "actual", "14.9", "mmol/L"),
        ("Specimen:", "Arterial"),
        ("Timestamp:", "2026-01-15T09:00:00+10:00"),
    )
    # This controlled OCR table deliberately does not prove recognition of
    # the authored source pixels. Physical consistency cannot establish that.
    rows = [HEADER]
    for line, values in enumerate(words, start=1):
        for word, text in enumerate(values, start=1):
            left, top = 10 + (word - 1) * 40, 10 + (line - 1) * 20
            rows.append(f"5\t1\t1\t1\t{line}\t{word}\t{left}\t{top}\t35\t14\t98.0\t{text}\n")
    tsv_bytes = "".join(rows).replace("\n", line_ending).encode("utf-8")
    (directory / "ocr.tsv").write_bytes(tsv_bytes)
    lines = parse_tsv(tsv_bytes.decode("utf-8"), width=processed.width, height=processed.height)
    extraction = ImageExtraction(
        sha256(source.read_bytes()).hexdigest(),
        sha256(processed_path.read_bytes()).hexdigest(),
        sha256("\n".join(line.text for line in lines).encode("utf-8")).hexdigest(),
        lines,
        processed.width,
        processed.height,
        angle,
        "tesseract 5.synthetic; controlled test output",
        image.width,
        image.height,
        sha256(tsv_bytes).hexdigest(),
    )
    context = Context(
        source_locator="synthetic:bundle-source",
        note_timestamp="2026-01-15T09:00:00+10:00",
        note_source_ref="synthetic:bundle-note",
        profile=Profile.ISTAT,
        temperature_basis=TemperatureBasis.STANDARD,
        calibration=Calibration.VERIFIED,
        calibration_ref="synthetic:bundle-calibration",
        clock_role=ClockRole.ANALYSIS,
    )
    return Bundle(build_receipt(extraction, context), extraction, source, directory)


def create_bundle(root: Path, line_ending: str = "\n") -> Bundle:
    """Share controlled physical artifacts without asserting OCR recognition truth."""
    return _bundle(root, line_ending)


def _receipt(bundle: Bundle, extraction: ImageExtraction) -> BloodGasEvidenceReceipt:
    return build_receipt(extraction, Context.from_dict(bundle.receipt["context"]))


def _verify(
    bundle: Bundle, receipt: BloodGasEvidenceReceipt | None = None
) -> BloodGasEvidenceReceipt:
    return verify_evidence_bundle(
        bundle.receipt if receipt is None else receipt,
        source_path=bundle.source,
        evidence_directory=bundle.directory,
        expected_source_sha256=bundle.extraction.source_sha256,
    )


@pytest.mark.parametrize("line_ending", ["\n", "\r\n"])
def test_bundle_verifies_exact_files_without_promoting_values(
    tmp_path: Path, line_ending: str
) -> None:
    bundle = _bundle(tmp_path, line_ending)
    before = {path: path.read_bytes() for path in (bundle.source, *bundle.directory.iterdir())}
    verified = _verify(bundle)
    assert verified == bundle.receipt
    assert verified["confidence"] == "unverified"
    assert verified["review_required"] is True
    assert verified["interpretation_allowed"] is False
    assert verified["timeline"]["admitted_values"] == {}
    assert {path: path.read_bytes() for path in before} == before


def test_bundle_rejects_receipt_and_external_identity_before_reading_files(tmp_path: Path) -> None:
    bundle = _bundle(tmp_path)
    with pytest.raises(ValueError, match="independently retained image digest"):
        verify_evidence_bundle(
            bundle.receipt,
            source_path=tmp_path / "absent.png",
            evidence_directory=tmp_path / "absent",
            expected_source_sha256="f" * 64,
        )
    invalid = dict(bundle.receipt)
    invalid["data_class"] = "private-clinical-data"
    with pytest.raises(ValueError, match="schema violation"):
        verify_evidence_bundle(
            invalid, source_path=tmp_path / "absent.png", evidence_directory=tmp_path / "absent"
        )


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("preprocessing_version", "unsupported", "unsupported preprocessing"),
        ("ocr_configuration", "unsupported", "unsupported OCR configuration"),
        ("tsv_sha256", "", "requires a retained TSV digest"),
    ],
)
def test_bundle_rejects_unsupported_or_missing_provenance(
    tmp_path: Path, field: str, value: str, reason: str
) -> None:
    bundle = _bundle(tmp_path)
    receipt = _receipt(bundle, replace(bundle.extraction, **{field: value}))
    assert validate_receipt(receipt) == receipt
    with pytest.raises(ValueError, match=reason):
        _verify(bundle, receipt)


@pytest.mark.parametrize("target", ["source", "processed.png", "ocr.tsv"])
@pytest.mark.parametrize("kind", ["missing", "directory"])
def test_bundle_requires_all_regular_files(tmp_path: Path, target: str, kind: str) -> None:
    bundle = _bundle(tmp_path)
    path = bundle.source if target == "source" else bundle.directory / target
    path.unlink()
    if kind == "directory":
        path.mkdir()
    with pytest.raises(ValueError, match="must be an existing regular file"):
        _verify(bundle)


@pytest.mark.parametrize("kind", ["missing", "file"])
def test_bundle_requires_an_evidence_directory(tmp_path: Path, kind: str) -> None:
    bundle = _bundle(tmp_path)
    for path in bundle.directory.iterdir():
        path.unlink()
    bundle.directory.rmdir()
    if kind == "file":
        bundle.directory.write_bytes(b"synthetic regular file")
    with pytest.raises(ValueError, match="evidence directory must be an existing directory"):
        _verify(bundle)


@pytest.mark.parametrize("target", ["source", "processed.png", "ocr.tsv"])
@pytest.mark.parametrize("kind", ["empty", "oversized"])
def test_bundle_file_reads_have_byte_limits(tmp_path: Path, target: str, kind: str) -> None:
    bundle = _bundle(tmp_path)
    path = bundle.source if target == "source" else bundle.directory / target
    limit = MAX_TSV_BYTES if target == "ocr.tsv" else MAX_SOURCE_BYTES
    path.write_bytes(b"" if kind == "empty" else b"x" * (limit + 1))
    with pytest.raises(ValueError, match="empty or exceeds"):
        _verify(bundle)


@pytest.mark.parametrize("target", ["source", "processed.png", "ocr.tsv"])
def test_bundle_rejects_changed_file_bytes(tmp_path: Path, target: str) -> None:
    bundle = _bundle(tmp_path)
    path = bundle.source if target == "source" else bundle.directory / target
    # A valid PNG with an appended suffix still decodes to identical pixels.
    path.write_bytes(path.read_bytes() + b"changed bytes")
    assert validate_receipt(bundle.receipt) == bundle.receipt
    with pytest.raises(ValueError, match="bytes differ from the recorded digest"):
        _verify(bundle)


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("source_width", 221, "source image dimensions"),
        ("source_height", 121, "source image dimensions"),
        ("width", 300, "processed dimensions"),
        ("height", 300, "processed dimensions"),
        ("rotation_degrees", 0.25, "deskew angle"),
    ],
)
def test_bundle_rejects_false_geometry_after_semantic_replay(
    tmp_path: Path, field: str, value: float, reason: str
) -> None:
    bundle = _bundle(tmp_path)
    receipt = _receipt(bundle, replace(bundle.extraction, **{field: value}))
    assert validate_receipt(receipt) == receipt
    with pytest.raises(ValueError, match=reason):
        _verify(bundle, receipt)


def test_bundle_accepts_recorded_png_encoding_changes_with_identical_pixels(tmp_path: Path) -> None:
    bundle = _bundle(tmp_path)
    path = bundle.directory / "processed.png"
    original = path.read_bytes()
    with Image.open(path) as opened:
        image = opened.copy()
    image.save(path, format="PNG", compress_level=9)
    assert path.read_bytes() != original
    receipt = _receipt(
        bundle, replace(bundle.extraction, processed_sha256=sha256(path.read_bytes()).hexdigest())
    )
    assert _verify(bundle, receipt) == receipt


@pytest.mark.parametrize(
    ("kind", "reason"),
    [
        ("format", "single-frame PNG"),
        ("frames", "single-frame PNG"),
        ("mode", "mode or dimensions"),
        ("dimensions", "mode or dimensions"),
        ("pixels", "pixels differ"),
        ("transparency", "pixels differ"),
        ("orientation", "display orientation"),
        ("bomb", "dimensions exceed"),
        ("warning", "dimensions exceed"),
    ],
)
def test_rehashed_png_must_still_match_preprocessing(
    tmp_path: Path, kind: str, reason: str
) -> None:
    bundle = _bundle(tmp_path)
    path = bundle.directory / "processed.png"
    with Image.open(path) as opened:
        image = opened.copy()
    if kind == "format":
        image.save(path, format="TIFF")
    elif kind == "frames":
        image.save(
            path,
            format="PNG",
            save_all=True,
            append_images=[Image.new("1", image.size, 0)],
        )
    elif kind == "mode":
        image.convert("L").save(path, format="PNG")
    elif kind == "dimensions":
        Image.new("1", (image.width + 1, image.height), 1).save(path, format="PNG")
    elif kind == "pixels":
        image.putpixel((0, 0), 0 if image.getpixel((0, 0)) else 255)
        image.save(path, format="PNG")
    elif kind == "transparency":
        image.save(path, format="PNG", transparency=0)
    elif kind == "orientation":
        metadata = Image.Exif()
        metadata[274] = 6
        image.save(path, format="PNG", exif=metadata)
    else:
        path.write_bytes(_oversized_png_header(100_000_000 if kind == "warning" else 200_000_000))
    receipt = _receipt(
        bundle, replace(bundle.extraction, processed_sha256=sha256(path.read_bytes()).hexdigest())
    )
    assert validate_receipt(receipt) == receipt
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with pytest.raises(ValueError, match=reason):
            _verify(bundle, receipt)


@pytest.mark.parametrize("kind", ["text", "confidence", "bbox", "order", "encoding"])
def test_rehashed_tsv_must_still_match_receipt_lines(tmp_path: Path, kind: str) -> None:
    bundle = _bundle(tmp_path)
    path = bundle.directory / "ocr.tsv"
    text = path.read_text(encoding="utf-8")
    if kind == "text":
        text = text.replace("7.18", "7.48", 1)
    elif kind == "confidence":
        text = text.replace("\t98.0\t", "\t97.0\t", 1)
    elif kind == "bbox":
        text = text.replace("\t10\t10\t35\t14\t", "\t11\t10\t35\t14\t", 1)
    elif kind == "order":
        rows = text.splitlines(keepends=True)
        text = rows[0] + "".join(
            sorted(rows[1:], key=lambda row: int(row.split("\t")[4]), reverse=True)
        )
    path.write_bytes(b"\xff" if kind == "encoding" else text.encode("utf-8"))
    receipt = _receipt(
        bundle, replace(bundle.extraction, tsv_sha256=sha256(path.read_bytes()).hexdigest())
    )
    reason = "codec" if kind == "encoding" else "retained TSV text, order, confidence or boxes"
    with pytest.raises(ValueError, match=reason):
        _verify(bundle, receipt)


def test_declared_ph_injection_checks_parent_and_preserves_withholding(tmp_path: Path) -> None:
    bundle = _bundle(tmp_path)
    injected = _receipt(bundle, corrupt_ph(bundle.extraction))
    assert _verify(bundle, injected) == injected
    assert injected["checks"][0]["status"] == "inconsistent"
    assert injected["confidence"] == "low"
    assert injected["timeline"]["admitted_values"] == {}
    assert injected["source"]["parent_transcript_sha256"] == bundle.extraction.transcript_sha256


@pytest.mark.parametrize("kind", ["undeclared", "wrong_parent", "extra_edit"])
def test_simulation_declaration_cannot_hide_unrelated_edits(tmp_path: Path, kind: str) -> None:
    bundle = _bundle(tmp_path)
    injected = corrupt_ph(bundle.extraction)
    if kind == "undeclared":
        injected = replace(injected, simulation="none", parent_transcript_sha256=None)
    elif kind == "wrong_parent":
        injected = replace(injected, parent_transcript_sha256="f" * 64)
    else:
        lines = tuple(
            replace(line, text=line.text.replace("40 mmHg", "41 mmHg")) for line in injected.lines
        )
        injected = replace(
            injected,
            lines=lines,
            transcript_sha256=sha256("\n".join(line.text for line in lines).encode()).hexdigest(),
        )
    receipt = _receipt(bundle, injected)
    assert validate_receipt(receipt) == receipt
    reason = "parent transcript" if kind == "wrong_parent" else "retained TSV text, order"
    with pytest.raises(ValueError, match=reason):
        _verify(bundle, receipt)


@pytest.mark.parametrize("kind", ["absent", "duplicated"])
def test_simulation_requires_one_eligible_parent_row(tmp_path: Path, kind: str) -> None:
    bundle = _bundle(tmp_path)
    path = bundle.directory / "ocr.tsv"
    text = path.read_text(encoding="utf-8")
    if kind == "absent":
        text = text.replace("7.18", "7.20")
    else:
        text += "5\t1\t1\t1\t6\t1\t10\t110\t100\t10\t98.0\tpH 7.18\n"
    path.write_bytes(text.encode("utf-8"))
    parent_lines = parse_tsv(text, width=bundle.extraction.width, height=bundle.extraction.height)
    injected = replace(
        corrupt_ph(bundle.extraction),
        tsv_sha256=sha256(path.read_bytes()).hexdigest(),
        parent_transcript_sha256=sha256(
            "\n".join(line.text for line in parent_lines).encode()
        ).hexdigest(),
    )
    receipt = _receipt(bundle, injected)
    assert validate_receipt(receipt) == receipt
    with pytest.raises(ValueError, match=r"exactly one parent pH 7\.18 occurrence"):
        _verify(bundle, receipt)


@pytest.mark.parametrize("kind", ["no_words", "malformed", "oversized"])
def test_failed_parsing_retains_only_bounded_original_sidecars(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    source = tmp_path / "source.png"
    with Image.new("L", (100, 60), 255) as image:
        image.save(source, format="PNG")
    original = source.read_bytes()
    directory = tmp_path / "failed-evidence"
    tsv = HEADER.encode("utf-8")
    reason = "no usable text"
    if kind == "malformed":
        tsv, reason = b"not a TSV", "header is unsupported"
    elif kind == "oversized":
        tsv, reason = b"x" * (MAX_TSV_BYTES + 1), "exceeds"
    processed: list[bytes] = []

    def available(_name: str) -> str:
        return "synthetic-tesseract"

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
            stdout.write_text("tesseract 5.synthetic", encoding="utf-8")
        elif output is not None:
            processed.append(Path(command[1]).read_bytes())
            output.write_bytes(tsv)

    monkeypatch.setattr(imaging.shutil, "which", available)
    monkeypatch.setattr(imaging, "run_ocr_process", fake_process)
    with pytest.raises(ValueError, match=reason):
        extract_image(source, evidence_directory=directory)
    assert source.read_bytes() == original
    assert len(processed) == 1
    if kind == "oversized":
        assert not directory.exists()
    else:
        assert (directory / "processed.png").read_bytes() == processed[0]
        assert (directory / "ocr.tsv").read_bytes() == tsv
        assert sorted(path.name for path in directory.iterdir()) == ["ocr.tsv", "processed.png"]
