"""Read-only legacy provenance crosswalk; never admits, scores or executes a study."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
from collections.abc import Iterator
from pathlib import Path

from tools.evaluation_preflight import MAX_BYTES, read_artifact_bytes
from tools.json_shapes import JsonObject

ROOT = Path(__file__).parents[1]
MANIFEST = "evaluation/analysis/phase4-canonical-run-manifest.md"
AUDIT = "evaluation/analysis/phase4-manifest-audit-receipt.md"
CSV_PATH = "evaluation/analysis/h0-h1-run-manifest.csv"
PINS = {
    MANIFEST: "a53ac7f83a3b31dff4c15542b9c33de3363b56a8df9e6c318ed4d67909a6897a",
    AUDIT: "271a7d9a311592bd7d71ef4a1350694317d9ce377dc7ce20c909a18371a530aa",
}
CONDITION_TREES = (
    "H0-control-no-skill",
    "H1-claude-code-sonnet",
    "H2-claude-code-opus",
    "H3-gemini-cli",
    "H4-codex-cli",
    "H5-qwen",
    "H6-kilo-code",
    "H7-copilot",
    "H8-human-evaluator",
)
CASES = (*(f"nz-{i:02d}" for i in range(1, 8)), "au-01", "au-02")
FIELDS = (
    "condition",
    "relative_path",
    "bytes",
    "status",
    "error_marker",
    "missing_fields",
    "admission_decision",
)
METADATA_FIELDS = {
    "condition_id",
    "case_id",
    "run_number",
    "model_id",
    "harness",
    "temperature",
    "started_at",
    "ended_at",
    "endpoint",
}
MAX_ENTRIES = 2000
LEGACY_TRACKS = (
    "eval-case-collection_20260225",
    "eval-pilot-calibration_20260225",
    "eval-scoring_20260225",
    "eval-analysis_20260225",
    "eval-blocker-remediation_20260803",
    "eval-data-collection_20260225",
    *(f"eval-run-H{i}_20260225" for i in range(9)),
)
SOURCE_ROOTS = (
    "conductor/archive/eval-protocol_20260225",
    "evaluation/protocol",
    "evaluation/datasets",
    "evaluation/analysis",
    "evaluation/prospective/prospective-agent-text-20260830",
    *(f"conductor/tracks/{name}" for name in LEGACY_TRACKS),
    *(f"evaluation/results/{name}" for name in CONDITION_TREES),
)


def expected_slots() -> list[str]:
    """Project the pinned Phase 4 design, not a count of observed executions."""
    return [
        f"H{condition}/{case}/run-{run}"
        for condition in range(9)
        for case in CASES
        for run in range(1, 2 if condition == 8 else 4)
    ]


def read_legacy_rows(data: bytes) -> list[dict[str, str]]:
    """Keep every reported row, rejecting ambiguous identities and malformed CSV."""
    if not data or len(data) > MAX_BYTES:
        raise ValueError("legacy_csv_size")
    try:
        reader = csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
        if tuple(next(reader)) != FIELDS:
            raise ValueError("legacy_csv_header")
        records: list[dict[str, str]] = []
        identities: set[tuple[str, str]] = set()
        for values in reader:
            if len(values) != len(FIELDS) or len(records) >= 500:
                raise ValueError("legacy_csv_shape_or_limit")
            row: dict[str, str] = dict(zip(FIELDS, values, strict=True))
            if row["condition"] not in {"H0", "H1"} or not re.fullmatch(
                r"[a-z0-9]+(?:-[a-z0-9]+)*\\run-[1-3]\\raw-transcript\.md",
                row["relative_path"],
            ):
                raise ValueError("legacy_csv_identity")
            if not re.fullmatch(r"[0-9]{1,10}", row["bytes"]):
                raise ValueError("legacy_csv_bytes")
            missing = row["missing_fields"].split(";")
            if (
                row["admission_decision"] != "not-admitted"
                or row["status"] not in {"error", "metadata-incomplete"}
                or row["error_marker"] != str(row["status"] == "error")
                or not set(missing) <= METADATA_FIELDS
                or len(missing) != len(set(missing))
            ):
                raise ValueError("legacy_csv_claims")
            identity = row["condition"], row["relative_path"]
            if identity in identities:
                raise ValueError("duplicate_legacy_record")
            identities.add(identity)
            records.append(row)
        return records
    except (UnicodeError, csv.Error, StopIteration) as exc:
        raise ValueError("invalid_legacy_csv") from exc


def describe_file(root: Path, relative: str) -> JsonObject:
    """Expose only availability, byte count and hash; never copy source content."""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", relative) or any(
        part in {".", ".."} for part in relative.split("/")
    ):
        raise ValueError("invalid_inventory_path")
    path = root.absolute().joinpath(*relative.split("/"))
    if any(part.is_symlink() for part in (path, *path.parents)):
        raise ValueError("symlink_inventory_path")
    if not path.exists():
        return {"path": relative, "availability": "missing"}
    if not path.is_file():
        raise ValueError("non_regular_inventory_path")
    # Empty scaffolds are inventory evidence too; the shared reader rejects them.
    data = b"" if path.stat().st_size == 0 else read_artifact_bytes(path)
    return {
        "path": relative,
        "availability": "present",
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def source_inventory(root: Path) -> list[JsonObject]:
    """List mandatory roots and any alternate historical trees within one bound."""
    root = root.absolute()
    roots = {root / relative for relative in SOURCE_ROOTS}
    visited = len(roots)
    if visited > MAX_ENTRIES:
        raise ValueError("inventory_entry_limit")

    def children(directory: Path) -> Iterator[Path]:
        nonlocal visited
        if any(part.is_symlink() for part in (directory, *directory.parents)):
            raise ValueError("symlink_inventory_path")
        with os.scandir(directory) as entries:
            for entry in entries:
                visited += 1
                if visited > MAX_ENTRIES:
                    raise ValueError("inventory_entry_limit")
                if entry.is_symlink():
                    raise ValueError("symlink_inventory_path")
                yield Path(entry.path)

    for directory in roots:
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError("invalid_inventory_directory")
    for parent, pattern in (
        (root / "conductor/tracks", r"eval-[A-Za-z0-9_-]+"),
        (root / "evaluation/results", r"H[0-9][A-Za-z0-9_-]*"),
    ):
        for path in children(parent):
            if re.fullmatch(pattern, path.name):
                if not path.is_dir():
                    raise ValueError("invalid_inventory_directory")
                roots.add(path)
    paths = {"evaluation/results/blinding-map.csv", "evaluation/benchmark/registry.json"}
    pending = list(roots)
    while pending:
        for path in children(pending.pop()):
            if path.is_dir():
                pending.append(path)
            else:
                paths.add(path.relative_to(root).as_posix())
    return [describe_file(root, path) for path in sorted(paths)]


def reconcile(root: Path = ROOT) -> JsonObject:
    """Index legacy reports without manufacturing execution, admission or labels."""
    root = root.absolute()
    for path, expected_digest in PINS.items():
        if hashlib.sha256(read_artifact_bytes(root / path)).hexdigest() != expected_digest:
            raise ValueError("legacy_design_pin_mismatch")
    expected = expected_slots()
    records: list[JsonObject] = []
    indexed: dict[str, int] = {}
    for number, row in enumerate(read_legacy_rows(read_artifact_bytes(root / CSV_PATH)), 2):
        relative = row["relative_path"].replace("\\", "/")
        key = f"{row['condition']}/{relative.rsplit('/', 1)[0]}"
        tree = CONDITION_TREES[int(row["condition"][1])]
        observed = describe_file(root, f"evaluation/results/{tree}/{relative}")
        records.append(
            {
                "csv_record_number": number,
                "reported": row,
                "canonical_slot": key if key in expected else None,
                "current_raw": observed,
                "reported_size_matches_current": (
                    observed.get("bytes") == int(row["bytes"])
                    if observed["availability"] == "present"
                    else None
                ),
                "admitted": False,
            }
        )
        if key in expected:
            indexed[key] = number
    sources = source_inventory(root)
    result_paths = [
        item for item in sources if str(item["path"]).startswith("evaluation/results/H")
    ]
    return {
        "schema_version": "1.0",
        "status": "legacy_provenance_inventory_only",
        "scope": "listed_working_tree_paths_not_external_custody",
        "study_unlocked": False,
        "admitted_observations": 0,
        "design_sources": PINS,
        "planned_slot_count": len(expected),
        "slots": [
            {
                "slot_id": key,
                "csv_record_number": indexed.get(key),
                "execution": "unverified",
                "admitted": False,
            }
            for key in expected
        ],
        "historical_records": records,
        "unmatched_record_numbers": [
            item["csv_record_number"] for item in records if item["canonical_slot"] is None
        ],
        "current_result_files": result_paths,
        "source_files": sources,
        "limitations": [
            "Planned slots are not observed attempts; unknown execution is not not-attempted.",
            "Reported CSV status and byte counts are historical assertions, not current observations.",
            "File presence and matching hashes do not establish authenticity, rights or eligibility.",
            "Alternate harness trees remain separate; H8P is not H8 human observation.",
            "No temporal labels, source spans, scores or decision-time packets are manufactured.",
            "All historical records remain unadmitted, including any byte-consistent template.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    try:
        result = reconcile(args.root)
    except OSError:
        print(
            json.dumps({"status": "blocked", "reason": "filesystem_error", "study_unlocked": False})
        )
        return 1
    except ValueError as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc), "study_unlocked": False}))
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover - thin entry point
    raise SystemExit(main())
