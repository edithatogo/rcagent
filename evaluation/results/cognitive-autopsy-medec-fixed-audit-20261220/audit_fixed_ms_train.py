"""Bounded aggregate audit of the pinned corrected MEDEC-MS train release.

Reference and candidate-family checks adapt the original-author audit in PR #300,
blob 1764a539f069adfb22117f5d00d877dacb061a1d. The adapter preserves text,
maps declared bool/int columns to the prior check representation, and uses the
mirror's explicit numbered-pipe grammar. Candidate families are not gold labels.
"""

from __future__ import annotations

import collections
import hashlib
import json
import os
import pathlib
import re
import sys
import unicodedata
from typing import cast

from tools.json_shapes import JsonObject, is_array, is_object

ERROR = "invalid pinned corrected MEDEC-MS training source"
EXPECTED_BYTES = 1895954
EXPECTED_SHA256 = "6eace2976083541c6a13b21af4c2a0230ee3d3c8191cd98444723bee47adcf34"
EXPECTED_ROWS = 2189
REPOSITORY_ROOT = pathlib.Path(__file__).resolve().parents[3]
COLUMNS = [
    "text_id",
    "text",
    "sentences",
    "error_flag",
    "error_type",
    "error_sentence_id",
    "error_sentence",
    "corrected_sentence",
    "corrected_text",
]
PRIOR_COLUMNS = [
    "Text ID",
    "Text",
    "Sentences",
    "Error Flag",
    "Error Type",
    "Error Sentence ID",
    "Error Sentence",
    "Corrected Sentence",
    "Corrected Text",
]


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
    return payload


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def audit_rows(values: object) -> tuple[JsonObject, list[dict[str, str | int]]]:
    if not is_array(values) or type(values) is not list or not 0 < len(values) <= EXPECTED_ROWS:
        raise ValueError(ERROR)
    chars = 0
    validated: list[JsonObject] = []
    for value in values:
        if not is_object(value) or type(value) is not dict or set(value) != set(COLUMNS):
            raise ValueError(ERROR)
        if (
            type(value["error_flag"]) is not bool
            or type(value["error_sentence_id"]) is not int
            or not -128 <= value["error_sentence_id"] <= 127
        ):
            raise ValueError(ERROR)
        for key in COLUMNS:
            if key in {"error_flag", "error_sentence_id"}:
                continue
            item = value[key]
            if type(item) is not str or not 0 < len(item) <= 100000:
                raise ValueError(ERROR)
            chars += len(item)
        if chars > 10000000:
            raise ValueError(ERROR)
        validated.append(value)
    # Every field outside the bool/int columns passed the native string checks above.
    rows: list[dict[str, str]] = [
        {
            target: ("1" if value[source] else "0")
            if source == "error_flag"
            else str(value[source])
            if source == "error_sentence_id"
            else cast("str", value[source])
            for source, target in zip(COLUMNS, PRIOR_COLUMNS, strict=True)
        }
        for value in validated
    ]
    expected_fields = PRIOR_COLUMNS
    labels = {"diagnosis", "management", "treatment", "pharmacotherapy", "causalOrganism"}
    counts: collections.Counter[str] = collections.Counter()
    flags: collections.Counter[str] = collections.Counter()
    types: collections.Counter[str] = collections.Counter()
    references: collections.defaultdict[str, set[str]] = collections.defaultdict(set)
    inputs: collections.defaultdict[str, list[int]] = collections.defaultdict(list)

    def digest(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    parents = [list(range(len(rows))), list(range(len(rows)))]
    seen: list[dict[str, int]] = [{}, {}]

    def root(parent: list[int], n: int) -> int:
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    def union(parent: list[int], a: int, b: int) -> None:
        a, b = root(parent, a), root(parent, b)
        if a != b:
            parent[max(a, b)] = min(a, b)

    for index, row in enumerate(rows):
        flag = row["Error Flag"]
        flags[flag] += 1
        types[row["Error Type"]] += 1
        counts["known_error_flags"] += flag in {"0", "1"}
        counts["integer_error_sentence_ids"] += bool(
            re.fullmatch("-?[0-9]+", row["Error Sentence ID"])
        )
        if flag == "0":
            counts["clean_reference_sentinel_rows"] += (
                all(
                    row[field] == "NA"
                    for field in [
                        "Error Type",
                        "Error Sentence",
                        "Corrected Sentence",
                        "Corrected Text",
                    ]
                )
                and row["Error Sentence ID"] == "-1"
            )
        elif flag == "1":
            counts["error_rows_known_type"] += row["Error Type"] in labels
            counts["error_rows_nonnegative_sentence_id"] += bool(
                re.fullmatch("[0-9]+", row["Error Sentence ID"])
            )
            counts["error_rows_all_reference_fields_present"] += all(
                row[field] != "NA"
                for field in ["Error Sentence", "Corrected Sentence", "Corrected Text"]
            )
            occurrences = row["Text"].count(row["Error Sentence"])
            counts["error_sentence_occurs_exactly_once_in_text"] += occurrences == 1
            counts["error_sentence_absent_from_text"] += occurrences == 0
            counts["error_sentence_occurs_multiple_times_in_text"] += occurrences > 1
            counts["corrected_sentence_occurs_in_corrected_text"] += (
                row["Corrected Sentence"] in row["Corrected Text"]
            )
            counts["error_sentence_differs_from_correction"] += (
                row["Error Sentence"] != row["Corrected Sentence"]
            )
            counts["text_differs_from_corrected_text"] += row["Text"] != row["Corrected Text"]
            counts["exact_one_replacement_reconstructs_corrected_text"] += (
                occurrences == 1
                and row["Text"].replace(row["Error Sentence"], row["Corrected Sentence"], 1)
                == row["Corrected Text"]
            )
        lines = row["Sentences"].splitlines()
        counts["rows_with_non_numbered_nonempty_lines"] += any(
            line.strip() and not re.match(r"^[0-9]+[ \t]+\|[ \t]+", line) for line in lines
        )
        counts["non_numbered_nonempty_lines"] += sum(
            bool(line.strip()) and not bool(re.match(r"^[0-9]+[ \t]+\|[ \t]+", line))
            for line in lines
        )
        markers = list(re.finditer(r"(?m)^([0-9]+)[ \t]+\|[ \t]+", row["Sentences"]))
        numbers = [int(m[1]) for m in markers]
        counts["rows_numbering_unique"] += len(numbers) == len(set(numbers))
        counts["rows_numbering_contiguous_from_zero"] += numbers == list(
            range(len(numbers))
        ) and bool(numbers)
        counts["rows_numbered_text_starts_at_zero"] += (
            bool(markers) and markers[0].start() == 0 and markers[0][1] == "0"
        )
        parsed = {
            int(m[1]): row["Sentences"][
                m.end() : (
                    markers[j + 1].start() if j + 1 < len(markers) else len(row["Sentences"])
                )
            ].strip()
            for j, m in enumerate(markers)
        }
        if flag == "1" and re.fullmatch("[0-9]+", row["Error Sentence ID"]):
            sid = int(row["Error Sentence ID"])
            counts["error_id_present_in_numbered_sentences"] += sid in parsed
            counts["error_reference_matches_numbered_body_after_outer_whitespace_strip"] += (
                parsed.get(sid) == row["Error Sentence"].strip()
            )
        text_hash = digest(row["Text"])
        inputs[text_hash].append(index)
        references[text_hash].add(
            hashlib.sha256(
                canonical(
                    {
                        key: row[key]
                        for key in expected_fields
                        if key not in {"Text ID", "Text", "Sentences"}
                    }
                )
            ).hexdigest()
        )
        texts = [row["Text"]] + (
            [row["Corrected Text"]] if flag == "1" and row["Corrected Text"] != "NA" else []
        )
        for kind, parent in enumerate(parents):
            for text in texts:
                key = digest(text if kind == 0 else " ".join(text.split()))
                if key in seen[kind]:
                    union(parent, index, seen[kind][key])
                else:
                    seen[kind][key] = index
    groups: list[dict[int, list[int]]] = []
    group_ids: list[dict[int, str]] = []
    for kind, parent in enumerate(parents):
        grouped: collections.defaultdict[int, list[int]] = collections.defaultdict(list)
        for index in range(len(rows)):
            grouped[root(parent, index)].append(index)
        groups.append(grouped)
        group_ids.append(
            {
                leader: hashlib.sha256(
                    canonical(
                        {
                            "namespace": "medec-fixed-ms-train-content-component-v1",
                            "normalization": "raw" if kind == 0 else "unicode-whitespace-collapse",
                            "row_text_id_hashes": sorted(
                                digest(rows[i]["Text ID"]) for i in members
                            ),
                        }
                    )
                ).hexdigest()
                for leader, members in grouped.items()
            }
        )
    inventory: list[dict[str, str | int]] = []
    for index, row in enumerate(rows):
        inventory.append(
            {
                "source_row": index + 1,
                "source_row_sha256": hashlib.sha256(canonical(values[index])).hexdigest(),
                "text_id_sha256": digest(row["Text ID"]),
                "raw_exact_content_component_sha256": group_ids[0][root(parents[0], index)],
                "whitespace_candidate_component_sha256": group_ids[1][root(parents[1], index)],
                "error_flag": int(row["Error Flag"]),
                "error_type": row["Error Type"],
            }
        )

    # Reference-derived candidate grouping is curation-only metadata.
    parent = list(range(len(rows)))
    sequences: list[list[tuple[int, str]]] = []
    masked: dict[str, int] = {}
    candidate_counts: collections.Counter[str] = collections.Counter()

    def find(n: int) -> int:
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    def context_union(a: int, b: int) -> None:
        a, b = find(a), find(b)
        if a != b:
            parent[max(a, b)] = min(a, b)

    def context_key(parts: list[str]) -> str:
        return hashlib.sha256(
            json.dumps(parts, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()

    for i, row in enumerate(rows):
        markers = list(re.finditer(r"(?m)^([0-9]+)[ \t]+\|[ \t]+", row["Sentences"]))
        parts = [
            (
                int(m[1]),
                " ".join(
                    row["Sentences"][
                        m.end() : (
                            markers[j + 1].start()
                            if j + 1 < len(markers)
                            else len(row["Sentences"])
                        )
                    ].split()
                ),
            )
            for j, m in enumerate(markers)
        ]
        sequences.append(parts)
        if row["Error Flag"] == "1":
            sid = int(row["Error Sentence ID"])
            context = [p for n, p in parts if n != sid]
            identity = context_key(context)
            if identity in masked:
                context_union(i, masked[identity])
                candidate_counts["error_error_context_links"] += 1
            else:
                masked[identity] = i
            replaced = row["Text"].replace(row["Error Sentence"], row["Corrected Sentence"], 1)
            if replaced != row["Corrected Text"]:
                candidate_counts["single_replacement_exact_mismatches"] += 1
                candidate_counts["mismatches_explained_by_whitespace_collapse"] += " ".join(
                    replaced.split()
                ) == " ".join(row["Corrected Text"].split())
                candidate_counts["mismatches_explained_by_nfkc_plus_whitespace"] += " ".join(
                    unicodedata.normalize("NFKC", replaced).split()
                ) == " ".join(unicodedata.normalize("NFKC", row["Corrected Text"]).split())
    candidate_counts["error_error_context_links"] += 0
    for i, row in enumerate(rows):
        if row["Error Flag"] == "0":
            matches: set[int] = set()
            values = [p for _n, p in sequences[i]]
            for removed in range(len(values)):
                identity = context_key(values[:removed] + values[removed + 1 :])
                if identity in masked:
                    matches.add(masked[identity])
            candidate_counts["clean_rows_with_masked_context_matches"] += bool(matches)
            candidate_counts["clean_rows_matching_multiple_error_contexts"] += len(matches) > 1
            for target in matches:
                context_union(i, target)
    context_groups: collections.defaultdict[int, list[int]] = collections.defaultdict(list)
    for i in range(len(rows)):
        context_groups[find(i)].append(i)
    summary: JsonObject = {
        "method": "Reference-derived candidate grouping: remove the labelled error sentence from each numbered error narrative; match the ordered whitespace-collapsed remaining sentence sequence to each possible one-sentence removal from clean narratives. Match shared error contexts too. No fuzzy/semantic inference. Corrected-release data unchanged.",
        "counts": dict(candidate_counts),
        "components": len(context_groups),
        "component_size_histogram": dict(
            sorted(collections.Counter(len(v) for v in context_groups.values()).items())
        ),
        "components_with_both_error_flags": sum(
            {rows[i]["Error Flag"] for i in members} == {"0", "1"}
            for members in context_groups.values()
        ),
        "rows_in_multirow_components": sum(len(v) for v in context_groups.values() if len(v) > 1),
        "authoritative_parent_families": False,
        "limitations": [
            "Requires authoritative MedQA source linkage or separately reviewed family mapping before split independence or full admission.",
            "Reference-derived context grouping is scorer/curation metadata, never predictor input.",
            "No held-out files inspected; no cross-split audit.",
        ],
    }

    for _leader, members in sorted(context_groups.items()):
        component = context_key(sorted(digest(rows[i]["Text ID"]) for i in members))
        for i in members:
            inventory[i]["candidate_context_component_sha256"] = component
    counts.update(candidate_counts)

    def group_summary(grouped: dict[int, list[int]]) -> JsonObject:
        return {
            "components": len(grouped),
            "size_histogram": dict(
                sorted(collections.Counter(len(v) for v in grouped.values()).items())
            ),
            "components_with_both_error_flags": sum(
                {rows[i]["Error Flag"] for i in members} == {"0", "1"}
                for members in grouped.values()
            ),
            "singleton_rows": sum(len(v) == 1 for v in grouped.values()),
        }

    duplicate_groups = [key for key, members in inputs.items() if len(members) > 1]
    inventory_bytes = b"".join(canonical(item) + b"\n" for item in inventory)
    report: JsonObject = {
        "schema_version": "medec-corrected-ms-train-audit-1.0",
        "source_rows": len(rows),
        "columns": COLUMNS,
        "unique_identifiers": len({row["Text ID"] for row in rows}),
        "error_flag_counts": dict(flags),
        "error_type_counts": dict(types),
        "clean_reference_field_patterns": {
            source: {
                "NA": sum(row[target] == "NA" for row in rows if row["Error Flag"] == "0"),
                "NA.": sum(row[target] == "NA." for row in rows if row["Error Flag"] == "0"),
                "other": sum(
                    row[target] not in {"NA", "NA."} for row in rows if row["Error Flag"] == "0"
                ),
            }
            for source, target in zip(COLUMNS, PRIOR_COLUMNS, strict=True)
            if source in {"error_type", "error_sentence", "corrected_sentence", "corrected_text"}
        },
        "checks": dict(counts),
        "exact_predictor_duplicate_groups": len(duplicate_groups),
        "rows_in_exact_predictor_duplicate_groups": sum(
            len(inputs[key]) for key in duplicate_groups
        ),
        "identical_predictor_conflicting_reference_groups": sum(
            len(references[key]) > 1 for key in duplicate_groups
        ),
        "raw_exact_text_and_correction_components": group_summary(groups[0]),
        "whitespace_candidate_text_and_correction_components": group_summary(groups[1]),
        "reference_masked_context_candidate_audit": summary,
        "derived_inventory": {
            "rows": len(inventory),
            "bytes": len(inventory_bytes),
            "sha256": hashlib.sha256(inventory_bytes).hexdigest(),
            "raw_text_included": False,
        },
        "authoritative_parent_families": False,
        "evaluation_admitted": False,
        "label_limitations": [
            "Binary medical-error references are not three-way source-entailment labels.",
            "These are formatting/reference checks, not independent medical correctness adjudication.",
            "The corrected-format release is a distinct condition; original-author results are not silently substituted.",
        ],
        "execution": {"model_calls": 0, "holdout_files_read": 0, "raw_text_logged": False},
    }
    return report, inventory


def write_inventory(output: pathlib.Path, payload: bytes) -> None:
    if output.resolve().is_relative_to(REPOSITORY_ROOT):
        raise ValueError("inventory must stay outside the repository")
    output.mkdir(mode=0o700, exist_ok=False)
    descriptor = os.open(output / "inventory.jsonl", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(payload)


def main() -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    if len(sys.argv) != 3:
        raise ValueError(ERROR)
    source = pathlib.Path(sys.argv[1])
    output = pathlib.Path(sys.argv[2])
    raw = read_pinned(source)
    parquet = pq.ParquetFile(pa.BufferReader(raw))
    expected_types = [
        "string",
        "string",
        "string",
        "bool",
        "string",
        "int8",
        "string",
        "string",
        "string",
    ]
    if (
        parquet.metadata.num_rows != EXPECTED_ROWS
        or parquet.metadata.num_columns != len(COLUMNS)
        or parquet.schema_arrow.names != COLUMNS
        or [str(field.type) for field in parquet.schema_arrow] != expected_types
        or sum(
            parquet.metadata.row_group(i).total_byte_size
            for i in range(parquet.metadata.num_row_groups)
        )
        > 10000000
    ):
        raise ValueError(ERROR)
    rows = parquet.read(use_threads=False).to_pylist()
    if len(rows) != EXPECTED_ROWS:
        raise ValueError(ERROR)
    report, inventory = audit_rows(rows)
    read_pinned(source)
    report["source_sha256"] = EXPECTED_SHA256
    report["source_bytes"] = len(raw)
    report["source_bytes_unchanged_after_audit"] = True
    report["parser"] = {"name": "pyarrow", "version": pa.__version__, "threads": False}
    report["audit_script_sha256"] = hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
    write_inventory(output, b"".join(canonical(item) + b"\n" for item in inventory))
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
