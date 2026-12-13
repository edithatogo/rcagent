"""Frozen synthetic OCR measurement; expected answers never enter extraction.

The installable runner consumes existing pinned images. Fixture authoring lives
outside this module. Completion measures a visible development set, not vendor,
clinical or recipient-admission qualification.
"""

from __future__ import annotations

import hashlib
import json
import platform
import re
import shutil
import time
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, replace
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path
from typing import Protocol, cast

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from PIL import __version__ as pillow_version

from adapters.blood_gas_evidence.adapter import build_receipt, validate_receipt
from adapters.blood_gas_evidence.contracts import Context, Observation, strict_json_loads
from adapters.blood_gas_evidence.imaging import (
    MAX_SOURCE_BYTES,
    OCR_CONFIGURATION,
    ImageExtraction,
    extract_image,
    run_ocr_process,
)
from tools import evidence_core, faw09_d2_clock, json_shapes
from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, is_array, require_object

MAX_MANIFEST_BYTES = 256 * 1024
MAX_TOTAL_SOURCE_BYTES = 64 * 1024 * 1024
_FIELD_KEYS = ("raw_value", "raw_unit", "candidate_value", "canonical_unit")
_COUNTS: tuple[str, ...] = (
    "expected_fields",
    "emitted_fields",
    "matched_fields",
    "missing_fields",
    "extra_fields",
    "duplicate_fields",
    "exact_fields",
    "usable_fields",
    "usable_exact_fields",
    "wrong_numeric_candidates",
    "withheld_fields",
    "unresolved_fields",
    "correct_values_withheld",
    "specimen_correct",
    "clock_correct",
    "check_statuses_correct",
    "whole_slip_exact",
    "no_observation_cases",
    "no_observation_correct",
    "no_observation_false_positives",
)
_MODES = ("native_ocr", "injected_ph_digit_corruption")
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


class _Validator(Protocol):
    def iter_errors(self, _instance: object, /) -> Iterable[ValidationError]: ...


@dataclass(frozen=True, slots=True)
class _Case:
    case_id: str
    family: str
    mode: str
    source_name: str
    source_sha256: str
    source_bytes: bytes
    context: Context
    oracle: JsonObject


@lru_cache(maxsize=1)
def _schema() -> JsonObject:
    return require_object(
        strict_json_loads(Path(__file__).with_name("evaluation_schema.json").read_bytes()),
        context="evaluation schema",
    )


def _shape(value: object, definition: str) -> JsonObject:
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (ValueError, TypeError, OverflowError, RecursionError) as exc:
        raise ValueError("evaluation input must contain finite JSON values") from exc
    if len(encoded.encode("utf-8")) > MAX_MANIFEST_BYTES:
        raise ValueError("evaluation input exceeds 256 KiB")
    schema = {**_schema(), "$ref": f"#/$defs/{definition}"}
    validator = cast("_Validator", Draft202012Validator(schema))
    first = next(iter(validator.iter_errors(value)), None)
    if first is not None:
        location = ".".join(str(part) for part in first.path) or "root"
        raise ValueError(f"evaluation {definition} violation at {location}: {first.validator}")
    return require_object(value, context=f"evaluation {definition}")


def _text(row: JsonObject, key: str) -> str:
    value = row[key]
    if not isinstance(value, str):
        raise ValueError(f"evaluation {key} must be text")
    return value


def _rows(value: object) -> list[JsonObject]:
    if not is_array(value):
        raise ValueError("evaluation records must be an array")
    return [require_object(row, context="evaluation record") for row in value]


def _oracle(value: object) -> JsonObject:
    result = _shape(value, "Oracle")
    names = [_text(row, "analyte") for row in _rows(result["expected_fields"])]
    if len(set(names)) != len(names):
        raise ValueError("evaluation oracle contains duplicate analytes")
    return result


def _no_symlinks(path: Path) -> None:
    if any(part.is_symlink() for part in (path, *path.parents)):
        raise ValueError("evaluation paths must not contain symlinks")


def _read_bounded(path: Path, limit: int) -> bytes:
    _no_symlinks(path)
    if not path.is_file():
        raise ValueError("evaluation input must be a regular file")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if not raw or len(raw) > limit:
        raise ValueError("evaluation input is empty or exceeds its byte limit")
    return raw


def _image_path(root: Path, relative: str) -> Path:
    parts = relative.split("/")
    if (
        "\\" in relative
        or ":" in relative
        or any(ord(char) < 32 for char in relative)
        or any(part in {"", ".", ".."} for part in parts)
        or any(
            part.endswith((" ", ".")) or part.split(".")[0].casefold() in _RESERVED_NAMES
            for part in parts
        )
    ):
        raise ValueError("evaluation image path must be a safe relative path")
    path = root.joinpath(*parts)
    if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        raise ValueError("evaluation image path has an unsupported extension")
    _no_symlinks(path)
    return path


def _manifest(path: Path) -> tuple[bytes, JsonObject, list[_Case]]:
    raw = _read_bounded(path.absolute(), MAX_MANIFEST_BYTES)
    data = _shape(strict_json_loads(raw), "Manifest")
    if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", _text(data, "evaluation_id")) is None:
        raise ValueError("evaluation identifier must use exact safe syntax")
    declared = _rows(data["cases"])
    identifiers = [_text(row, "case_id") for row in declared]
    if any(
        re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", name) is None or name in _RESERVED_NAMES
        for name in identifiers
    ):
        raise ValueError("evaluation case identifier must use exact safe non-reserved syntax")
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("evaluation manifest contains duplicate case identifiers")
    # Complete context/oracle/path validation precedes every input snapshot and OCR.
    prepared: list[tuple[JsonObject, Path, Context, JsonObject]] = []
    for row in declared:
        mode = _text(row, "mode")
        if (mode == "injected_ph_digit_corruption") != (row["family"] == "injection"):
            raise ValueError("evaluation injection mode and family must agree")
        prepared.append(
            (
                row,
                _image_path(path.absolute().parent, _text(row, "source_path")),
                Context.from_dict(row["context"]),
                _oracle(row["oracle"]),
            )
        )
    total = 0
    cases: list[_Case] = []
    for row, image_path, context, oracle in prepared:
        source = _read_bounded(image_path, MAX_SOURCE_BYTES)
        total += len(source)
        if total > MAX_TOTAL_SOURCE_BYTES:
            raise ValueError("evaluation source collection exceeds 64 MiB")
        digest = hashlib.sha256(source).hexdigest()
        if digest != row["source_sha256"]:
            raise ValueError("evaluation image SHA-256 differs from frozen manifest")
        cases.append(
            _Case(
                _text(row, "case_id"),
                _text(row, "family"),
                _text(row, "mode"),
                "source" + image_path.suffix.lower(),
                digest,
                source,
                context,
                oracle,
            )
        )
    return raw, data, cases


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def _finish_metrics(counts: dict[str, int]) -> JsonObject:
    result: JsonObject = dict(counts)
    result.update(
        {
            "field_precision": _ratio(counts["matched_fields"], counts["emitted_fields"]),
            "field_recall": _ratio(counts["matched_fields"], counts["expected_fields"]),
            "exact_field_precision": _ratio(counts["exact_fields"], counts["emitted_fields"]),
            "exact_field_recall": _ratio(counts["exact_fields"], counts["expected_fields"]),
            "useful_resolved_coverage": _ratio(counts["usable_fields"], counts["expected_fields"]),
            "useful_exact_coverage": _ratio(
                counts["usable_exact_fields"], counts["expected_fields"]
            ),
        }
    )
    return result


def score_completed_receipt(oracle: object, receipt: object) -> JsonObject:
    """Score independent literal truth; replay is integrity, never the oracle.

    One-to-one matching uses the analyte label. All leftover observations count
    as extras. Correctly retained but withheld values do not earn useful coverage.
    Wrong numeric candidates include every emitted row with known analyte truth,
    including duplicate extras; their inventory cannot depend on row order.
    """
    expected = _oracle(oracle)
    actual = validate_receipt(receipt)
    fields = _rows(expected["expected_fields"])
    buckets: dict[str, list[Observation]] = {}
    for observation in actual["observations"]:
        buckets.setdefault(observation["analyte"], []).append(observation)
    counts = dict.fromkeys(_COUNTS, 0)
    counts["expected_fields"] = len(fields)
    counts["emitted_fields"] = len(actual["observations"])
    counts["duplicate_fields"] = sum(max(0, len(rows) - 1) for rows in buckets.values())
    expected_by_analyte = {_text(field, "analyte"): field for field in fields}
    counts["wrong_numeric_candidates"] = sum(
        observation["candidate_value"] is not None
        and observation["analyte"] in expected_by_analyte
        and observation["candidate_value"]
        != expected_by_analyte[observation["analyte"]]["candidate_value"]
        for observation in actual["observations"]
    )
    errors: Counter[str] = Counter()
    field_results: list[JsonObject] = []
    for field in fields:
        analyte = _text(field, "analyte")
        matches = buckets.get(analyte, [])
        if not matches:
            counts["missing_fields"] += 1
            field_results.append({"analyte": analyte, "state": "missing", "expected": field})
            continue
        observation = matches.pop(0)
        counts["matched_fields"] += 1
        agreement = {key: field[key] == observation[key] for key in _FIELD_KEYS}
        errors.update(key for key, agrees in agreement.items() if not agrees)
        exact = all(agreement.values())
        normalized = agreement["candidate_value"] and agreement["canonical_unit"]
        usable = observation["status"] == "candidate" and normalized
        counts["exact_fields"] += exact
        counts["usable_fields"] += usable
        counts["usable_exact_fields"] += usable and exact
        counts["withheld_fields"] += observation["status"] == "withheld"
        counts["unresolved_fields"] += observation["status"] == "unresolved"
        counts["correct_values_withheld"] += normalized and observation["status"] != "candidate"
        field_results.append(
            {
                "analyte": analyte,
                "state": observation["status"],
                "expected": field,
                "observation_id": observation["observation_id"],
                "observed": {key: observation[key] for key in _FIELD_KEYS},
                "agreement": agreement,
                "useful": usable,
            }
        )
    extras = [row for rows in buckets.values() for row in rows]
    counts["extra_fields"] = len(extras)
    counts["specimen_correct"] = int(actual["specimen"] == expected["specimen"])
    expected_clock = require_object(expected["clock"], context="evaluation clock oracle")
    actual_clock: JsonObject = {
        key: actual["clock_alert"][key]
        for key in (
            "printed_timestamp",
            "interpreted_timestamp",
            "status",
            "note_minus_analyzer_seconds",
        )
    }
    actual_clock["timeline_status"] = actual["timeline"]["status"]
    clock_matches = {key: actual_clock[key] == value for key, value in expected_clock.items()}
    counts["clock_correct"] = int(all(clock_matches.values()))
    actual_statuses = [check["status"] for check in actual["checks"]]
    counts["check_statuses_correct"] = int(actual_statuses == expected["check_statuses"])
    counts["no_observation_cases"] = int(not fields)
    counts["no_observation_correct"] = int(not fields and not actual["observations"])
    counts["no_observation_false_positives"] = len(actual["observations"]) if not fields else 0
    counts["whole_slip_exact"] = int(
        counts["exact_fields"] == len(fields)
        and not extras
        and counts["specimen_correct"]
        and counts["clock_correct"]
        and counts["check_statuses_correct"]
    )
    return {
        "metrics": _finish_metrics(counts),
        "field_results": field_results,
        "field_errors": dict(sorted(errors.items())),
        "extra_observations": [
            {"analyte": row["analyte"], "observation_id": row["observation_id"]} for row in extras
        ],
        "specimen": {"expected": expected["specimen"], "observed": actual["specimen"]},
        "clock": {"expected": expected_clock, "observed": actual_clock, "agreement": clock_matches},
        "checks": {"expected": expected["check_statuses"], "observed": actual_statuses},
    }


def _failed_score(oracle: JsonObject) -> JsonObject:
    fields = _rows(oracle["expected_fields"])
    counts = dict.fromkeys(_COUNTS, 0)
    counts["expected_fields"] = counts["missing_fields"] = len(fields)
    counts["no_observation_cases"] = int(not fields)
    return {
        "metrics": _finish_metrics(counts),
        "field_results": [
            {"analyte": field["analyte"], "state": "execution_error", "expected": field}
            for field in fields
        ],
        "field_errors": {},
        "metadata_scored": False,
    }


def _inject_ph(extraction: ImageExtraction) -> ImageExtraction:
    lines = list(extraction.lines)
    changes = 0
    for index, line in enumerate(lines):
        value, count = re.subn(r"(?i)(\bpH\s+)7\.18\b", r"\g<1>7.48", line.text)
        if count:
            lines[index] = replace(line, text=value)
            changes += count
    if changes != 1:
        raise ValueError("declared injection requires exactly one recognized pH 7.18 row")
    return replace(
        extraction,
        lines=tuple(lines),
        simulation="ph_digit_corruption",
        transcript_sha256=hashlib.sha256(
            "\n".join(line.text for line in lines).encode()
        ).hexdigest(),
        parent_transcript_sha256=extraction.transcript_sha256,
    )


def _write_json(path: Path, value: object) -> None:
    with path.open("xb") as stream:
        stream.write(canonical_bytes(value) + b"\n")


def _execute_case(case: _Case, root: Path) -> JsonObject:
    # This import uses the physical verifier, never a receipt-only fallback.
    from adapters.blood_gas_evidence.evidence import verify_evidence_bundle

    directory = root / case.case_id
    directory.mkdir()
    source_path = directory / case.source_name
    with source_path.open("xb") as stream:
        stream.write(case.source_bytes)
    result: JsonObject = {
        "case_id": case.case_id,
        "family": case.family,
        "mode": case.mode,
        "source_sha256": case.source_sha256,
        "source_path": f"{case.case_id}/{case.source_name}",
    }
    try:
        evidence = directory / "evidence"
        extraction = extract_image(source_path, evidence_directory=evidence)
        if case.mode == "injected_ph_digit_corruption":
            parent = build_receipt(extraction, case.context)
            verify_evidence_bundle(
                parent,
                source_path=source_path,
                evidence_directory=evidence,
                expected_source_sha256=case.source_sha256,
            )
            _write_json(directory / "parent-receipt.json", parent)
            extraction = _inject_ph(extraction)
        receipt = build_receipt(extraction, case.context)
        verify_evidence_bundle(
            receipt,
            source_path=source_path,
            evidence_directory=evidence,
            expected_source_sha256=case.source_sha256,
        )
        score = score_completed_receipt(case.oracle, receipt)
        _write_json(directory / "receipt.json", receipt)
        result.update(
            {
                "state": "completed",
                "receipt_path": f"{case.case_id}/receipt.json",
                "receipt_sha256": receipt["receipt_sha256"],
                "score": score,
            }
        )
    except (OSError, ValueError, RuntimeError, TypeError, LookupError, ArithmeticError) as exc:
        result.update(
            {
                "state": "execution_error",
                "receipt_path": None,
                "error": {"type": type(exc).__name__, "message": str(exc)},
                "score": _failed_score(case.oracle),
            }
        )
    _write_json(directory / "result.json", result)
    return result


def _aggregate(results: list[JsonObject], mode: str) -> JsonObject:
    selected = [row for row in results if row["mode"] == mode]
    counts = dict.fromkeys(_COUNTS, 0)
    errors: Counter[str] = Counter()
    for row in selected:
        score = require_object(row["score"], context="completed evaluation score")
        metrics = require_object(score["metrics"], context="evaluation metrics")
        for key in _COUNTS:
            count = metrics[key]
            if type(count) is not int or count < 0:
                raise ValueError("evaluation metric count must be a nonnegative integer")
            counts[key] += count
        for key, count in require_object(score["field_errors"], context="field errors").items():
            if type(count) is not int or count < 0:
                raise ValueError("evaluation field-error count must be a nonnegative integer")
            errors[key] += count
    result = _finish_metrics(counts)
    completed = sum(row["state"] == "completed" for row in selected)
    result.update(
        {
            "case_count": len(selected),
            "completed_cases": completed,
            "execution_failures": len(selected) - completed,
            "specimen_accuracy": _ratio(counts["specimen_correct"], len(selected)),
            "clock_accuracy": _ratio(counts["clock_correct"], len(selected)),
            "field_errors": dict(sorted(errors.items())),
        }
    )
    return result


def _runtime_metadata(root: Path) -> JsonObject:
    sources = (
        "adapter.py",
        "clocks.py",
        "consistency.py",
        "contracts.py",
        "evidence.py",
        "evaluation.py",
        "evaluation_schema.json",
        "imaging.py",
        "parsing.py",
        "schema.json",
    )
    source_hashes = {
        name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
        for name in sources
    }
    for name, source in (
        ("tools/evidence_core.py", evidence_core.__file__),
        ("tools/faw09_d2_clock.py", faw09_d2_clock.__file__),
        ("tools/json_shapes.py", json_shapes.__file__),
    ):
        source_hashes[name] = hashlib.sha256(Path(source).read_bytes()).hexdigest()
    result: JsonObject = {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "pillow_version": pillow_version,
        "jsonschema_version": version("jsonschema"),
        "ocr_configuration": OCR_CONFIGURATION,
        "implementation_sha256": source_hashes,
        "source_identity_limit": "observed installed file bytes; not authenticated execution",
        "engine_version": None,
        "engine_version_status": "unavailable",
        "language_data": {"status": "unavailable", "reason": "local engine not found"},
    }
    executable = shutil.which("tesseract")
    if executable is None:
        return result
    try:
        version_out, version_error = root / "engine-version.stdout", root / "engine-version.stderr"
        run_ocr_process(
            [executable, "--version"], stdout=version_out, stderr=version_error, timeout_seconds=5
        )
        lines = version_out.read_text(encoding="utf-8").splitlines()
        if not lines:
            raise ValueError("installed engine returned no version line")
        result["engine_version"] = lines[0]
        result["engine_version_status"] = "recorded"
    except (OSError, ValueError) as exc:
        result["engine_version_error"] = str(exc)
    try:
        stdout, stderr = root / "language-list.stdout", root / "language-list.stderr"
        run_ocr_process(
            [executable, "--list-langs"], stdout=stdout, stderr=stderr, timeout_seconds=5
        )
        listing = stdout.read_text(encoding="utf-8")
        match = re.search(r'List of available languages in "([^"\r\n]+)"', listing)
        if match is None:
            raise ValueError("installed language-data directory not reported")
        data = _read_bounded(Path(match[1]) / "eng.traineddata", 32 * 1024 * 1024)
        result["language_data"] = {
            "status": "recorded",
            "name": "eng.traineddata",
            "sha256": hashlib.sha256(data).hexdigest(),
            "byte_count": len(data),
        }
    except (OSError, ValueError) as exc:
        result["language_data"] = {"status": "unavailable", "reason": str(exc)}
    return result


def run_evaluation(manifest_path: Path, output_directory: Path) -> JsonObject:
    """Run every prevalidated synthetic case into a fresh, inspectable directory.

    Source snapshots are pinned before execution. Case failures remain in all
    denominators. This function records measurement, never clinical qualification.
    """
    raw, manifest, cases = _manifest(manifest_path)
    _no_symlinks(output_directory.absolute())
    if output_directory.exists():
        raise ValueError("evaluation output directory must be a fresh path")
    output_directory.mkdir()
    with (output_directory / "manifest.json").open("xb") as stream:
        stream.write(raw)
    results: list[JsonObject] = []
    durations: dict[str, float] = {}
    for case in cases:
        started = time.monotonic()
        results.append(_execute_case(case, output_directory))
        durations[case.case_id] = time.monotonic() - started
    report: JsonObject = {
        "schema_version": "blood-gas-evaluation-receipt-1.0",
        "evaluation_id": manifest["evaluation_id"],
        "data_class": "generated_synthetic_only",
        "qualification": "visible_synthetic_development_only",
        "clinical_qualification": False,
        "vendor_layout_qualification": False,
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "cases": results,
        "metrics": {mode: _aggregate(results, mode) for mode in _MODES},
    }
    report["receipt_sha256"] = hashlib.sha256(canonical_bytes(report)).hexdigest()
    _write_json(output_directory / "evaluation.json", report)
    runtime = _runtime_metadata(output_directory)
    runtime["case_wall_seconds"] = durations
    runtime["evaluation_receipt_sha256"] = report["receipt_sha256"]
    _write_json(output_directory / "runtime.json", runtime)
    return report
