"""Audit only the exact public BioScope abstracts training payload and its JSONL projection."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zlib import crc32

from tools.json_shapes import JsonObject, is_array, require_object

SOURCE_BYTES = 1_644_103
SOURCE_SHA256 = "61053eb8d516d21ce249cb6dc636a74ee87c9571c0677e72c2fb9362ae386ef2"
JSONL_BYTES = 10_331_078
JSONL_SHA256 = "ddea07769b46ce9d7e788c679c6b2934976f90f0d93fe79e4106fb53a2728dc4"
EXPECTED_ROWS = 22_563
ERROR = "invalid BioScope audit input"


def read_verified(path: Path, size: int, digest: str) -> bytes:
    """Bind complete bounded bytes; explicit errors remain active under python -O."""
    if not 0 < size <= 64 * 1024**2 or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
        raise ValueError(ERROR)
    if path.stat().st_size != size:
        raise ValueError(ERROR)
    with path.open("rb") as stream:
        payload = stream.read(size + 1)
    if len(payload) != size or sha256(payload).hexdigest() != digest:
        raise ValueError(ERROR)
    return payload


def _text(value: object, limit: int) -> str:
    if type(value) is not str or not value or len(value) > limit:
        raise ValueError(ERROR)
    return value


def _answer_spans(value: object) -> tuple[list[str], list[int]]:
    answer = require_object(value, context=ERROR)
    if set(answer) != {"text", "answer_start"}:
        raise ValueError(ERROR)
    texts, starts = answer["text"], answer["answer_start"]
    if not is_array(texts) or not is_array(starts) or len(texts) != len(starts) or len(texts) > 128:
        raise ValueError(ERROR)
    result: list[int] = []
    for start in starts:
        if type(start) is not int:
            raise ValueError(ERROR)
        result.append(start)
    return [_text(text, 65_536) for text in texts], result


def audit_rows(records: list[JsonObject]) -> JsonObject:
    """Count all supplied rows and structural issues; do not repair or certify labels."""
    if not records or len(records) > 30_000:
        raise ValueError(ERROR)
    fields: Counter[str] = Counter()
    group_fields: dict[str, Counter[str]] = {}
    group_contexts: dict[str, set[str]] = {}
    context_documents: dict[str, set[str]] = {}
    documents: set[str] = set()
    ids: set[str] = set()
    cues: dict[tuple[str, str], set[tuple[int, int]]] = {}
    scope_links: list[tuple[str, str, int, int]] = []
    spans = bad_spans = empty = duplicate_ids = unicode_rows = bad_cue_spans = 0
    for row in records:
        if set(row) != {"context", "question", "answers", "metadata"}:
            raise ValueError(ERROR)
        context = _text(row["context"], 65_536)
        _ = _text(row["question"], 8192)
        raw_metadata: object = json.loads(_text(row["metadata"], 8192))
        metadata = require_object(raw_metadata, context=ERROR)
        field = _text(metadata["field"], 128)
        group = _text(metadata["group"], 256)
        identity = _text(metadata["id"], 512)
        match = re.fullmatch(r"abstracts:([^:]+):[0-9]+", group)
        scope = re.fullmatch(r"(negation|speculation)_scope_[0-9]+", field)
        expected_keys = {"field", "group", "type", "id"} | ({"cue_spans"} if scope else set[str]())
        if (
            match is None
            or (scope is None and field not in {"negation_cues", "speculation_cues"})
            or set(metadata) != expected_keys
            or metadata["type"] != "list"
            or not identity.startswith(group + ":")
        ):
            raise ValueError(ERROR)
        document = match.group(1)
        documents.add(document)
        fields[field] += 1
        group_fields.setdefault(group, Counter())[field] += 1
        group_contexts.setdefault(group, set()).add(context)
        context_documents.setdefault(context, set()).add(document)
        duplicate_ids += identity in ids
        ids.add(identity)
        unicode_rows += not context.isascii()
        texts, starts = _answer_spans(row["answers"])
        spans += len(texts)
        empty += not texts
        category = field.split("_", 1)[0]
        for text, start in zip(texts, starts, strict=True):
            end = start + len(text)
            valid = 0 <= start < end <= len(context) and context[start:end] == text
            bad_spans += not valid
            if scope is None and valid:
                cues.setdefault((group, category), set()).add((start, end))
        if scope is not None:
            pairs = metadata["cue_spans"]
            if not is_array(pairs) or not 1 <= len(pairs) <= 128:
                raise ValueError(ERROR)
            for pair in pairs:
                if not is_array(pair) or len(pair) != 2:
                    raise ValueError(ERROR)
                start, end = pair
                if type(start) is not int or type(end) is not int:
                    raise ValueError(ERROR)
                bad_cue_spans += not 0 <= start < end <= len(context)
                scope_links.append((group, category, start, end))
    return {
        "rows": len(records),
        "sentence_groups": len(group_contexts),
        "declared_document_tokens": len(documents),
        "rows_by_field": dict(sorted(fields.items())),
        "answer_spans": spans,
        "invalid_answer_spans": bad_spans,
        "empty_answer_rows": empty,
        "scope_cue_spans": len(scope_links),
        "invalid_scope_cue_spans": bad_cue_spans,
        "unmatched_scope_cue_spans": sum(
            (start, end) not in cues.get((group, category), set())
            for group, category, start, end in scope_links
        ),
        "duplicate_id_rows": duplicate_ids,
        "duplicate_group_field_rows": sum(
            count - 1 for counts in group_fields.values() for count in counts.values()
        ),
        "groups_with_conflicting_contexts": sum(
            len(values) > 1 for values in group_contexts.values()
        ),
        "groups_without_both_cue_tasks": sum(
            not {"negation_cues", "speculation_cues"} <= set(counts)
            for counts in group_fields.values()
        ),
        "contexts_shared_between_document_tokens": sum(
            len(values) > 1 for values in context_documents.values()
        ),
        "train_crc32_rule_violating_document_tokens": sum(
            crc32(document.encode("utf-8")) % 100 >= 80 for document in documents
        ),
        "unicode_context_rows": unicode_rows,
        "offset_interpretation": "Python Unicode character indices; no normalization or repair",
        "original_document_linkage_verified": False,
        "split_independence_established": False,
        "clinical_facts_verified": False,
        "collection_admitted": False,
        "evaluation_ready": False,
    }


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: audit_abstracts.py SOURCE_PARQUET DERIVED_JSONL")
    source, projection = (Path(value) for value in sys.argv[1:])
    repository = Path(__file__).resolve().parents[3]
    for path in (source, projection):
        resolved = path.resolve()
        if resolved == repository or repository in resolved.parents:
            raise ValueError("raw dataset files must stay outside the repository")
    _ = read_verified(source, SOURCE_BYTES, SOURCE_SHA256)
    payload = read_verified(projection, JSONL_BYTES, JSONL_SHA256)
    records: list[JsonObject] = []
    for line in payload.decode("utf-8").splitlines():
        raw: object = json.loads(line)
        records.append(require_object(raw, context=ERROR))
    if len(records) != EXPECTED_ROWS:
        raise ValueError(ERROR)
    report = audit_rows(records)
    report.update(
        source_sha256=SOURCE_SHA256,
        source_bytes=SOURCE_BYTES,
        derived_jsonl_sha256=JSONL_SHA256,
        derived_jsonl_bytes=JSONL_BYTES,
        source_revision="042825641b80ee236d1df7be6e260cbbf573b875",
        source_path="abstracts/train.parquet",
        clinical_CMC_payload_read=False,
        heldout_payloads_read=False,
        model_calls=0,
        source_text_published=False,
    )
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
