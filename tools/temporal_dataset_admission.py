"""Audit a frozen local CS1 corpus and expose complete training families only.

This is a dataset adapter, not a temporal reasoner. The caller separately verifies
upstream origin/licence and freezes file digests. No download or model call occurs.
Raw corpus files and derived predictor/reference records must stay outside Git.
"""

from __future__ import annotations

import csv
import io
import math
import re
import unicodedata
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject

REPOSITORY = "kunalkukreja21/temporal-expressions-evaluation-lm"
REVISION = "384ebf53ed5b4c53cc035c5f48d4d4693c06c509"
MAX_SOURCE_BYTES = 16 * 1024**2
MAX_SOURCE_ROWS = 100_000
MAX_TEMPLATES = 256
_ROOT = Path(__file__).resolve().parents[1]
_TEST_TEMPLATES = frozenset(
    (20, 21, 22, 23, 24, 25, 40, 41, 42, 43, 44, 45, 50, 53, 55, 61, 67, 69)
)
_FILES = ("templates.csv", "cs1_train.csv", "cs1_test.csv")
_TEMPLATE_FIELDS = (
    "Forward Past Template",
    "Backward Past Template",
    "Occurrence Past",
    "Forward Future Template",
    "Backward Future Template",
    "Occurrence Future",
    "Duration",
    "Spread I",
    "Spread II",
    "Duration Template",
)
_ROW_FIELDS = ("", "Premise", "Hypothesis", "Label", "Time Diff", "Type", "Prem Fixed", "Temp Type")
_ROLES = frozenset(("Forward Past", "Backward Past", "Forward Future", "Backward Future"))


def _normal(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split()).casefold()


def _csv_rows(payload: bytes, fields: tuple[str, ...], limit: int) -> list[dict[str, str]]:
    try:
        reader = csv.reader(io.StringIO(payload.decode("utf-8"), newline=""), strict=True)
        if tuple(next(reader, ())) != fields:
            raise ValueError("invalid temporal NLI CSV header")
        result: list[dict[str, str]] = []
        for row in reader:
            if len(result) >= limit or len(row) != len(fields) or any(len(s) > 4096 for s in row):
                raise ValueError("invalid temporal NLI CSV row shape or budget")
            result.append(dict(zip(fields, row, strict=True)))
    except (UnicodeDecodeError, csv.Error) as error:
        raise ValueError("invalid temporal NLI CSV encoding or syntax") from error
    if not result:
        raise ValueError("empty temporal NLI CSV")
    return result


def template_family(
    premise: str, hypothesis: str, role: str, templates: list[dict[str, str]]
) -> int | None:
    """Return one exact original template row; ambiguity remains unresolved."""
    matches: list[int] = []
    for index, template in enumerate(templates):
        text = template.get(f"{role} Template", "")
        if not text:
            continue
        if role.startswith("Forward"):
            matched = all(value.startswith(text + " ") for value in (premise, hypothesis))
        else:
            matched = all(value.endswith(", " + text + ".") for value in (premise, hypothesis))
        if matched:
            matches.append(index)
    return matches[0] if len(matches) == 1 else None


@dataclass(frozen=True)
class _Record:
    partition: str
    source_index: int
    premise: str
    hypothesis: str
    label: str
    family: int | None

    def input(self) -> JsonObject:
        return {"premise": self.premise, "hypothesis": self.hypothesis}

    def identity(self) -> str:
        return fingerprint(
            {
                "namespace": "temporal-nli-ordering-input-1",
                "source_index": self.source_index,
                "input": self.input(),
            }
        )

    def input_hash(self) -> str:
        return fingerprint(
            {"premise": _normal(self.premise), "hypothesis": _normal(self.hypothesis)}
        )

    def source_hash(self) -> str:
        return sha256(_normal(self.premise).encode()).hexdigest()

    def family_identity(self) -> str | None:
        return (
            None
            if self.family is None
            else fingerprint(
                {"namespace": "temporal-nli-cs1-template-1", "template_index": self.family}
            )
        )


@dataclass(frozen=True)
class TemporalNliSlice:
    """Validated development selection, with labels excluded from predictor views."""

    _summary: JsonObject
    _records: tuple[_Record, ...]
    _audit: tuple[JsonObject, ...]

    @property
    def receipt(self) -> JsonObject:
        return deepcopy(self._summary)

    @property
    def audit_records(self) -> list[JsonObject]:
        return deepcopy(list(self._audit))

    @property
    def producer_records(self) -> list[JsonObject]:
        return [{"record_id": row.identity(), "input": row.input()} for row in self._records]

    @property
    def scorer_records(self) -> list[JsonObject]:
        return [
            {
                "record_id": row.identity(),
                "family_id": row.family_identity(),
                "reference_label": row.label,
            }
            for row in self._records
        ]


def _records(payload: bytes, partition: str, templates: list[dict[str, str]]) -> list[_Record]:
    result: list[_Record] = []
    indices: set[int] = set()
    for row in _csv_rows(payload, _ROW_FIELDS, MAX_SOURCE_ROWS):
        try:
            difference = float(row["Time Diff"])
        except ValueError as error:
            raise ValueError("invalid temporal NLI row") from error
        if (
            not re.fullmatch(r"0|[1-9][0-9]{0,8}", row[""])
            or not row["Premise"].strip()
            or not row["Hypothesis"].strip()
            or row["Label"] not in {"Entailment", "Contradiction", "Neutral"}
            or not math.isfinite(difference)
            or difference < 0
            or not row["Type"].strip()
            or row["Prem Fixed"] not in {"True", "False"}
            or row["Temp Type"] not in _ROLES
        ):
            raise ValueError("invalid temporal NLI row")
        index = int(row[""])
        if index in indices:
            raise ValueError("duplicate temporal NLI row identity")
        indices.add(index)
        result.append(
            _Record(
                partition,
                index,
                row["Premise"],
                row["Hypothesis"],
                row["Label"],
                template_family(row["Premise"], row["Hypothesis"], row["Temp Type"], templates),
            )
        )
    return result


def prepare_temporal_nli_ordering(
    source_directory: Path, *, expected_sha256: dict[str, str], family_limit: int = 4
) -> TemporalNliSlice:
    """Audit every frozen source row before selecting complete training families."""
    if type(family_limit) is not int or not 1 <= family_limit <= MAX_TEMPLATES:
        raise ValueError("invalid family limit")
    if type(expected_sha256) is not dict or set(expected_sha256) != set(_FILES):
        raise ValueError("invalid temporal NLI source digest inventory")
    payloads: dict[str, bytes] = {}
    for name in _FILES:
        digest = expected_sha256[name]
        if type(digest) is not str or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            raise ValueError("invalid temporal NLI source digest")
        path = (source_directory / name).resolve()
        if path == _ROOT or _ROOT in path.parents:
            raise ValueError("temporal NLI corpus files must remain outside the repository")
        with path.open("rb") as stream:
            payload = stream.read(MAX_SOURCE_BYTES + 1)
        if not payload or len(payload) > MAX_SOURCE_BYTES:
            raise ValueError("temporal NLI source size outside bounds")
        if sha256(payload).hexdigest() != digest:
            raise ValueError("source SHA-256 mismatch")
        payloads[name] = payload
    templates = _csv_rows(payloads["templates.csv"], _TEMPLATE_FIELDS, MAX_TEMPLATES)
    if len(templates) <= max(_TEST_TEMPLATES):
        raise ValueError("temporal NLI template inventory omits published test families")
    partitions = {
        name: _records(payloads[f"cs1_{name}.csv"], name, templates) for name in ("train", "test")
    }
    all_rows = partitions["train"] + partitions["test"]
    families = {
        name: {row.family for row in rows if row.family is not None}
        for name, rows in partitions.items()
    }
    sources = {name: {row.source_hash() for row in rows} for name, rows in partitions.items()}
    inputs = {name: {row.input_hash() for row in rows} for name, rows in partitions.items()}
    labels: dict[str, set[str]] = {}
    for row in all_rows:
        labels.setdefault(row.input_hash(), set()).add(row.label)
    conflicting = {key for key, values in labels.items() if len(values) > 1}
    unresolved = {
        name: sum(row.family is None for row in rows) for name, rows in partitions.items()
    }
    wrong = sum(
        row.family is not None and ((row.family in _TEST_TEMPLATES) != (row.partition == "test"))
        for row in all_rows
    )
    cross_family = families["train"] & families["test"]
    cross_source = sources["train"] & sources["test"]
    cross_input = inputs["train"] & inputs["test"]
    admitted = not (
        sum(unresolved.values())
        or wrong
        or conflicting
        or cross_family
        or cross_source
        or cross_input
    )
    selected_families = (
        tuple(dict.fromkeys(row.family for row in partitions["train"]))[:family_limit]
        if admitted
        else ()
    )
    selected = tuple(row for row in partitions["train"] if row.family in selected_families)
    audit: tuple[JsonObject, ...] = tuple(
        {
            "record_id": row.identity(),
            "partition": row.partition,
            "source_index": row.source_index,
            "input_sha256": row.input_hash(),
            "source_sha256": row.source_hash(),
            "family_id": row.family_identity(),
            "conflicting_reference": row.input_hash() in conflicting,
            "template_resolved": row.family is not None,
        }
        for row in all_rows
    )
    summary: JsonObject = {
        "schema_version": "temporal-nli-ordering-admission-1.0",
        "declared_repository": REPOSITORY,
        "declared_revision": REVISION,
        "origin_verification": "separate acquisition receipt required",
        "source_sha256": dict(expected_sha256),
        "source_bytes": {name: len(value) for name, value in payloads.items()},
        "source_row_counts": {name: len(rows) for name, rows in partitions.items()},
        "source_family_counts": {name: len(values) for name, values in families.items()},
        "template_count": len(templates),
        "duplicate_input_rows": {
            name: len(rows) - len(inputs[name]) for name, rows in partitions.items()
        },
        "unresolved_template_rows": unresolved,
        "wrong_partition_row_count": wrong,
        "cross_partition_family_count": len(cross_family),
        "cross_partition_source_count": len(cross_source),
        "cross_partition_input_count": len(cross_input),
        "conflicting_reference_input_count": len(conflicting),
        "structural_development_slice_admitted": admitted,
        "admission_scope": "structural only; separate authenticated acquisition and rights receipt required",
        "selected_family_count": len(selected_families),
        "selected_row_count": len(selected),
        "selection": "first complete training families in source order after whole-source audit",
        "grouping": "original template row across forward/backward and past/future variants; exact normalised source/input audit",
        "shared_generator": True,
        "template_grouping_proves_generator_independence": False,
        "clinical_qualification": False,
        "model_executed": False,
        "held_out_qualification": False,
        "test_label_exposure": "read by admission audit; no model evaluation",
        "recipient_availability_labels": False,
        "documentation_time_labels": False,
        "patient_groups": None,
        "near_duplicate_independence": "not established",
        "pretraining_contamination": "unknown",
        "audit_sha256": sha256(b"".join(canonical_bytes(row) + b"\n" for row in audit)).hexdigest(),
    }
    return TemporalNliSlice(summary, selected, audit)
