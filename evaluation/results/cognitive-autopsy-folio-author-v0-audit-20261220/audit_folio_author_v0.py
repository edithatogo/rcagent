"""Complete structural audit of the separately pinned author FOLIO v0.0 train file."""

from __future__ import annotations

import collections
import hashlib
import json
import os
import pathlib
import sys
from collections.abc import Iterable

from tools.evaluation_preflight import unique_object_pairs
from tools.json_shapes import JsonObject, is_array, is_object

ERROR = "invalid pinned author FOLIO v0.0 training input"
EXPECTED_BYTES = 787496
EXPECTED_ROWS = 1004
EXPECTED_SHA256 = "008d34b750d31fa7f014e953228adf4db81ec34bbda9e7f67c96c60438d1e6b2"
EXPECTED_GIT_BLOB = "6b199ee52af24a6e74fda22f87760a8647c9dbbd"
REPOSITORY_ROOT = pathlib.Path(__file__).resolve().parents[3]
FIELDS = {
    "premises",
    "premises-FOL",
    "conclusion",
    "label",
    "story_id",
    "example_id",
    "source",
}
LABELS = ("True", "False", "Unknown")
SOURCES = ("hyb", "wiki")


def canonical(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def read_pinned(path: pathlib.Path) -> bytes:
    try:
        if path.stat().st_size != EXPECTED_BYTES:
            raise ValueError(ERROR)
        with path.open("rb") as stream:
            payload = stream.read(EXPECTED_BYTES + 1)
    except OSError:
        raise ValueError(ERROR) from None
    if len(payload) != EXPECTED_BYTES or hashlib.sha256(payload).hexdigest() != EXPECTED_SHA256:
        raise ValueError(ERROR)
    if (
        hashlib.sha1(
            b"blob " + str(len(payload)).encode() + b"\0" + payload, usedforsecurity=False
        ).hexdigest()
        != EXPECTED_GIT_BLOB
    ):
        raise ValueError(ERROR)
    return payload


def _text(value: object) -> str:
    if type(value) is not str or len(value) > 100000:
        raise ValueError(ERROR)
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise ValueError(ERROR) from None
    return value


def _texts(value: object) -> list[str]:
    if not is_array(value) or type(value) is not list or len(value) > 128:
        raise ValueError(ERROR)
    return [_text(item) for item in value]


def _identifier(value: object) -> int:
    if type(value) is not int or not -(2**63) <= value < 2**63:
        raise ValueError(ERROR)
    return value


def _duplicates(groups: Iterable[list[int]]) -> dict[str, int]:
    sizes = [len(group) for group in groups if len(group) > 1]
    return {"groups": len(sizes), "rows": sum(sizes)}


def audit_payload(payload: bytes) -> tuple[JsonObject, bytes]:
    """Retain every valid native row; labels and formulas are never solved or repaired."""
    if not payload or len(payload) > EXPECTED_BYTES:
        raise ValueError(ERROR)
    lines = payload.splitlines(keepends=True)
    if not 0 < len(lines) <= EXPECTED_ROWS:
        raise ValueError(ERROR)
    counts: collections.Counter[str] = collections.Counter()
    labels: collections.Counter[str] = collections.Counter()
    sources: collections.Counter[str] = collections.Counter()
    examples: collections.defaultdict[int, list[int]] = collections.defaultdict(list)
    example_contents: collections.defaultdict[int, set[str]] = collections.defaultdict(set)
    stories: collections.defaultdict[int, list[int]] = collections.defaultdict(list)
    story_premises: collections.defaultdict[int, set[str]] = collections.defaultdict(set)
    story_formulas: collections.defaultdict[int, set[str]] = collections.defaultdict(set)
    story_sources: collections.defaultdict[int, set[str]] = collections.defaultdict(set)
    exact_rows: collections.defaultdict[str, list[int]] = collections.defaultdict(list)
    predictors: collections.defaultdict[str, list[int]] = collections.defaultdict(list)
    predictor_labels: collections.defaultdict[str, set[str]] = collections.defaultdict(set)
    predictor_references: collections.defaultdict[str, set[str]] = collections.defaultdict(set)
    predictor_stories: collections.defaultdict[str, set[int]] = collections.defaultdict(set)
    premise_stories: collections.defaultdict[str, set[int]] = collections.defaultdict(set)
    inventory: list[JsonObject] = []
    for index, line in enumerate(lines, 1):
        try:
            item: object = json.loads(line.decode("utf-8"), object_pairs_hook=unique_object_pairs)
        except (UnicodeError, ValueError, RecursionError):
            raise ValueError(ERROR) from None
        if not is_object(item) or type(item) is not dict or set(item) != FIELDS:
            raise ValueError(ERROR)
        premises = _texts(item["premises"])
        formulas = _texts(item["premises-FOL"])
        conclusion = _text(item["conclusion"])
        label = _text(item["label"])
        source = _text(item["source"])
        example = _identifier(item["example_id"])
        story = _identifier(item["story_id"])
        counts["premise_slots"] += len(premises)
        counts["formal_premise_slots"] += len(formulas)
        counts["rows_matching_cardinality"] += len(premises) == len(formulas)
        counts["rows_mismatching_cardinality"] += len(premises) != len(formulas)
        counts["empty_premise_rows"] += not premises
        counts["empty_formal_premise_rows"] += not formulas
        counts["blank_premise_slots"] += sum(not text.strip() for text in premises)
        counts["blank_formal_premise_slots"] += sum(not text.strip() for text in formulas)
        counts["blank_conclusion_rows"] += not conclusion.strip()
        counts["negative_example_id_rows"] += example < 0
        counts["negative_story_id_rows"] += story < 0
        counts["unknown_label_rows"] += label not in LABELS
        counts["unknown_source_category_rows"] += source not in SOURCES
        labels[label] += 1
        sources[source] += 1
        row_hash = digest(item)
        premise_hash = digest(premises)
        formula_hash = digest(formulas)
        predictor_hash = digest({"premises": premises, "conclusion": conclusion})
        reference_hash = digest({"label": label, "premises-FOL": formulas})
        examples[example].append(index)
        example_contents[example].add(row_hash)
        stories[story].append(index)
        story_premises[story].add(premise_hash)
        story_formulas[story].add(formula_hash)
        story_sources[story].add(source)
        exact_rows[row_hash].append(index)
        predictors[predictor_hash].append(index)
        predictor_labels[predictor_hash].add(label)
        predictor_references[predictor_hash].add(reference_hash)
        predictor_stories[predictor_hash].add(story)
        premise_stories[premise_hash].add(story)
        inventory.append(
            {
                "source_line": index,
                "source_line_sha256": hashlib.sha256(line).hexdigest(),
                "native_row_sha256": row_hash,
                "example_id_sha256": digest(example),
                "story_id_sha256": digest(story),
                "natural_input_sha256": predictor_hash,
                "reference_sha256": reference_hash,
                "premise_sha256": premise_hash,
            }
        )
    shared = [group for group in premise_stories.values() if len(group) > 1]
    shared_stories: set[int] = set()
    for group in shared:
        shared_stories.update(group)
    example_duplicates = _duplicates(examples.values())
    predictor_duplicates = _duplicates(predictors.values())
    inventory_bytes = b"".join(canonical(item) + b"\n" for item in inventory)
    report: JsonObject = {
        "schema_version": "folio-author-v0-train-structural-audit-1.0",
        "source_rows": len(lines),
        "source_lines": len(lines),
        "payload_bytes": len(payload),
        "payload_sha256": hashlib.sha256(payload).hexdigest(),
        "native_fields": sorted(FIELDS),
        "label_counts": {label: labels[label] for label in LABELS},
        "source_category_counts": {source: sources[source] for source in SOURCES},
        **dict(counts),
        "missing_conclusion_fol_rows": len(lines),
        "example_ids": {
            "distinct": len(examples),
            "duplicate_groups": example_duplicates["groups"],
            "duplicate_rows": example_duplicates["rows"],
            "conflicting_content_groups": sum(
                len(group) > 1 for group in example_contents.values()
            ),
        },
        "declared_stories": {
            "groups": len(stories),
            "rows": len(lines),
            "size_histogram": {
                str(size): number
                for size, number in sorted(
                    collections.Counter(len(group) for group in stories.values()).items()
                )
            },
            "premise_variant_groups": sum(len(group) > 1 for group in story_premises.values()),
            "formal_premise_variant_groups": sum(
                len(group) > 1 for group in story_formulas.values()
            ),
            "mixed_source_groups": sum(len(group) > 1 for group in story_sources.values()),
        },
        "exact_row_duplicates": _duplicates(exact_rows.values()),
        "distinct_natural_inputs": len(predictors),
        "exact_predictor_duplicates": {
            **predictor_duplicates,
            "conflicting_label_groups": sum(len(group) > 1 for group in predictor_labels.values()),
            "reference_variant_groups": sum(
                len(group) > 1 for group in predictor_references.values()
            ),
            "cross_story_groups": sum(len(group) > 1 for group in predictor_stories.values()),
        },
        "exact_premises_shared_across_stories": {
            "groups": len(shared),
            "story_ids": len(shared_stories),
        },
        "inventory": {
            "rows": len(inventory),
            "bytes": len(inventory_bytes),
            "sha256": hashlib.sha256(inventory_bytes).hexdigest(),
            "raw_text_included": False,
            "individual_records_public": False,
        },
        "duplicate_equality": "Exact parsed native values with canonical JSON key order; source line hashes preserve original bytes. No text, whitespace or Unicode normalization.",
        "story_grouping": "Native declared story_id only; group variants and shared premises are reported without merging, repair or independent family qualification.",
        "readme_schema_difference": "Pinned README describes conclusion-FOL, but the selected native seven-field file has no such field. No formula is invented.",
        "source_identity_verified": False,
        "formalization_truth_verified": False,
        "declared_story_ids_verified_as_independent_families": False,
        "collection_admitted": False,
        "evaluation_admitted": False,
        "execution": {"model_calls": 0, "solver_calls": 0, "heldout_files_read": 0},
    }
    return report, inventory_bytes


def write_outputs(destination: pathlib.Path, inventory: bytes, report: bytes) -> None:
    if destination.resolve().is_relative_to(REPOSITORY_ROOT):
        raise ValueError("audit output must stay outside the repository")
    destination.mkdir(mode=0o700, exist_ok=False)
    for name, payload in (("inventory.jsonl", inventory), ("audit.json", report)):
        descriptor = os.open(destination / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)


def main() -> None:
    if len(sys.argv) != 3:
        raise ValueError(ERROR)
    source, destination = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    if source.resolve().is_relative_to(REPOSITORY_ROOT):
        raise ValueError(ERROR)
    payload = read_pinned(source)
    report, inventory = audit_payload(payload)
    if report["source_rows"] != EXPECTED_ROWS:
        raise ValueError(ERROR)
    read_pinned(source)
    report["source_identity_verified"] = True
    report["source_bytes_unchanged_after_audit"] = True
    report["source_revision"] = "5d7bb84c7edab3fb358e057d2807f19cf5cf5e2d"
    report["source_path"] = "data/v0.0/folio-train.jsonl"
    report["source_git_blob_oid"] = EXPECTED_GIT_BLOB
    report["audit_script_sha256"] = hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
    write_outputs(destination, inventory, canonical(report) + b"\n")
    print(json.dumps(report, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
