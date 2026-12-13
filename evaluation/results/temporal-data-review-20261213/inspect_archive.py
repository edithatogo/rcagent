"""Inspect one acquired MAVEN-ERE archive without publishing source records.

Run with the plan digest held outside the script. This is a development inventory,
not a generic admission API, model evaluation or independent annotation audit.
Raw rows are never extracted to disk. Test/validation rows are parsed for identity
and source hashing; their labels are not scored or checked.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import platform
import time
import zipfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

TEMPORAL = {"BEFORE", "OVERLAP", "CONTAINS", "SIMULTANEOUS", "ENDS-ON", "BEGINS-ON"}
CAUSAL = {"CAUSE", "PRECONDITION"}


def sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def encoded(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def write_json(path: Path, value: object) -> None:
    with path.open("xb") as stream:
        stream.write(
            json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8") + b"\n"
        )


def no_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key] = value
    return result


def annotation_inventory(row: dict[str, object]) -> dict[str, object]:
    """Count all declared annotations, preserving structural failure reasons."""
    reasons: Counter[str] = Counter()
    events = row.get("events")
    times = row.get("TIMEX")
    tokens = row.get("tokens")
    sentences = row.get("sentences")
    if (
        not isinstance(events, list)
        or not isinstance(times, list)
        or not isinstance(tokens, list)
        or not isinstance(sentences, list)
    ):
        return {"eligible_structure": False, "reasons": {"missing_annotation_arrays": 1}}
    if len(tokens) != len(sentences):
        reasons["token_sentence_count_mismatch"] += 1
    endpoints: set[str] = set()
    mentions: set[str] = set()
    mention_count = 0
    mention_lengths: Counter[int] = Counter()
    time_types: Counter[str] = Counter()
    event_types: Counter[str] = Counter()
    lexical_mismatches = 0

    def add_identity(value: object, identities: set[str], kind: str) -> None:
        if not isinstance(value, str) or not value:
            reasons[f"invalid_{kind}_id"] += 1
        elif value in identities:
            reasons[f"duplicate_{kind}_id"] += 1
        else:
            identities.add(value)

    def inspect_span(value: object, text_key: str) -> None:
        nonlocal lexical_mismatches
        if not isinstance(value, dict):
            reasons["invalid_span_object"] += 1
            return
        sent = value.get("sent_id")
        offset = value.get("offset")
        text = value.get(text_key)
        if (
            type(sent) is not int
            or not 0 <= sent < len(tokens)
            or not isinstance(offset, list)
            or len(offset) != 2
            or any(type(n) is not int for n in offset)
        ):
            reasons["invalid_token_offset"] += 1
            return
        sequence = tokens[sent]
        if (
            not isinstance(sequence, list)
            or any(not isinstance(token, str) for token in sequence)
            or not 0 <= offset[0] < offset[1] <= len(sequence)
        ):
            reasons["out_of_range_token_offset"] += 1
            return
        # Whitespace joining is only an audit view. It is not source reconstruction
        # or a UTF-8 offset mapping; retain lexical mismatches separately.
        if not isinstance(text, str) or " ".join(sequence[offset[0] : offset[1]]) != text:
            lexical_mismatches += 1

    for event in events:
        if not isinstance(event, dict):
            reasons["invalid_event_object"] += 1
            continue
        add_identity(event.get("id"), endpoints, "endpoint")
        event_type = event.get("type")
        if isinstance(event_type, str):
            event_types[event_type] += 1
        else:
            reasons["invalid_event_type"] += 1
        members = event.get("mention")
        if not isinstance(members, list) or not members:
            reasons["empty_or_invalid_coreference_chain"] += 1
            continue
        mention_count += len(members)
        mention_lengths[len(members)] += 1
        for mention in members:
            if isinstance(mention, dict):
                add_identity(mention.get("id"), mentions, "mention")
            inspect_span(mention, "trigger_word")
    for timex in times:
        if not isinstance(timex, dict):
            reasons["invalid_timex_object"] += 1
            continue
        add_identity(timex.get("id"), endpoints, "endpoint")
        time_type = timex.get("type")
        if isinstance(time_type, str):
            time_types[time_type] += 1
        else:
            reasons["invalid_timex_type"] += 1
        inspect_span(timex, "mention")

    def relation_counts(value: object, expected: set[str], kind: str) -> dict[str, int]:
        if not isinstance(value, dict):
            reasons[f"missing_{kind}_map"] += 1
            return {}
        if set(value) != expected:
            reasons[f"unexpected_{kind}_keys"] += 1
        result: dict[str, int] = {}
        for relation, pairs in value.items():
            if not isinstance(relation, str) or not isinstance(pairs, list):
                reasons[f"invalid_{kind}_pair_array"] += 1
                continue
            result[relation] = len(pairs)
            seen: set[tuple[str, str]] = set()
            for pair in pairs:
                if (
                    not isinstance(pair, list)
                    or len(pair) != 2
                    or any(not isinstance(item, str) for item in pair)
                ):
                    reasons[f"invalid_{kind}_pair"] += 1
                    continue
                edge = (pair[0], pair[1])
                if edge in seen:
                    reasons[f"duplicate_{kind}_edge"] += 1
                seen.add(edge)
                if pair[0] not in endpoints or pair[1] not in endpoints:
                    reasons[f"orphan_{kind}_endpoint"] += 1
                if pair[0] == pair[1]:
                    reasons[f"self_{kind}_edge"] += 1
        return result

    temporal = relation_counts(row.get("temporal_relations"), TEMPORAL, "temporal")
    causal = relation_counts(row.get("causal_relations"), CAUSAL, "causal")
    subevent = relation_counts(
        {"SUBEVENT": row.get("subevent_relations")}, {"SUBEVENT"}, "subevent"
    )
    return {
        "eligible_structure": not reasons,
        "reasons": dict(sorted(reasons.items())),
        "events_coreference_chains": len(events),
        "event_mentions": mention_count,
        "coreference_chain_size_counts": dict(sorted(mention_lengths.items())),
        "event_type_counts": dict(sorted(event_types.items())),
        "timex_count": len(times),
        "timex_type_counts": dict(sorted(time_types.items())),
        "raw_temporal_relation_counts": dict(sorted(temporal.items())),
        "raw_causal_relation_counts": dict(sorted(causal.items())),
        "raw_subevent_relation_count": subevent.get("SUBEVENT", 0),
        "whitespace_join_mention_mismatches": lexical_mismatches,
        "mention_text_comparison_is_transformation_dependent": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected-plan-sha256", required=True)
    parser.add_argument("--expected-archive-sha256", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    plan_bytes = (root / "inspection-plan.json").read_bytes()
    if sha(plan_bytes) != args.expected_plan_sha256:
        raise ValueError("Inspection plan changed")
    plan = json.loads(plan_bytes)
    payload = args.archive.read_bytes()
    if len(payload) > plan["maximum_archive_bytes"] or sha(payload) != args.expected_archive_sha256:
        raise ValueError("Archive identity or budget mismatch")
    del payload
    args.output.mkdir(parents=True, exist_ok=False)
    started = datetime.now(UTC).isoformat()
    before = time.monotonic()
    binding = {
        "started_at_utc": started,
        "plan_sha256": sha(plan_bytes),
        "inspection_script_sha256": sha(Path(__file__).read_bytes()),
        "archive_sha256": args.expected_archive_sha256,
        "python": platform.python_version(),
        "selection": "first 128 nonblank training rows in member order",
        "preflight": "The first training row was previously parsed for field names and types only; no predictive model or label scoring was performed.",
    }
    write_json(args.output / "start.json", binding)
    inventory: list[dict[str, object]] = []
    selected: list[dict[str, object]] = []
    split_counts: dict[str, int] = {}
    members: list[dict[str, object]] = []
    split_identities: dict[str, dict[str, list[str]]] = {}
    labels_present: dict[str, Counter[str]] = {}
    with zipfile.ZipFile(args.archive) as archive:
        expected = {f"MAVEN_ERE/{split}.jsonl" for split in ("train", "valid", "test")}
        if {member.filename for member in archive.infolist() if not member.is_dir()} != expected:
            raise ValueError("Archive members differ from inspected source format")
        for split in ("train", "valid", "test"):
            name = f"MAVEN_ERE/{split}.jsonl"
            info = archive.getinfo(name)
            if info.file_size > plan["maximum_member_bytes"]:
                raise ValueError("Expanded member exceeds budget")
            split_counts[split] = 0
            split_identities[split] = {
                field: []
                for field in (
                    "document_id_sha256",
                    "title_sha256",
                    "sentences_sha256",
                    "raw_row_sha256",
                )
            }
            labels_present[split] = Counter()
            digest = hashlib.sha256()
            member_bytes = 0
            with archive.open(name) as stream:
                while line := stream.readline(2 * 1024 * 1024 + 1):
                    if len(line) > 2 * 1024 * 1024:
                        raise ValueError("Source row exceeds 2 MiB")
                    member_bytes += len(line)
                    digest.update(line)
                    if not line.strip():
                        raise ValueError("Unexpected blank row")
                    row = json.loads(line, object_pairs_hook=no_duplicates)
                    if (
                        not isinstance(row, dict)
                        or not isinstance(row.get("id"), str)
                        or not isinstance(row.get("title"), str)
                        or not isinstance(row.get("sentences"), list)
                        or any(not isinstance(value, str) for value in row["sentences"])
                    ):
                        raise ValueError("Invalid document identity/source metadata")
                    ordinal = split_counts[split]
                    record = {
                        "split": split,
                        "ordinal_zero_based": ordinal,
                        "document_id_sha256": sha(row["id"].encode("utf-8")),
                        "title_sha256": sha(row["title"].encode("utf-8")),
                        "sentences_sha256": sha(encoded(row["sentences"])),
                        "raw_row_sha256": sha(line),
                    }
                    inventory.append(record)
                    for field in split_identities[split]:
                        split_identities[split][field].append(record[field])
                    for field in (
                        "events",
                        "TIMEX",
                        "temporal_relations",
                        "causal_relations",
                        "subevent_relations",
                        "event_mentions",
                    ):
                        labels_present[split][field] += int(field in row)
                    if split == "train" and ordinal < 128:
                        selected.append({**record, **annotation_inventory(row)})
                    split_counts[split] += 1
            if member_bytes != info.file_size:
                raise ValueError("Expanded member length mismatch")
            members.append(
                {
                    "member": name,
                    "bytes": member_bytes,
                    "sha256": digest.hexdigest(),
                    "rows": split_counts[split],
                }
            )
    if len(selected) != 128:
        raise ValueError("Selected training denominator is incomplete")
    duplicates = {
        split: {field: len(values) - len(set(values)) for field, values in fields.items()}
        for split, fields in split_identities.items()
    }
    overlap = {}
    for first, second in (("train", "valid"), ("train", "test"), ("valid", "test")):
        overlap[f"{first}:{second}"] = {
            field: len(set(split_identities[first][field]) & set(split_identities[second][field]))
            for field in split_identities[first]
        }
    counts: Counter[str] = Counter()
    reasons: Counter[str] = Counter()
    temporal: Counter[str] = Counter()
    causal: Counter[str] = Counter()
    event_types: Counter[str] = Counter()
    time_types: Counter[str] = Counter()
    for row in selected:
        counts[
            "structurally_eligible" if row["eligible_structure"] else "structurally_rejected"
        ] += 1
        for key in (
            "events_coreference_chains",
            "event_mentions",
            "timex_count",
            "raw_subevent_relation_count",
            "whitespace_join_mention_mismatches",
        ):
            counts[key] += row.get(key, 0)
        reasons.update(row["reasons"])
        temporal.update(row.get("raw_temporal_relation_counts", {}))
        causal.update(row.get("raw_causal_relation_counts", {}))
        event_types.update(row.get("event_type_counts", {}))
        time_types.update(row.get("timex_type_counts", {}))
    inventory_bytes = b"".join(encoded(row) + b"\n" for row in inventory)
    with (
        (args.output / "metadata-inventory.jsonl.gz").open("xb") as raw,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as stream,
    ):
        stream.write(inventory_bytes)
    write_json(args.output / "training-inventory.json", selected)
    archive_unchanged = sha(args.archive.read_bytes()) == args.expected_archive_sha256
    summary = {
        **binding,
        "schema_version": "maven-ere-development-inventory-1.0",
        "ended_at_utc": datetime.now(UTC).isoformat(),
        "elapsed_seconds": time.monotonic() - before,
        "members": members,
        "split_row_counts": split_counts,
        "source_field_presence_counts": {
            split: dict(value) for split, value in labels_present.items()
        },
        "within_split_duplicate_counts": duplicates,
        "cross_split_overlap_counts": overlap,
        "all_metadata_rows": len(inventory),
        "selected_training_rows": len(selected),
        "selected_counts": dict(counts),
        "selected_rejection_reasons": dict(sorted(reasons.items())),
        "selected_raw_temporal_relation_counts": dict(sorted(temporal.items())),
        "selected_raw_causal_relation_counts": dict(sorted(causal.items())),
        "selected_event_type_counts": dict(sorted(event_types.items())),
        "selected_timex_type_counts": dict(sorted(time_types.items())),
        "archive_unchanged": archive_unchanged,
        "metadata_inventory_uncompressed_sha256": sha(inventory_bytes),
        "metadata_inventory_compressed_sha256": sha(
            (args.output / "metadata-inventory.jsonl.gz").read_bytes()
        ),
        "training_inventory_sha256": sha((args.output / "training-inventory.json").read_bytes()),
        "limitations": [
            "General-domain Wikipedia narratives; no clinical incident or recipient-availability labels.",
            "Original annotation correctness, complete negative pairs and graph consistency were not adjudicated.",
            "Unlabelled pairs are not automatically negative examples.",
            "Exact title and source hashes are conservative grouping checks, not proof of topic or semantic independence.",
            "The raw test annotations are withheld by the publisher; this receipt does not reconstruct them.",
            "Public training data may overlap model pretraining or task training; no unseen-test claim.",
            "Token spans are not character or UTF-8 byte spans.",
            "No model inference, fine-tuning, frontier comparison or clinical qualification occurred.",
        ],
    }
    write_json(args.output / "summary.json", summary)
    print(
        json.dumps(
            {
                key: summary[key]
                for key in (
                    "split_row_counts",
                    "selected_counts",
                    "selected_rejection_reasons",
                    "selected_raw_temporal_relation_counts",
                    "cross_split_overlap_counts",
                    "archive_unchanged",
                )
            },
            indent=2,
        )
    )
    if not archive_unchanged:
        raise ValueError("Archive changed during inspection")


if __name__ == "__main__":
    main()
