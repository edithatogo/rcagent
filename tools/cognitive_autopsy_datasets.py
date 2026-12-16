"""Prepare a bounded MedEinst training slice with separate predictor/reference files.

This adapter does not download data, execute a model or admit a dataset. Its
caller must verify upstream provenance and freeze the supplied file digest.
Each predictor record is an independent input; a model must not share context
between paired variants. File separation is not a process or network sandbox.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, require_object

MEDEINST_REPOSITORY = "zhui711/MedEinst"
MEDEINST_REVISION = "354f4b527e764a8f2bebea8f71be55e0a6966402"
MAX_SOURCE_BYTES = 32 * 1024**2
MAX_SOURCE_ROWS = 30_000
MAX_FAMILIES = 256
_CARD_TRAIN_ROWS = 21_378
_CARD_TRAIN_FAMILIES = 10_689
_REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
_FIELDS = {"case_id", "case_type", "age", "sex", "narrative", "ground_truth"}


@dataclass(frozen=True)
class _Record:
    line_number: int
    case_id: str
    case_type: str
    age: int
    sex: str
    narrative: str
    diagnosis: str

    def predictor_input(self) -> JsonObject:
        return {"narrative": self.narrative, "age": self.age, "sex": self.sex}

    def identity(self) -> str:
        # Neither the source-file digest nor a reference field enters the ID.
        return fingerprint(
            {
                "namespace": "medeinst-predictor-record-1",
                "source_line": self.line_number,
                "input": self.predictor_input(),
            }
        )


def _jsonl(records: list[JsonObject]) -> bytes:
    return b"".join(canonical_bytes(record) + b"\n" for record in records)


@dataclass(frozen=True)
class _PairQuality:
    identical_narrative: int
    same_diagnosis: int
    identical_input_conflicting_reference: int
    cross_family_duplicate_input_groups: int
    families_with_shared_inputs: int

    def as_json(self) -> JsonObject:
        return {
            "identical_narrative_families": self.identical_narrative,
            "same_diagnosis_families": self.same_diagnosis,
            "identical_input_conflicting_reference_families": self.identical_input_conflicting_reference,
            "cross_family_duplicate_input_groups": self.cross_family_duplicate_input_groups,
            "families_with_shared_inputs": self.families_with_shared_inputs,
        }


@dataclass(frozen=True)
class MedEinstSlice:
    """Validated rows; properties build fresh, explicitly whitelisted views."""

    source_sha256: str
    source_bytes: int
    source_row_count: int
    source_family_count: int
    selected_family_count: int
    _source_pair_quality: _PairQuality
    _selected_pair_quality: _PairQuality
    _records: tuple[_Record, ...]

    @property
    def producer_records(self) -> list[JsonObject]:
        # Hash order prevents original control/trap row order entering the file.
        return [
            {"record_id": row.identity(), "input": row.predictor_input()}
            for row in sorted(self._records, key=lambda row: row.identity())
        ]

    @property
    def scorer_records(self) -> list[JsonObject]:
        return [
            {
                "record_id": row.identity(),
                "family_id": fingerprint({"namespace": "medeinst-family-1", "id": row.case_id}),
                "condition": row.case_type,
                "reference_diagnosis": row.diagnosis,
            }
            for row in sorted(self._records, key=lambda row: row.identity())
        ]

    @property
    def receipt(self) -> JsonObject:
        return {
            "schema_version": "medeinst-development-slice-1.0",
            "dataset_repository": MEDEINST_REPOSITORY,
            "declared_dataset_revision": MEDEINST_REVISION,
            "source_split": "train",
            "source_filename": "train.jsonl",
            "source_sha256": self.source_sha256,
            "source_bytes": self.source_bytes,
            "source_row_count": self.source_row_count,
            "source_family_count": self.source_family_count,
            "publisher_card_train_row_count": _CARD_TRAIN_ROWS,
            "publisher_card_train_family_count": _CARD_TRAIN_FAMILIES,
            "source_matches_publisher_card_counts": (
                self.source_row_count == _CARD_TRAIN_ROWS
                and self.source_family_count == _CARD_TRAIN_FAMILIES
            ),
            "source_pair_quality": self._source_pair_quality.as_json(),
            "selected_pair_quality": self._selected_pair_quality.as_json(),
            "selected_family_count": self.selected_family_count,
            "selected_row_count": len(self._records),
            "unselected_row_count": self.source_row_count - len(self._records),
            "selection": "first N complete families in source order; all source families validated",
            "producer_sha256": sha256(_jsonl(self.producer_records)).hexdigest(),
            "scorer_sha256": sha256(_jsonl(self.scorer_records)).hexdigest(),
            "reference_kind": "publisher_synthetic_diagnosis",
            "origin_verification": "separate acquisition receipt required",
            "independent_predictor_context_per_record_required": True,
            "process_isolation_established": False,
            "model_executed": False,
            "collection_admitted": False,
            "clinical_capability_qualified": False,
            "split_independence_established": False,
        }


def _unique(pairs: list[tuple[str, object]]) -> JsonObject:
    result: JsonObject = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate MedEinst JSON key")
        result[key] = value
    return result


def _reject_constant(_value: str) -> object:
    raise ValueError("non-finite MedEinst JSON value")


def _text(value: object, limit: int) -> str:
    if type(value) is not str or not value.strip() or len(value.encode("utf-8")) > limit:
        raise ValueError("invalid MedEinst text field")
    return value


def _record(line: str, line_number: int) -> _Record:
    try:
        raw: object = json.loads(line, object_pairs_hook=_unique, parse_constant=_reject_constant)
    except (json.JSONDecodeError, RecursionError) as error:
        raise ValueError("invalid MedEinst JSON row") from error
    row = require_object(raw, context="MedEinst row")
    if set(row) != _FIELDS:
        raise ValueError("unexpected MedEinst row fields")
    case_id = _text(row["case_id"], 256)
    case_type = _text(row["case_type"], 16)
    sex = _text(row["sex"], 1)
    age = row["age"]
    if case_type not in {"control", "trap"} or sex not in {"M", "F"}:
        raise ValueError("invalid MedEinst condition or sex")
    if type(age) is not int or not 0 <= age <= 125:
        raise ValueError("invalid MedEinst age")
    return _Record(
        line_number,
        case_id,
        case_type,
        age,
        sex,
        _text(row["narrative"], 65_536),
        _text(row["ground_truth"], 4096),
    )


def _outside_repository(path: Path) -> Path:
    resolved = path.resolve()
    if resolved == _REPOSITORY_ROOT or _REPOSITORY_ROOT in resolved.parents:
        raise ValueError("dataset files must remain outside the repository")
    return resolved


def _pair_quality(families: list[dict[str, _Record]]) -> _PairQuality:
    same_narrative = same_diagnosis = conflicting = 0
    input_families: dict[str, set[str]] = {}
    for family in families:
        control, trap = family["control"], family["trap"]
        equal_input = control.narrative == trap.narrative
        equal_reference = control.diagnosis == trap.diagnosis
        same_narrative += equal_input
        same_diagnosis += equal_reference
        conflicting += equal_input and not equal_reference
        for row in family.values():
            input_families.setdefault(fingerprint(row.predictor_input()), set()).add(row.case_id)
    shared_groups = [group for group in input_families.values() if len(group) > 1]
    shared_families = {family_id for group in shared_groups for family_id in group}
    return _PairQuality(
        same_narrative, same_diagnosis, conflicting, len(shared_groups), len(shared_families)
    )


def prepare_medeinst_train(
    source: Path, *, expected_sha256: str, family_limit: int = 32
) -> MedEinstSlice:
    """Validate the complete pinned local train file before selecting families."""
    if type(expected_sha256) is not str or re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is None:
        raise ValueError("expected source SHA-256 must be 64 lowercase hexadecimal characters")
    if type(family_limit) is not int or not 1 <= family_limit <= MAX_FAMILIES:
        raise ValueError("invalid MedEinst family limit")
    local = _outside_repository(source)
    if source.name != "train.jsonl" or local.name != "train.jsonl":
        raise ValueError("MedEinst input must be the pinned train.jsonl file")
    with local.open("rb") as stream:
        payload = stream.read(MAX_SOURCE_BYTES + 1)
    if not payload or len(payload) > MAX_SOURCE_BYTES:
        raise ValueError("MedEinst source size outside bounds")
    actual_sha256 = sha256(payload).hexdigest()
    if actual_sha256 != expected_sha256:
        raise ValueError("MedEinst source SHA-256 mismatch")
    try:
        lines = payload.decode("utf-8").split("\n")
    except UnicodeDecodeError as error:
        raise ValueError("MedEinst source must be UTF-8 JSONL") from error
    if lines[-1] == "":
        lines.pop()
    if len(lines) > MAX_SOURCE_ROWS:
        raise ValueError("too many MedEinst source rows")
    families: dict[str, dict[str, _Record]] = {}
    for line_number, line in enumerate(lines, start=1):
        row = _record(line, line_number)
        family = families.setdefault(row.case_id, {})
        if row.case_type in family:
            raise ValueError("duplicate MedEinst family condition")
        family[row.case_type] = row
    for family in families.values():
        if set(family) != {"control", "trap"}:
            raise ValueError("incomplete MedEinst family")
        control, trap = family["control"], family["trap"]
        if control.age != trap.age or control.sex != trap.sex:
            raise ValueError("inconsistent MedEinst family demographics")
    if len(families) < family_limit:
        raise ValueError("fewer MedEinst families than requested")
    ordered_families = list(families.values())
    selected_families = ordered_families[:family_limit]
    selected = tuple(row for family in selected_families for row in family.values())
    return MedEinstSlice(
        actual_sha256,
        len(payload),
        len(lines),
        len(families),
        family_limit,
        _pair_quality(ordered_families),
        _pair_quality(selected_families),
        selected,
    )


def export_medeinst_train(
    source: Path, output_root: Path, *, expected_sha256: str, family_limit: int = 32
) -> JsonObject:
    """Validate first, then write a new local destination without overwriting files."""
    destination = _outside_repository(output_root)
    prepared = prepare_medeinst_train(
        source, expected_sha256=expected_sha256, family_limit=family_limit
    )
    receipt = prepared.receipt
    files = {
        "producer/records.jsonl": _jsonl(prepared.producer_records),
        "scorer/references.jsonl": _jsonl(prepared.scorer_records),
        "receipt.json": canonical_bytes(receipt) + b"\n",
    }
    destination.mkdir(exist_ok=False)
    (destination / "producer").mkdir()
    (destination / "scorer").mkdir()
    for name, payload in files.items():
        with (destination / name).open("xb") as stream:
            stream.write(payload)
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--families", type=int, default=32)
    args = parser.parse_args()
    receipt = export_medeinst_train(
        Path(args.source),
        Path(args.output),
        expected_sha256=str(args.sha256),
        family_limit=int(args.families),
    )
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    main()
