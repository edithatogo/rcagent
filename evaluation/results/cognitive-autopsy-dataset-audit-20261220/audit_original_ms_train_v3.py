"""Versioned original-author audit with explicit private, non-overwriting outputs.

The v2 audit algorithm and historical receipts remain unchanged. This version
moves output into one new external directory after all source checks finish.
"""

from __future__ import annotations

import collections
import csv
import hashlib
import io
import json
import os
import pathlib
import re
import sys

_ERROR = "invalid pinned MEDEC-MS training source"
_EXPECTED_BYTES = 4682637
REPOSITORY_ROOT = pathlib.Path(__file__).resolve().parents[3]
expected = "abce3a65ec526cc092a394a0741dc2b667ca93b861f92127ca5b351bfe4a8a94"


def _read_pinned(path: pathlib.Path) -> bytes:
    try:
        if path.stat().st_size != _EXPECTED_BYTES:
            raise ValueError(_ERROR)
        with path.open("rb") as stream:
            payload = stream.read(_EXPECTED_BYTES + 1)
    except OSError:
        raise ValueError(_ERROR) from None
    if len(payload) != _EXPECTED_BYTES or hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError(_ERROR)
    if (
        hashlib.sha1(
            b"blob " + str(len(payload)).encode("ascii") + b"\0" + payload, usedforsecurity=False
        ).hexdigest()
        != "7c669e9e5ec511ec5af4e56703b21465a80f5612"
    ):
        raise ValueError(_ERROR)
    return payload


def write_audit_outputs(
    destination: pathlib.Path, inventory: bytes, context: bytes, report: bytes
) -> None:
    """Create one new private artifact directory; never replace prior evidence."""
    if destination.resolve().is_relative_to(REPOSITORY_ROOT):
        raise ValueError("audit output must stay outside the repository")
    destination.mkdir(mode=0o700, exist_ok=False)
    for filename, payload in (
        ("medec-original-train-derived-inventory.jsonl", inventory),
        ("medec-original-train-context-inventory.jsonl", context),
        ("medec-original-train-complete-audit.json", report),
    ):
        descriptor = os.open(destination / filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)


def main() -> None:
    if len(sys.argv) != 3:
        raise ValueError(_ERROR)
    source = pathlib.Path(sys.argv[1])
    destination = pathlib.Path(sys.argv[2])
    raw = _read_pinned(source)
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    expected_fields = [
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
    if reader.fieldnames != expected_fields:
        raise ValueError(_ERROR)
    rows = list(reader)
    if len(rows) != 2189:
        raise ValueError(_ERROR)
    if not all(
        set(row) == set(expected_fields) and all(type(v) is str and v for v in row.values())
        for row in rows
    ):
        raise ValueError(_ERROR)
    labels = {"diagnosis", "management", "treatment", "pharmacotherapy", "causalOrganism"}
    counts: collections.Counter[str] = collections.Counter()
    flags: collections.Counter[str] = collections.Counter()
    types: collections.Counter[str] = collections.Counter()
    id_shapes: collections.Counter[str] = collections.Counter()
    references: collections.defaultdict[str, set[str]] = collections.defaultdict(set)
    inputs: collections.defaultdict[str, list[int]] = collections.defaultdict(list)

    def canonical(value: object) -> bytes:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )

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
        id_shapes[re.sub("[A-Za-z]+", "A", re.sub("[0-9]+", "N", row["Text ID"]))] += 1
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
            line.strip() and not re.match(r"^[0-9]+[ \t]+", line) for line in lines
        )
        counts["non_numbered_nonempty_lines"] += sum(
            bool(line.strip()) and not bool(re.match(r"^[0-9]+[ \t]+", line)) for line in lines
        )
        markers = list(re.finditer(r"(?m)^([0-9]+)[ \t]+", row["Sentences"]))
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
                            "namespace": "medec-ms-train-content-component-v1",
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
                "text_id_sha256": digest(row["Text ID"]),
                "raw_exact_content_component_sha256": group_ids[0][root(parents[0], index)],
                "whitespace_candidate_component_sha256": group_ids[1][root(parents[1], index)],
                "error_flag": int(row["Error Flag"]),
                "error_type": row["Error Type"],
            }
        )
    inventory_bytes = b"".join(canonical(row) + b"\n" for row in inventory)

    def group_summary(grouped: dict[int, list[int]]) -> dict[str, object]:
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
    execution: dict[str, object] = {
        "model_calls": 0,
        "dependencies": "Python standard library only",
        "holdout_files_read": 0,
        "raw_text_logged": False,
    }
    report: dict[str, object] = {
        "schema_version": "medec-original-train-audit-1.0",
        "source_sha256": expected,
        "source_bytes": len(raw),
        "source_rows": len(rows),
        "columns": expected_fields,
        "unique_identifiers": len({row["Text ID"] for row in rows}),
        "identifier_shape_counts": dict(id_shapes),
        "error_flag_counts": dict(flags),
        "error_type_counts": dict(types),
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
        "derived_inventory": {
            "rows": len(inventory),
            "bytes": len(inventory_bytes),
            "sha256": hashlib.sha256(inventory_bytes).hexdigest(),
            "raw_text_included": False,
            "authoritative_case_families": False,
        },
        "family_limitations": [
            "No parent MedQA question identifier is provided in the nine-column file.",
            "Exact content/correction connected components and whitespace-collapsed candidate components are deterministic derivations, not validated parent case families.",
            "No validation/test files read; cross-split overlap, author family completeness and true split independence remain unassessed.",
        ],
        "label_limitations": [
            "Error flags are binary medical-error references, not three-way source-entailment labels.",
            "Sentence text checks assess formatting/reference consistency only; medical correctness and full-context support are not independently adjudicated.",
            "Original bytes are preserved; no mirror correction, label repair or silent row exclusion.",
        ],
        "execution": execution,
        "acquisition_complete": True,
        "ingestion_admitted": False,
    }

    # Reference-derived candidate grouping is curation-only metadata.
    import unicodedata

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
        markers = list(re.finditer(r"(?m)^([0-9]+)[ \t]+", row["Sentences"]))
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
    summary: dict[str, object] = {
        "method": "Reference-derived candidate grouping: remove the labelled error sentence from each numbered error narrative; match the ordered whitespace-collapsed remaining sentence sequence to each possible one-sentence removal from clean narratives. Match shared error contexts too. No fuzzy/semantic inference. Original data unchanged.",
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
    context_inventory: list[dict[str, str | int]] = []
    for _leader, members in sorted(context_groups.items()):
        component = context_key(sorted(digest(rows[i]["Text ID"]) for i in members))
        for i in members:
            context_inventory.append(
                {"source_row": i + 1, "candidate_context_component_sha256": component}
            )
    context_inventory.sort(key=lambda x: x["source_row"])
    context_bytes = b"".join(
        json.dumps(v, sort_keys=True, separators=(",", ":")).encode() + b"\n"
        for v in context_inventory
    )
    summary["inventory"] = {
        "rows": len(context_inventory),
        "bytes": len(context_bytes),
        "sha256": hashlib.sha256(context_bytes).hexdigest(),
        "raw_text_included": False,
    }
    report["reference_masked_context_candidate_audit"] = summary
    report["audit_script_sha256"] = hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
    execution["source_bytes_unchanged_after_audit"] = (
        hashlib.sha256(_read_pinned(source)).hexdigest() == expected
    )
    write_audit_outputs(
        destination,
        inventory_bytes,
        context_bytes,
        (json.dumps(report, sort_keys=True, indent=2) + "\n").encode("utf-8"),
    )
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
