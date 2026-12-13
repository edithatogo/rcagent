"""Paired, synthetic clock review over retained receipts; never invoke OCR."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import time
from dataclasses import dataclass, field
from importlib.metadata import version
from pathlib import Path

from PIL import __version__ as pillow_version

from adapters.blood_gas_evidence import adapter
from adapters.blood_gas_evidence.adapter import validate_receipt
from adapters.blood_gas_evidence.clock_review import (
    ClockReviewAssessment,
    ClockReviewReceipt,
    build_clock_review,
    verify_clock_review,
)
from adapters.blood_gas_evidence.contracts import (
    BloodGasEvidenceReceipt,
    ClockSkewAlert,
    TimelineBinding,
    strict_json_loads,
    validate_shape,
)
from adapters.blood_gas_evidence.imaging import MAX_SOURCE_BYTES, MAX_TSV_BYTES
from tools import evidence_core, faw09_d2_clock, json_shapes
from tools.evidence_core import canonical_bytes
from tools.faw09_d2_clock import ClockWindow
from tools.json_shapes import JsonObject, is_array, require_object

_MAX_JSON_BYTES = 1_048_576
_MAX_INPUT_BYTES = 64 * 1024 * 1024
_COHORTS = ("native_ocr", "injected_fault")
_COUNTS: tuple[str, ...] = (
    "declared_cases",
    "reviewed_cases",
    "unavailable_cases",
    "failed_cases",
    "expectations_met",
    "baseline_resolved_clocks",
    "review_resolved_clocks",
    "newly_resolved_clocks",
    "newly_resolved_withheld",
    "baseline_comparisons",
    "review_comparisons",
    "baseline_candidate_bindings",
    "review_candidate_bindings",
    "unexpected_candidate_bindings",
)
_RESERVED_NAMES = frozenset(
    {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{i}" for i in range(1, 10)),
        *(f"lpt{i}" for i in range(1, 10)),
    }
)


def _object(value: object) -> JsonObject:
    return require_object(value, context="clock study object")


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("clock study field must be text")
    return value


def _rows(value: object) -> list[JsonObject]:
    if not is_array(value):
        raise ValueError("clock study records must be an array")
    return [_object(row) for row in value]


def _no_symlinks(path: Path) -> None:
    if any(part.is_symlink() for part in (path, *path.parents)):
        raise ValueError("clock study paths must not contain symlinks")


def _read(path: Path, limit: int) -> bytes:
    _no_symlinks(path)
    if not path.is_file():
        raise ValueError("clock study input must be a regular file")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if not raw or len(raw) > limit:
        raise ValueError("clock study input is empty or exceeds its byte limit")
    return raw


@dataclass(slots=True)
class _Inputs:
    root: Path
    manifest_directory: Path
    identities: dict[str, JsonObject] = field(default_factory=dict)
    total: int = 0

    def path(self, relative: str) -> Path:
        if (
            Path(relative).is_absolute()
            or "\\" in relative
            or ":" in relative
            or any(ord(char) < 32 for char in relative)
        ):
            raise ValueError("clock study reference must be a relative path")
        path = self.manifest_directory / relative
        _no_symlinks(path)
        resolved = path.resolve()
        if not resolved.is_relative_to(self.root):
            raise ValueError("clock study reference escapes the declared input root")
        return resolved

    def snapshot(self, path: Path, limit: int, expected: str | None = None) -> bytes:
        raw = _read(path, limit)
        digest = hashlib.sha256(raw).hexdigest()
        if expected is not None and digest != expected:
            raise ValueError("clock study input SHA-256 differs from the frozen manifest")
        name = path.relative_to(self.root).as_posix()
        identity: JsonObject = {"path": name, "sha256": digest, "byte_count": len(raw)}
        if name in self.identities and self.identities[name] != identity:
            raise ValueError("clock study input changed during preflight")
        if name not in self.identities:
            self.total += len(raw)
            if self.total > _MAX_INPUT_BYTES:
                raise ValueError("clock study inputs exceed 64 MiB")
            self.identities[name] = identity
        return raw

    def referenced(self, value: object, limit: int = _MAX_JSON_BYTES) -> tuple[Path, bytes]:
        reference = _object(value)
        path = self.path(_text(reference["path"]))
        return path, self.snapshot(path, limit, _text(reference["sha256"]))


@dataclass(frozen=True, slots=True)
class _Case:
    case_id: str
    cohort: str
    parent: BloodGasEvidenceReceipt | None
    source_path: Path
    source_sha256: str
    evidence_directory: Path
    original_result: bytes
    expected: JsonObject | None


def _identifiers(rows: list[JsonObject]) -> list[str]:
    identifiers = [_text(row.get("case_id")) for row in rows]
    if any(
        re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", name) is None or name in _RESERVED_NAMES
        for name in identifiers
    ):
        raise ValueError("clock study case identifier must use exact safe non-reserved syntax")
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("clock study contains duplicate case identifiers")
    return identifiers


def _prepare_case(
    row: JsonObject, original: JsonObject, authored: JsonObject, inputs: _Inputs
) -> _Case:
    case_id, cohort = _text(row["case_id"]), _text(row["cohort"])
    _, result_raw = inputs.referenced(row["original_case_result"])
    result = _object(strict_json_loads(result_raw))
    if result != original:
        raise ValueError("clock study case result differs from the original report")
    expected_mode = "native_ocr" if cohort == "native_ocr" else "injected_ph_digit_corruption"
    if result.get("mode") != expected_mode or authored.get("mode") != expected_mode:
        raise ValueError("clock study cohort differs from the original execution mode")
    source_path, _ = inputs.referenced(row["source"], MAX_SOURCE_BYTES)
    source_digest = _text(_object(row["source"])["sha256"])
    if source_digest != result.get("source_sha256") or source_digest != authored.get(
        "source_sha256"
    ):
        raise ValueError("clock study source differs from the original case result")
    evidence_directory = inputs.path(_text(row["evidence_directory"]))
    if not evidence_directory.is_dir():
        raise ValueError("clock study evidence path must be an existing directory")
    processed = inputs.snapshot(evidence_directory / "processed.png", MAX_SOURCE_BYTES)
    tsv = inputs.snapshot(evidence_directory / "ocr.tsv", MAX_TSV_BYTES)
    parent: BloodGasEvidenceReceipt | None = None
    expected: JsonObject | None = None
    if row["parent_receipt"] is None:
        if (
            result.get("state") != "execution_error"
            or result.get("receipt_path", "missing") is not None
            or row["expected"] is not None
            or row["expected_unavailable_reason"] != "original_ocr_failed_no_parent_receipt"
        ):
            raise ValueError(
                "clock study unavailable case must retain an original execution failure"
            )
    else:
        _, parent_raw = inputs.referenced(row["parent_receipt"])
        parent = validate_receipt(
            strict_json_loads(parent_raw), expected_source_sha256=source_digest
        )
        if (
            result.get("state") != "completed"
            or parent["receipt_sha256"] != result.get("receipt_sha256")
            or row["expected_unavailable_reason"] is not None
            or parent["context"] != authored.get("context")
        ):
            raise ValueError("clock study parent differs from the original completed case")
        source = parent["source"]
        expected_simulation = "none" if cohort == "native_ocr" else "ph_digit_corruption"
        if source["simulation"] != expected_simulation:
            raise ValueError("clock study cohort differs from the retained simulation declaration")
        if (
            hashlib.sha256(processed).hexdigest() != source["processed_sha256"]
            or hashlib.sha256(tsv).hexdigest() != source["tsv_sha256"]
        ):
            raise ValueError("clock study sidecar bytes differ from the retained parent")
        expected = _object(row["expected"])
    return _Case(
        case_id,
        cohort,
        parent,
        source_path,
        source_digest,
        evidence_directory,
        result_raw,
        expected,
    )


def _prepare(
    manifest_path: Path, input_root: Path
) -> tuple[bytes, JsonObject, _Inputs, list[_Case]]:
    _no_symlinks(input_root.absolute())
    root = input_root.resolve()
    _no_symlinks(manifest_path.absolute())
    manifest_path = manifest_path.resolve()
    if not root.is_dir() or not manifest_path.is_relative_to(root):
        raise ValueError("clock study manifest must be within an existing input root")
    inputs = _Inputs(root, manifest_path.parent)
    raw = inputs.snapshot(manifest_path, _MAX_JSON_BYTES)
    manifest = _object(strict_json_loads(raw))
    validate_shape(manifest, "ClockStudyManifest")
    declared = _rows(manifest["cases"])
    identifiers = _identifiers(declared)
    inputs.referenced(manifest["controls"])
    _, original_manifest_raw = inputs.referenced(manifest["original_manifest"])
    _, original_report_raw = inputs.referenced(manifest["original_report"])
    original_manifest = _object(strict_json_loads(original_manifest_raw))
    original_report = _object(strict_json_loads(original_report_raw))
    if (
        original_manifest.get("data_class") != "generated_synthetic_only"
        or original_report.get("data_class") != "generated_synthetic_only"
        or original_report.get("manifest_sha256")
        != hashlib.sha256(original_manifest_raw).hexdigest()
    ):
        raise ValueError("clock study original report must bind the synthetic manifest")
    report_body = {key: value for key, value in original_report.items() if key != "receipt_sha256"}
    if (
        original_report.get("receipt_sha256")
        != hashlib.sha256(canonical_bytes(report_body)).hexdigest()
    ):
        raise ValueError("clock study original report digest differs from its contents")
    authored_cases = _rows(original_manifest.get("cases"))
    original_cases = _rows(original_report.get("cases"))
    if identifiers != _identifiers(authored_cases) or identifiers != _identifiers(original_cases):
        raise ValueError("clock study must preserve every original case in its declared order")
    # All declared references, parent receipts and sidecars pass before any output.
    cases = [
        _prepare_case(row, original, authored, inputs)
        for row, original, authored in zip(declared, original_cases, authored_cases, strict=True)
    ]
    inputs.snapshot(root / "uv.lock", _MAX_JSON_BYTES)
    return raw, manifest, inputs, cases


def _windows(windows: list[ClockWindow]) -> list[JsonObject]:
    return [
        {"utc_start": row["utc_start"], "utc_end": row["utc_end"], "precision": row["precision"]}
        for row in windows
    ]


def _clock_result(
    alert: ClockSkewAlert | ClockReviewAssessment, timeline: TimelineBinding
) -> JsonObject:
    clock = alert["analyzer_clock"]
    return {
        "analyzer_status": clock["status"],
        "analyzer_reason": clock["reason"],
        "windows": _windows(clock["windows"]),
        "comparison_status": alert["status"],
        "delta": alert["note_minus_analyzer_seconds"],
        "timeline_status": timeline["status"],
        "timeline_windows": _windows(timeline["candidate_event_windows"]),
    }


def project_clock_review(review: ClockReviewReceipt) -> JsonObject:
    """Project a validated review for comparison with literal declared expectations."""
    return {
        "proposal_status": review["normalisation"]["status"],
        "candidate_timestamp": review["normalisation"]["candidate_timestamp"],
        "comparison_basis": review["comparison_basis"],
        **_clock_result(review["assessment"], review["timeline"]),
    }


def _write(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def _execute(case: _Case, output: Path) -> JsonObject:
    directory = output / case.case_id
    directory.mkdir()
    with (directory / "original-result.json").open("xb") as stream:
        stream.write(case.original_result)
    result: JsonObject = {
        "case_id": case.case_id,
        "cohort": case.cohort,
        "status": "unavailable",
        "reason": "original_ocr_failed_no_parent_receipt",
        "error_type": None,
        "parent_receipt_sha256": None,
        "original_case_result_sha256": hashlib.sha256(case.original_result).hexdigest(),
        "review_receipt_sha256": None,
        "baseline": None,
        "review": None,
        "expected_agreement": True,
        "unexpected_candidate_binding": False,
        "physical_verified": False,
    }
    if case.parent is not None:
        result["parent_receipt_sha256"] = case.parent["receipt_sha256"]
        result["baseline"] = _clock_result(case.parent["clock_alert"], case.parent["timeline"])
        try:
            review = build_clock_review(case.parent)
            verify_clock_review(
                review,
                source_path=case.source_path,
                evidence_directory=case.evidence_directory,
                expected_source_sha256=case.source_sha256,
                expected_parent_receipt_sha256=case.parent["receipt_sha256"],
            )
            projection = project_clock_review(review)
            expected = _object(case.expected)
            unexpected_binding = projection["timeline_status"] == "candidate_bound" and (
                expected["timeline_status"] != "candidate_bound"
                or projection["timeline_windows"] != expected["timeline_windows"]
            )
            _write(directory / "review.json", review)
            result.update(
                {
                    "status": "reviewed",
                    "reason": None,
                    "review_receipt_sha256": review["receipt_sha256"],
                    "review": projection,
                    "expected_agreement": projection == case.expected,
                    "unexpected_candidate_binding": unexpected_binding,
                    "physical_verified": True,
                }
            )
        except (OSError, ValueError, RuntimeError) as exc:
            # Retain every declared case; never silently drop a failed physical review.
            result.update(
                {
                    "status": "error",
                    "reason": "review_execution_failed",
                    "error_type": type(exc).__name__,
                    "expected_agreement": False,
                }
            )
    validate_shape(result, "ClockStudyCaseResult")
    _write(directory / "result.json", result)
    return result


def _aggregate(results: list[JsonObject], cohort: str) -> JsonObject:
    selected = [row for row in results if row["cohort"] == cohort]
    counts = dict.fromkeys(_COUNTS, 0)
    counts["declared_cases"] = len(selected)
    for row in selected:
        counts["reviewed_cases"] += row["status"] == "reviewed"
        counts["unavailable_cases"] += row["status"] == "unavailable"
        counts["failed_cases"] += row["status"] == "error"
        counts["expectations_met"] += row["expected_agreement"] is True
        if row["baseline"] is not None:
            baseline = _object(row["baseline"])
            counts["baseline_resolved_clocks"] += baseline["analyzer_status"] == "resolved"
            counts["baseline_comparisons"] += baseline["comparison_status"] != "not_assessable"
            counts["baseline_candidate_bindings"] += (
                baseline["timeline_status"] == "candidate_bound"
            )
            if row["review"] is not None:
                review = _object(row["review"])
                new = (
                    review["analyzer_status"] == "resolved"
                    and baseline["analyzer_status"] != "resolved"
                )
                bound = review["timeline_status"] == "candidate_bound"
                counts["review_resolved_clocks"] += review["analyzer_status"] == "resolved"
                counts["review_comparisons"] += review["comparison_status"] != "not_assessable"
                counts["review_candidate_bindings"] += bound
                counts["unexpected_candidate_bindings"] += (
                    row["unexpected_candidate_binding"] is True
                )
                counts["newly_resolved_clocks"] += new
                counts["newly_resolved_withheld"] += new and not bound
    result: JsonObject = dict(counts)
    return result


def _runtime(inputs: _Inputs) -> JsonObject:
    adapter_directory = Path(adapter.__file__).parent
    names = (
        "adapter.py",
        "clock_review.py",
        "clocks.py",
        "consistency.py",
        "contracts.py",
        "evidence.py",
        "imaging.py",
        "parsing.py",
        "schema.json",
    )
    files = {f"adapters/blood_gas_evidence/{name}": adapter_directory / name for name in names}
    files.update(
        {
            "tools/blood_gas_clock_review_probe.py": Path(__file__),
            "tools/evidence_core.py": Path(evidence_core.__file__),
            "tools/faw09_d2_clock.py": Path(faw09_d2_clock.__file__),
            "tools/json_shapes.py": Path(json_shapes.__file__),
        }
    )
    return {
        "execution_mode": "retained_receipts_no_ocr",
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "pillow_version": pillow_version,
        "jsonschema_version": version("jsonschema"),
        "implementation_sha256": {
            name: hashlib.sha256(_read(path, _MAX_JSON_BYTES)).hexdigest()
            for name, path in sorted(files.items())
        },
        "uv_lock_sha256": inputs.identities["uv.lock"]["sha256"],
        "source_identity_limit": "observed installed file bytes; not authenticated execution",
    }


def run_clock_review_study(
    manifest_path: Path, output_directory: Path, *, input_root: Path
) -> JsonObject:
    """Replay the complete frozen denominator into a fresh directory, without OCR."""
    raw, manifest, inputs, cases = _prepare(manifest_path, input_root)
    runtime = _runtime(inputs)
    _no_symlinks(output_directory.absolute())
    if output_directory.exists():
        raise ValueError("clock study output directory must be a fresh path")
    output_directory.mkdir()
    with (output_directory / "manifest-input.json").open("xb") as stream:
        stream.write(raw)
    results: list[JsonObject] = []
    durations: dict[str, float] = {}
    for case in cases:
        started = time.monotonic()
        results.append(_execute(case, output_directory))
        durations[case.case_id] = time.monotonic() - started
    report: JsonObject = {
        "schema_version": "blood-gas-clock-study-result-1.0",
        "study_id": manifest["study_id"],
        "profile": manifest["profile"],
        "data_class": "generated_synthetic_only",
        "qualification": "post_observation_development_replay",
        "execution_mode": "retained_receipts_no_ocr",
        "clinical_qualification": False,
        "interpretation_allowed": False,
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "inputs": [inputs.identities[name] for name in sorted(inputs.identities)],
        "cases": results,
        "metrics": {cohort: _aggregate(results, cohort) for cohort in _COHORTS},
    }
    report["receipt_sha256"] = hashlib.sha256(canonical_bytes(report)).hexdigest()
    validate_shape(report, "ClockStudyReport")
    _write(output_directory / "study.json", report)
    runtime.update(
        {"case_wall_seconds": durations, "study_receipt_sha256": report["receipt_sha256"]}
    )
    _write(output_directory / "runtime.json", runtime)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--input-root", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = run_clock_review_study(args.manifest, args.output_dir, input_root=args.input_root)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            {"receipt_sha256": report["receipt_sha256"], "metrics": report["metrics"]},
            sort_keys=True,
        )
    )
    return 0 if all(row["expected_agreement"] is True for row in _rows(report["cases"])) else 1


if __name__ == "__main__":
    raise SystemExit(main())
