"""Frozen clock controls, conservation properties and evidence-bound review replay."""

from __future__ import annotations

import json
import os
from copy import deepcopy
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from PIL import Image, ImageDraw

from adapters.blood_gas_evidence.adapter import (
    build_receipt,
    extraction_from_source,
    read_receipt,
    validate_receipt,
)
from adapters.blood_gas_evidence.clock_review import (
    ClockReviewReceipt,
    build_clock_review,
    read_clock_review,
    validate_clock_review,
    verify_clock_review,
)
from adapters.blood_gas_evidence.contracts import (
    BloodGasEvidenceReceipt,
    Context,
    number,
    strict_json_loads,
    validate_shape,
)
from adapters.blood_gas_evidence.imaging import (
    ImageExtraction,
    OCRLine,
    parse_tsv,
    preprocess_image,
)
from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, is_array, require_object

_ROOT = Path(__file__).resolve().parents[1]
_CONTROLS_PATH = _ROOT / "tests/fixtures/blood_gas_clock_review.json"
_CONTROLS = require_object(strict_json_loads(_CONTROLS_PATH.read_bytes()), context="clock controls")
_FROZEN_RUN = _ROOT / "evaluation/blood-gas/thermal-development-v1/run-20261213"
_CANONICAL = "2026-01-15T09:00:00+10:00"
_SPLIT_MONTH = "2026-0 1-15T09:00:00+ 10:00"


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("test control must contain text")
    return value


def _strings(value: object) -> tuple[str, ...]:
    if not is_array(value):
        raise ValueError("test control must contain an array")
    return tuple(_text(item) for item in value)


def _cases() -> list[JsonObject]:
    rows = _CONTROLS["cases"]
    if not is_array(rows):
        raise ValueError("frozen controls require a cases array")
    return [require_object(row, context="clock control") for row in rows]


def _context(overrides: JsonObject | None = None) -> Context:
    values = require_object(_CONTROLS["default_context"], context="default clock context").copy()
    values.update(overrides or {})
    return Context.from_dict(values)


def _parent(
    timestamp_lines: tuple[str, ...] = (f"Analysis time: {_SPLIT_MONTH}",),
    *,
    score: float = 99.0,
    context: Context | None = None,
    extra_lines: tuple[str, ...] = (),
) -> BloodGasEvidenceReceipt:
    # These are authored transcript controls, not an assertion of OCR execution.
    texts = (
        "SYNTHETIC \u2013 authored clock controls",
        "Specimen: Arterial",
        *timestamp_lines,
        "pH 7.18",
        "pCO2 40 mmHg",
        "HCO3 actual 14.9 mmol/L",
        *extra_lines,
    )
    lines = tuple(
        OCRLine(
            text,
            score if 2 <= index < 2 + len(timestamp_lines) else 99.0,
            (10, 20 * index + 1, 990, 20 * index + 19),
        )
        for index, text in enumerate(texts)
    )
    extraction = ImageExtraction(
        "a" * 64,
        "b" * 64,
        sha256("\n".join(texts).encode("utf-8")).hexdigest(),
        lines,
        1000,
        2000,
        0.0,
        "controlled transcript fixture; no OCR execution",
        source_width=1000,
        source_height=2000,
    )
    return build_receipt(extraction, context or _context())


def _rehash(value: JsonObject) -> None:
    body = {key: item for key, item in value.items() if key != "receipt_sha256"}
    value["receipt_sha256"] = sha256(canonical_bytes(body)).hexdigest()


def _object(value: object) -> JsonObject:
    return require_object(value, context="test receipt object")


def test_control_identity_and_decoded_semantics_are_frozen() -> None:
    assert sha256(_CONTROLS_PATH.read_bytes()).hexdigest() == (
        "43c32c9abd743c9dbbe5ec88729e3f4e9ffcd9bcca94f5b3767c1a4ea2294a66"
    )
    assert sha256(canonical_bytes(_CONTROLS)).hexdigest() == (
        "79cbff59b84c6690029e39252f30a3e89fc725284defb13bffb4760212b52fb0"
    )
    assert len(_cases()) == 43


@pytest.mark.parametrize("case", _cases(), ids=[_text(case["case_id"]) for case in _cases()])
def test_independently_frozen_clock_controls(case: JsonObject) -> None:
    context = _context(_object(case["context_overrides"]))
    parent = _parent(
        _strings(case["timestamp_lines"]),
        score=number(case["timestamp_score"], "control timestamp score"),
        context=context,
    )
    before = canonical_bytes(parent)
    receipt = build_clock_review(parent)
    assessment = receipt["assessment"]
    observed: JsonObject = {
        "proposal_status": receipt["normalisation"]["status"],
        "candidate_timestamp": receipt["normalisation"]["candidate_timestamp"],
        "comparison_basis": receipt["comparison_basis"],
        "analyzer_status": assessment["analyzer_clock"]["status"],
        "analyzer_reason": assessment["analyzer_clock"]["reason"],
        "windows": [
            {key: window[key] for key in ("utc_start", "utc_end", "precision")}
            for window in assessment["analyzer_clock"]["windows"]
        ],
        "comparison_status": assessment["status"],
        "delta": assessment["note_minus_analyzer_seconds"],
        "timeline_status": receipt["timeline"]["status"],
        "timeline_windows": [
            {key: window[key] for key in ("utc_start", "utc_end", "precision")}
            for window in receipt["timeline"]["candidate_event_windows"]
        ],
    }
    assert observed == case["expected"]
    assert canonical_bytes(parent) == before
    assert canonical_bytes(receipt["blood_gas"]) == before
    assert validate_clock_review(receipt) == receipt
    assert receipt["timeline"]["admitted_values"] == {}
    assert receipt["timeline"]["recipient_availability"] == "unknown"
    assert receipt["interpretation_allowed"] is False
    assert receipt["review_required"] is True
    assert "printed_timestamp" not in assessment
    assert "normalisations" not in assessment


def test_source_span_and_deletions_are_in_distinct_original_coordinate_systems() -> None:
    body = "2026-0  1-15T09:00:00+ 10:00"
    parent = _parent((f"Timestamp  :\t{body}   ",), score=81.25)
    receipt = build_clock_review(parent)
    extraction = extraction_from_source(parent["source"])
    transcript = "\n".join(line.text for line in extraction.lines)
    span = receipt["normalisation"]["source_span"]
    assert span is not None
    assert span == {
        "line_index": 2,
        "char_start": transcript.index(body),
        "char_end": transcript.index(body) + len(body),
        "bbox": [10, 41, 990, 59],
        "ocr_confidence": 81.25,
    }
    assert transcript[span["char_start"] : span["char_end"]] == body
    assert span["char_start"] != len(transcript[: span["char_start"]].encode("utf-8"))
    assert receipt["normalisation"]["edits"] == [
        {"start": 6, "end": 8, "removed": "  "},
        {"start": 22, "end": 23, "removed": " "},
    ]
    assert receipt["normalisation"]["printed_timestamp"] == body
    assert receipt["normalisation"]["candidate_timestamp"] == _CANONICAL


def test_body_span_uses_suffix_when_timestamp_also_occurs_in_label() -> None:
    receipt = build_clock_review(_parent(("Timestamp: Timestamp",)))
    span = receipt["normalisation"]["source_span"]
    assert span is not None
    extraction = extraction_from_source(receipt["blood_gas"]["source"])
    start = sum(len(line.text) + 1 for line in extraction.lines[:2])
    assert span["char_start"] == start + len("Timestamp: ")
    assert span["char_end"] == start + len("Timestamp: Timestamp")
    assert receipt["normalisation"]["status"] == "not_applicable"


@pytest.mark.parametrize(
    ("lines", "expected_count"),
    [
        ((), 0),
        ((f"Analysts time: {_SPLIT_MONTH}",), 0),
        ((f"Timestamp: {_SPLIT_MONTH}", f"Timestamp: {_SPLIT_MONTH}"), 2),
        ((f"Analysis time: {_SPLIT_MONTH}", f"Print time: {_CANONICAL}"), 2),
    ],
)
def test_missing_or_duplicate_rows_never_select_a_source_span(
    lines: tuple[str, ...], expected_count: int
) -> None:
    parent = _parent(lines)
    receipt = build_clock_review(parent)
    normalisation = receipt["normalisation"]
    assert normalisation["timestamp_line_count"] == expected_count
    assert normalisation["status"] == "unavailable"
    assert normalisation["source_span"] is None
    assert normalisation["printed_timestamp"] is None
    assert normalisation["candidate_timestamp"] is None
    assert normalisation["edits"] == []
    assert receipt["timeline"] == parent["timeline"]


@settings(max_examples=40)
@given(
    spaces=st.lists(st.integers(min_value=0, max_value=3), min_size=24, max_size=24),
    score=st.floats(min_value=0, max_value=100, allow_nan=False, allow_infinity=False),
)
def test_ascii_deletion_conserves_characters_and_confidence_gates(
    spaces: list[int], score: float
) -> None:
    printed = (
        "".join(
            character + " " * count
            for character, count in zip(_CANONICAL[:-1], spaces, strict=True)
        )
        + _CANONICAL[-1]
    )
    parent = _parent((f"Analysis time: {printed}",), score=score)
    receipt = build_clock_review(parent)
    normalisation = receipt["normalisation"]
    assert normalisation["candidate_timestamp"] == _CANONICAL
    assert normalisation["status"] == ("proposed" if any(spaces) else "unchanged")
    cursor = 0
    retained: list[str] = []
    for edit in normalisation["edits"]:
        assert cursor <= edit["start"] < edit["end"] <= len(printed)
        assert printed[edit["start"] : edit["end"]] == edit["removed"]
        assert set(edit["removed"]) == {" "}
        retained.append(printed[cursor : edit["start"]])
        cursor = edit["end"]
    retained.append(printed[cursor:])
    assert "".join(retained) == _CANONICAL
    assert normalisation["source_span"] is not None
    assert normalisation["source_span"]["ocr_confidence"] == score
    assert receipt["assessment"]["status"] == (
        "within_threshold" if score >= 80 else "not_assessable"
    )
    assert receipt["timeline"]["status"] == ("candidate_bound" if score >= 80 else "withheld")
    assert receipt["timeline"]["admitted_values"] == {}


@pytest.mark.parametrize(
    "body",
    [
        "\uff12\uff10\uff12\uff16-01-15T09:00:00+10:00",
        "2026-\u06601-15T09:00:00+10:00",
        "2026-01-15t09:00:00+10:00",
        "2026-01-15T09:00:00z",
        "2026-01-15T09:00:00\u221210:00",
        "2026-01-15T09:00:00+\t10:00",
        "2026-01-15T09:00:00+\u00a010:00",
        "2026-01-15T09:00:00Z trailing",
        "2026-01-15T09:00:00Z to 2026-01-15T10:00:00Z",
        "2026-01-15T09:00:00Z or 2026-01-15T10:00:00Z",
    ],
)
def test_outside_profile_retains_the_exact_legacy_assessment(body: str) -> None:
    parent = _parent((f"Analysis time: {body}",))
    receipt = build_clock_review(parent)
    assert receipt["normalisation"]["status"] == "not_applicable"
    assert receipt["normalisation"]["candidate_timestamp"] is None
    assert receipt["normalisation"]["edits"] == []
    assert receipt["comparison_basis"] == "original_receipt"
    assert receipt["assessment"] == {
        key: item
        for key, item in parent["clock_alert"].items()
        if key not in {"printed_timestamp", "normalisations"}
    }
    assert receipt["timeline"] == parent["timeline"]


@pytest.mark.parametrize("body", ["0001-0 1-01T00:00:00+14:00", "9999-1 2-31T23:59:59-14:00"])
def test_lexical_proposals_cannot_escape_utc_calendar_bounds(body: str) -> None:
    receipt = build_clock_review(_parent((f"Analysis time: {body}",)))
    assert receipt["normalisation"]["status"] == "proposed"
    assert receipt["assessment"]["analyzer_clock"]["status"] == "invalid"
    assert receipt["assessment"]["analyzer_clock"]["reason"] == "utc_out_of_range"
    assert receipt["timeline"]["status"] == "withheld"


def test_other_slip_ambiguity_survives_a_unique_timestamp_proposal() -> None:
    parent = _parent(extra_lines=("Specimen: Venous",))
    assert "possible_multiple_slips" in parent["extraction_issues"]
    receipt = build_clock_review(parent)
    assert receipt["normalisation"]["status"] == "proposed"
    assert receipt["normalisation"]["timestamp_line_count"] == 1
    assert receipt["assessment"]["status"] == "within_threshold"
    assert receipt["timeline"]["status"] == "withheld"
    assert "ambiguous_slip_boundary" in receipt["timeline"]["reasons"]
    assert receipt["blood_gas"]["observations"] == parent["observations"]


@pytest.mark.parametrize("canonical", [True, False])
def test_parent_derived_fields_and_caller_objects_do_not_share_mutable_storage(
    canonical: bool,
) -> None:
    parent = _parent((f"Analysis time: {_CANONICAL if canonical else _SPLIT_MONTH}",))
    original = canonical_bytes(parent)
    receipt = build_clock_review(parent)
    receipt["assessment"]["note_clock"]["windows"][0]["utc_start"] = "synthetic changed view"
    receipt["assessment"]["analyzer_clock"]["windows"].clear()
    receipt["timeline"]["candidate_event_windows"].clear()
    assert canonical_bytes(receipt["blood_gas"]) == original
    assert canonical_bytes(parent) == original
    receipt["blood_gas"]["observations"][0]["reasons"].append("synthetic caller edit")
    assert canonical_bytes(parent) == original


@pytest.mark.parametrize(
    "case_name", sorted(path.parent.name for path in _FROZEN_RUN.glob("*/receipt.json"))
)
def test_all_completed_frozen_parents_replay_unchanged(case_name: str) -> None:
    path = _FROZEN_RUN / case_name / "receipt.json"
    before = path.read_bytes()
    parent = read_receipt(path)
    receipt = build_clock_review(parent)
    assert validate_receipt(receipt["blood_gas"]) == parent
    assert canonical_bytes(receipt["blood_gas"]) == canonical_bytes(parent)
    assert path.read_bytes() == before
    assert receipt["blood_gas"]["observations"] == parent["observations"]
    assert receipt["blood_gas"]["checks"] == parent["checks"]
    assert receipt["blood_gas"]["confidence"] == parent["confidence"]
    if parent["clock_alert"]["printed_timestamp"] == _SPLIT_MONTH:
        assert receipt["normalisation"]["status"] == "proposed"
        assert receipt["assessment"]["analyzer_clock"]["status"] == "resolved"
        assert receipt["assessment"]["status"] == "not_assessable"
        assert receipt["timeline"]["status"] == "withheld"
        span = receipt["normalisation"]["source_span"]
        assert span is not None
        assert span["ocr_confidence"] < 80
    assert receipt["timeline"]["admitted_values"] == {}


@pytest.mark.parametrize(
    ("section", "field", "replacement"),
    [
        ("normalisation", "candidate_timestamp", "2026-01-15T10:00:00+10:00"),
        ("normalisation", "printed_timestamp", "2026-0 1-15T10:00:00+ 10:00"),
        ("normalisation", "timestamp_line_count", 2),
        ("normalisation", "status", "not_applicable"),
        ("normalisation", "source_span", None),
        ("normalisation", "edits", []),
        ("normalisation", "reasons", []),
        ("assessment", "threshold_seconds", 86400.0),
        ("assessment", "clock_role", "collection"),
        ("assessment", "calibration", "unknown"),
        ("assessment", "note_timestamp", "2026-01-15T09:02:00+10:00"),
        ("assessment", "interpreted_timestamp", "2026-01-15T10:00:00+10:00"),
        ("assessment", "note_minus_analyzer_seconds", [0.0, 0.0]),
        ("timeline", "observation_ids", []),
        ("timeline", "reasons", []),
    ],
)
def test_rehashed_changes_to_policy_or_trace_are_rejected(
    section: str, field: str, replacement: object
) -> None:
    value = _object(deepcopy(build_clock_review(_parent())))
    _object(value[section])[field] = replacement
    _rehash(value)
    with pytest.raises(ValueError, match="clock review differs from deterministic source replay"):
        validate_clock_review(value)


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("line_index", 0),
        ("char_start", 1),
        ("char_end", 1),
        ("bbox", [10, 20, 900, 40]),
        ("ocr_confidence", 100.0),
    ],
)
def test_rehashed_source_span_forgery_is_rejected(field: str, replacement: object) -> None:
    value = _object(deepcopy(build_clock_review(_parent())))
    normalisation = _object(value["normalisation"])
    _object(normalisation["source_span"])[field] = replacement
    _rehash(value)
    with pytest.raises(ValueError, match="clock review differs from deterministic source replay"):
        validate_clock_review(value)


@pytest.mark.parametrize(
    "edits",
    [
        [{"start": 7, "end": 8, "removed": " "}, {"start": 20, "end": 21, "removed": " "}],
        [{"start": 20, "end": 21, "removed": " "}, {"start": 6, "end": 7, "removed": " "}],
        [{"start": 6, "end": 8, "removed": "  "}, {"start": 20, "end": 21, "removed": " "}],
        [{"start": 6, "end": 7, "removed": " "}, {"start": 6, "end": 7, "removed": " "}],
    ],
)
def test_rehashed_moved_reordered_or_overlapping_deletions_are_rejected(edits: object) -> None:
    value = _object(deepcopy(build_clock_review(_parent())))
    _object(value["normalisation"])["edits"] = edits
    _rehash(value)
    with pytest.raises(ValueError, match="clock review differs from deterministic source replay"):
        validate_clock_review(value)


@pytest.mark.parametrize(
    ("section", "field", "replacement"),
    [
        ("root", "schema_version", "blood-gas-clock-review-2.0"),
        ("root", "data_class", "clinical"),
        ("root", "interpretation_allowed", True),
        ("root", "review_required", False),
        ("root", "unknown_property", "synthetic"),
        ("normalisation", "profile", "iso-t-ascii-space-2.0"),
        ("normalisation", "timestamp_line_count", True),
        ("normalisation", "edit_coordinate_system", "utf8_bytes"),
        ("assessment", "printed_timestamp", _SPLIT_MONTH),
        ("assessment", "normalisations", []),
        ("assessment", "clock_skew_proven", True),
        ("timeline", "admitted_values", {"ph": 7.18}),
        ("source_span", "line_index", True),
        ("source_span", "ocr_confidence", float("nan")),
        ("source_span", "bbox", [True, 41, 990, 59]),
    ],
)
def test_strict_new_contract_rejects_unsupported_claims_and_types(
    section: str, field: str, replacement: object
) -> None:
    value = _object(deepcopy(build_clock_review(_parent())))
    target = value
    if section == "source_span":
        target = _object(_object(value["normalisation"])["source_span"])
    elif section != "root":
        target = _object(value[section])
    target[field] = replacement
    with pytest.raises(ValueError, match=r"schema violation|input must contain finite JSON values"):
        validate_clock_review(value)


def test_new_digest_requires_exact_length_and_hash_contents() -> None:
    value = build_clock_review(_parent())
    changed = _object(deepcopy(value))
    changed["receipt_sha256"] = value["receipt_sha256"] + "\n"
    with pytest.raises(ValueError, match="schema violation at receipt_sha256"):
        validate_clock_review(changed)
    changed["receipt_sha256"] = "f" * 64
    with pytest.raises(ValueError, match="clock review differs from deterministic source replay"):
        validate_clock_review(changed)


def test_rehashed_parent_semantic_forgery_is_not_accepted_by_an_envelope() -> None:
    value = _object(deepcopy(build_clock_review(_parent())))
    parent = _object(value["blood_gas"])
    _object(parent["timeline"])["status"] = "candidate_bound"
    _rehash(parent)
    _rehash(value)
    with pytest.raises(ValueError, match="receipt differs from deterministic source replay"):
        validate_clock_review(value)


def test_external_parent_identity_detects_self_consistent_context_replacement() -> None:
    parent = _parent()
    other_parent = build_receipt(
        extraction_from_source(parent["source"]),
        replace(Context.from_dict(parent["context"]), note_timestamp="2026-01-15T09:02:00+10:00"),
    )
    replacement = build_clock_review(other_parent)
    assert validate_clock_review(replacement) == replacement
    with pytest.raises(
        ValueError, match="parent differs from independently retained receipt digest"
    ):
        validate_clock_review(replacement, expected_parent_receipt_sha256=parent["receipt_sha256"])
    with pytest.raises(ValueError, match="source differs from independently retained image digest"):
        validate_clock_review(replacement, expected_source_sha256="c" * 64)


def test_original_byte_bound_is_checked_before_compaction() -> None:
    body = _CANONICAL[:4] + " " * (512 - len(_CANONICAL)) + _CANONICAL[4:]
    receipt = build_clock_review(_parent((f"Timestamp: {body}",)))
    assert len(body.encode("utf-8")) == 512
    assert receipt["normalisation"]["candidate_timestamp"] == _CANONICAL
    # The old offset-only rule strips Unicode whitespace before its byte check.
    # The new profile must bound the original body and must not adopt that rule.
    oversized = "2026-01-15T09:00:00+" + "\u2003" * 200 + "10:00"
    parent = _parent((f"Timestamp: {oversized}",))
    assert validate_receipt(parent) == parent
    with pytest.raises(ValueError, match="512-byte clock-review boundary"):
        build_clock_review(parent)


def test_reader_round_trip_and_expected_identities(tmp_path: Path) -> None:
    receipt = build_clock_review(_parent())
    path = tmp_path / "review.json"
    encoded = canonical_bytes(receipt)
    path.write_bytes(encoded)
    assert (
        read_clock_review(
            path,
            expected_source_sha256="a" * 64,
            expected_parent_receipt_sha256=receipt["blood_gas"]["receipt_sha256"],
        )
        == receipt
    )
    assert path.read_bytes() == encoded


@pytest.mark.parametrize(
    ("encoded", "message"),
    [
        (b"", "empty or exceeds 1 MiB"),
        (b" " * 1_048_577, "empty or exceeds 1 MiB"),
        (b'{"blood_gas": {}, "blood_gas": {}}', "duplicate JSON object key"),
        (b'{"normalisation": NaN}', "input must contain finite JSON values"),
        (b'{"schema_version":', "Expecting value"),
    ],
)
def test_reader_rejects_oversized_nonfinite_duplicate_and_malformed_json(
    tmp_path: Path, encoded: bytes, message: str
) -> None:
    path = tmp_path / "review.json"
    path.write_bytes(encoded)
    with pytest.raises(ValueError, match=message):
        read_clock_review(path)


@pytest.mark.parametrize("kind", ["missing", "directory", "symlink", "fifo"])
def test_reader_rejects_nonregular_files_without_opening(tmp_path: Path, kind: str) -> None:
    path = tmp_path / "input"
    if kind == "directory":
        path.mkdir()
    elif kind == "symlink":
        target = tmp_path / "target.json"
        target.write_text(json.dumps(build_clock_review(_parent())), encoding="utf-8")
        try:
            path.symlink_to(target)
        except OSError:
            pytest.skip("this runner cannot create symbolic links")
    elif kind == "fifo":
        if not hasattr(os, "mkfifo"):
            pytest.skip("named pipes are unavailable on this platform")
        os.mkfifo(path)
    with pytest.raises(ValueError, match="existing regular file, not a link"):
        read_clock_review(path)


@dataclass(frozen=True)
class _Bundle:
    parent: BloodGasEvidenceReceipt
    source: Path
    directory: Path


def _bundle(root: Path) -> _Bundle:
    source = root / "source.png"
    directory = root / "evidence"
    directory.mkdir()
    texts = ("Specimen: Arterial", f"Analysis time: {_SPLIT_MONTH}", "pH 7.18")
    with Image.new("L", (640, 120), 255) as original:
        draw = ImageDraw.Draw(original)
        for index, text in enumerate(texts):
            draw.text((10, 10 + 30 * index), text, fill=0)
        original.save(source, format="PNG")
        processed, angle = preprocess_image(original)
    with processed:
        processed.save(directory / "processed.png", format="PNG")
        width, height = processed.size
    header = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
    # Controlled TSV validates physical lineage, not whether an OCR engine read these pixels.
    tsv = header + "".join(
        f"5\t1\t1\t1\t{index + 1}\t1\t10\t{10 + 30 * index}\t500\t20\t99.0\t{text}\n"
        for index, text in enumerate(texts)
    )
    (directory / "ocr.tsv").write_bytes(tsv.encode("utf-8"))
    lines = parse_tsv(tsv, width=width, height=height)
    extraction = ImageExtraction(
        sha256(source.read_bytes()).hexdigest(),
        sha256((directory / "processed.png").read_bytes()).hexdigest(),
        sha256("\n".join(line.text for line in lines).encode("utf-8")).hexdigest(),
        lines,
        width,
        height,
        angle,
        "controlled TSV fixture; no OCR execution",
        source_width=640,
        source_height=120,
        tsv_sha256=sha256(tsv.encode("utf-8")).hexdigest(),
    )
    return _Bundle(build_receipt(extraction, _context()), source, directory)


def _verify(bundle: _Bundle, receipt: object) -> ClockReviewReceipt:
    return verify_clock_review(
        receipt,
        source_path=bundle.source,
        evidence_directory=bundle.directory,
        expected_source_sha256=_text(bundle.parent["source"]["source_sha256"]),
        expected_parent_receipt_sha256=bundle.parent["receipt_sha256"],
    )


def test_physical_verification_preserves_every_receipt_and_artifact_byte(tmp_path: Path) -> None:
    bundle = _bundle(tmp_path)
    receipt = build_clock_review(bundle.parent)
    before = {path: path.read_bytes() for path in (bundle.source, *bundle.directory.iterdir())}
    assert _verify(bundle, receipt) == receipt
    assert {path: path.read_bytes() for path in before} == before
    assert receipt["blood_gas"] == bundle.parent
    assert receipt["timeline"]["admitted_values"] == {}


@pytest.mark.parametrize("artifact", ["source", "processed.png", "ocr.tsv"])
@pytest.mark.parametrize("missing", [True, False])
def test_physical_verification_rejects_missing_or_changed_artifacts(
    tmp_path: Path, artifact: str, missing: bool
) -> None:
    bundle = _bundle(tmp_path)
    receipt = build_clock_review(bundle.parent)
    path = bundle.source if artifact == "source" else bundle.directory / artifact
    if missing:
        path.unlink()
    else:
        path.write_bytes(path.read_bytes() + b"synthetic tampering")
    with pytest.raises(
        ValueError, match=r"existing regular file|bytes differ from the recorded digest"
    ):
        _verify(bundle, receipt)


@pytest.mark.parametrize("fault", ["schema", "semantics", "source_identity", "parent_identity"])
def test_invalid_review_is_rejected_before_external_artifact_access(
    tmp_path: Path, fault: str
) -> None:
    receipt = _object(deepcopy(build_clock_review(_parent())))
    source_digest = "a" * 64
    parent_digest = _text(_object(receipt["blood_gas"])["receipt_sha256"])
    if fault == "schema":
        receipt["interpretation_allowed"] = True
        message = "schema violation"
    elif fault == "semantics":
        _object(receipt["normalisation"])["candidate_timestamp"] = "2026-01-15T10:00:00+10:00"
        _rehash(receipt)
        message = "clock review differs from deterministic source replay"
    elif fault == "source_identity":
        source_digest = "c" * 64
        message = "source differs from independently retained image digest"
    else:
        parent_digest = "d" * 64
        message = "parent differs from independently retained receipt digest"
    with pytest.raises(ValueError, match=message):
        verify_clock_review(
            receipt,
            source_path=tmp_path / "never-opened.png",
            evidence_directory=tmp_path / "never-opened",
            expected_source_sha256=source_digest,
            expected_parent_receipt_sha256=parent_digest,
        )


def test_new_definitions_do_not_expand_legacy_alert_normalisations() -> None:
    parent = _parent()
    altered = _object(deepcopy(parent["clock_alert"]))
    altered["normalisations"] = ["iso-t-ascii-space-1.0"]
    with pytest.raises(ValueError, match="ClockSkewAlert schema violation at normalisations"):
        validate_shape(altered, "ClockSkewAlert")
