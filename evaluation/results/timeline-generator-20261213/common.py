"""Fixed prompt construction and strict, non-repairing generator admission."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ARM = "qwen35-08b-generator"
EOS_IDS = (248044, 248046)
PAD_ID = 248044
ROLES = ("event_time", "recording_time", "availability_time")
REVISION = "2fc06364715b967f1860aea9cf38778875588b17"
PROMPT = """Read the supplied source and clock witnesses. Return only a JSON object with exactly these three keys: event_time, recording_time, availability_time. Each value must be an object with exactly two keys: value and evidence_ids. A known value is the exact timestamp string from a supplied clock witness; evidence_ids is the list of that timestamp's witness IDs. For an unknown or ambiguous time use {"value":null,"evidence_ids":[]}.

event_time: Timestamp attached to the described event assertion, including affirmed, negated or planned events. This does not establish that the event happened. Exclude recording, access, export and unrelated example times. Do not choose between conflicting event times.
recording_time: Timestamp when the author recorded or documented the described event in the note.
availability_time: Timestamp when the note became available to its specified recipient. Exclude the event time and note creation time. If different recipients have different times and none is selected, return an unknown time.

Use only the source and witnesses. Do not infer missing dates or times, add explanations, use Markdown fences, or invent evidence IDs."""


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            result.update(chunk)
    return result.hexdigest()


def write(path: Path, value: object) -> None:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2) + "\n"
    if len(raw.encode()) > 1_048_576:
        raise ValueError("bounded experiment output exceeded")
    with path.open("x", encoding="utf-8") as stream:
        stream.write(raw)


def messages_for_view(view: dict) -> list[dict]:
    """Use reference-free source content and witness IDs, never case metadata."""
    source = view["source_case"]
    clock_ids = {identity for row in view["candidates"] for identity in row["evidence_ids"]}
    supplied = {
        "sources": [{"id": row["id"], "text": row["content"]} for row in source["sources"]],
        "clock_witnesses": [
            {
                "id": row["id"],
                "source_id": row["source_id"],
                "start_byte": row["start_byte"],
                "end_byte": row["end_byte"],
                "text": row["text"],
            }
            for row in source["evidence"]
            if row["id"] in clock_ids
        ],
    }
    if {row["id"] for row in supplied["clock_witnesses"]} != clock_ids:
        raise ValueError("clock witness mapping is incomplete")
    return [
        {"role": "system", "content": PROMPT},
        {
            "role": "user",
            "content": json.dumps(supplied, ensure_ascii=False, separators=(",", ":")),
        },
    ]


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    raise ValueError(f"nonfinite JSON constant: {value}")


def parse_predictions(text: str, view: dict) -> list[dict]:
    """Keep wrong answers wrong; reject malformed shape without repairing text.

    Value-to-witness semantic correctness is left to the existing scorer.
    This parser does not replace, normalise or infer any generated timestamp.
    """
    if len(text.encode("utf-8")) > 16_384:
        raise ValueError("response exceeds parser bound")
    value = json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)
    if type(value) is not dict or set(value) != set(ROLES):
        raise ValueError("response must contain exactly the three clock roles")
    query_ids = {row["field"]: row["id"] for row in view["queries"]}
    if set(query_ids) != set(ROLES) or len(view["queries"]) != 3:
        raise ValueError("unexpected query roles")
    clock_ids = {identity for row in view["candidates"] for identity in row["evidence_ids"]}
    result = []
    for role in ROLES:
        row = value[role]
        if type(row) is not dict or set(row) != {"value", "evidence_ids"}:
            raise ValueError("role payload has invalid shape")
        answer, anchors = row["value"], row["evidence_ids"]
        if answer is not None and (type(answer) is not str or not answer or len(answer) > 256):
            raise ValueError("clock value must be a bounded string or null")
        if (
            type(anchors) is not list
            or len(anchors) > 8
            or any(type(item) is not str for item in anchors)
            or len(anchors) != len(set(anchors))
            or not set(anchors) <= clock_ids
            or (answer is None and anchors != [])
            or (answer is not None and not anchors)
        ):
            raise ValueError("evidence IDs are invalid or unsupported")
        result.append(
            {"id": query_ids[role], "field": role, "value": answer, "evidence_ids": anchors}
        )
    return result
