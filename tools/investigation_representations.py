"""Read-only synthetic views over the existing evidence and action contracts."""

from __future__ import annotations

import json
import math
from copy import deepcopy
from typing import TypedDict

from tools.evidence_core import (
    COLLECTION_IDS,
    REFERENCE_TARGETS,
    canonical_bytes,
    fingerprint,
    validate_record,
)
from tools.interface_actions import canonical_hash, render_view
from tools.json_shapes import JsonObject, is_array, is_object, object_rows, require_object

MAX_BYTES = 1_000_000
MAX_VIEW_BYTES = 2 * 1024 * 1024
MAX_SOURCE_BYTES = 262_144
MAX_NODES = 160
MAX_EDGES = 256
LIMITATIONS = [
    "Generated synthetic input only; its declaration is not proof of de-identification.",
    "Source-declared relationships and states are not independently demonstrated causation or effectiveness.",
    "Read-only local representation; no clinical, legal, employment or organisational decision.",
]


class View(TypedDict):
    schema_version: str
    method: str
    profile: str
    record_fingerprint: str
    input_fingerprint: str
    data_class: str
    mermaid: str
    reading: JsonObject
    reading_json: str
    limitations: list[str]
    view_fingerprint: str


def _json_values(value: object, depth: int = 0) -> None:
    if depth > 32:
        raise ValueError("representation JSON nesting exceeds limit")
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        if (
            abs(value) > 2**53 - 1
            or not math.isfinite(value)
            or (isinstance(value, float) and value == 0.0 and math.copysign(1, value) < 0)
        ):
            raise ValueError(
                "representation requires finite interoperable numbers without negative zero"
            )
        return
    if isinstance(value, str):
        if any(
            not (
                ord(char) in {9, 10, 13}
                or 0x20 <= ord(char) <= 0xD7FF
                or 0xE000 <= ord(char) <= 0xFFFD
                or 0x10000 <= ord(char) <= 0x10FFFF
            )
            for char in value
        ):
            raise ValueError("representation requires valid XML/UTF-8 text")
        return
    if is_array(value):
        if len(value) > 32_768:
            raise ValueError("representation JSON container exceeds element limit")
        for child in value:
            _json_values(child, depth + 1)
    elif is_object(value):
        if len(value) > 16_384:
            raise ValueError("representation JSON container exceeds element limit")
        for key, child in value.items():
            _json_values(key, depth + 1)
            _json_values(child, depth + 1)
    else:
        raise ValueError("representation requires ordinary JSON values")


def json_object(value: object, context: str, *, limit: int = MAX_BYTES) -> JsonObject:
    """Bound finite ordinary JSON before canonical fingerprinting."""
    try:
        encoded = json.dumps(value, allow_nan=False, ensure_ascii=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError, UnicodeError) as error:
        raise ValueError(f"{context} must be finite UTF-8 JSON") from error
    if len(encoded) > limit:
        raise ValueError(f"{context} exceeds the representation byte limit")
    _json_values(value)
    return require_object(value, context=context)


def text(value: object, context: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 4096:
        raise ValueError(f"{context} must be non-empty bounded text")
    _json_values(value)
    return value


def extension_quote(value: str, *, context: str = "extension") -> str:
    """Serialize existing extension JSON labels within their shared text bounds."""
    # Mermaid preprocesses entity-looking text inside extension JSON strings.
    # The ordinary JSON Unicode escape retains a literal hash through that pass;
    # the existing parser restores the original text before SVG construction.
    quoted = json.dumps(value, ensure_ascii=False).replace("#", "\\u0023")
    if (
        len(value.encode("utf-16-le")) // 2 > 2000
        or len(quoted.encode("utf-16-le")) // 2 > 8000
        or "\x7f" in value
    ):
        raise ValueError(f"complete {context} extension label exceeds its UTF-16/token limit")
    return quoted


def admit_record(record: object, expected_fingerprint: str, data_class: str) -> JsonObject:
    source = json_object(record, "record")
    if data_class != "generated_synthetic":
        raise ValueError("only generated_synthetic records are admitted")
    origin = source.get("system_of_record")
    if not is_object(origin) or origin.get("kind") != "generated-synthetic":
        raise ValueError("record must declare its generated-synthetic system of record")
    if source.get("schema_version") != "1.1" or source.get("privacy_mode") != "fully_local":
        raise ValueError("representation requires fully_local safety-work 1.1")
    if errors := validate_record(source):
        raise ValueError("invalid canonical record: " + "; ".join(errors))
    if fingerprint(source) != expected_fingerprint:
        raise ValueError("record fingerprint mismatch")
    return deepcopy(source)


def entity_index(record: JsonObject) -> dict[str, tuple[str, JsonObject]]:
    return {
        text(row[key], key): (collection, row)
        for collection, key in COLLECTION_IDS.items()
        for row in object_rows(record.get(collection))
    }


def entity_label(collection: str, row: JsonObject) -> str:
    identifier = text(row[COLLECTION_IDS[collection]], "canonical identity")
    parts = [identifier, collection]
    for key in (
        "kind",
        "text",
        "title",
        "role_type",
        "status",
        "effectiveness_state",
        "custody_state",
        "screening_state",
        "uncertainty",
    ):
        value = row.get(key)
        if isinstance(value, str):
            parts.append(f"{key}: {value}")
    for key in ("withdrawn", "late"):
        if key in row:
            parts.append(f"{key}: {str(row[key]).lower()}")
    provenance = row.get("provenance")
    if is_object(provenance):
        parts.append(f"review_state: {provenance.get('review_state', 'unknown')}")
    return " | ".join(parts)


def mermaid_label(value: str) -> str:
    # Numeric entities keep labels literal. IDs never come from caller text.
    return "".join(
        char if char.isalnum() or char in " .,;_/-?()" else f"#{ord(char)};" for char in value
    )


def flowchart(
    title: str,
    nodes: list[tuple[str, str]],
    edges: list[tuple[str, str, str]],
    *,
    direction: str = "TB",
) -> str:
    if direction not in ("TB", "LR"):
        raise ValueError("representation flowchart direction must be TB or LR")
    if not nodes:
        raise ValueError("representation requires at least one declared entity")
    if len(nodes) > MAX_NODES or len(edges) > MAX_EDGES:
        raise ValueError("representation exceeds node or relationship limit; select a smaller view")
    ids = {identity: f"n{index}" for index, (identity, _) in enumerate(nodes)}
    if len(ids) != len(nodes):
        raise ValueError("duplicate representation node identity")
    lines = [
        "flowchart " + direction,
        f"accTitle: {mermaid_label(title)}",
        "accDescr: Synthetic source-linked view. Labels preserve declared states. Arrows do not establish causation.",
    ]
    lines.extend(f'    {ids[identity]}["{mermaid_label(label)}"]' for identity, label in nodes)
    for start, end, relation in edges:
        if start not in ids or end not in ids:
            raise ValueError("relationship references an absent representation node")
        lines.append(f'    {ids[start]} -. "{mermaid_label(relation)}" .-> {ids[end]}')
    source = "\n".join(lines) + "\n"
    if len(source.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise ValueError("Mermaid source exceeds the representation byte limit")
    return source


def make_view(
    *,
    method: str,
    profile: str,
    record_fingerprint: str,
    inputs: object,
    mermaid: str,
    reading: JsonObject,
    limitations: list[str] | None = None,
) -> View:
    """Portable envelope retaining numeric JSON bytes for browser replay."""
    json_object(reading, "reading alternative")
    if len(mermaid.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise ValueError("Mermaid source exceeds the representation byte limit")
    reading_json = canonical_bytes(reading).decode("utf-8")
    all_limits = [*LIMITATIONS, *(limitations or [])]
    input_fingerprint = fingerprint(inputs)
    body: JsonObject = {
        "schema_version": "investigation-view-1",
        "method": method,
        "profile": profile,
        "record_fingerprint": record_fingerprint,
        "input_fingerprint": input_fingerprint,
        "data_class": "generated_synthetic",
        "mermaid": mermaid,
        "reading_json": reading_json,
        "limitations": all_limits,
    }
    view: View = {
        "schema_version": "investigation-view-1",
        "method": method,
        "profile": profile,
        "record_fingerprint": record_fingerprint,
        "input_fingerprint": input_fingerprint,
        "data_class": "generated_synthetic",
        "mermaid": mermaid,
        "reading": deepcopy(reading),
        "reading_json": reading_json,
        "limitations": all_limits,
        "view_fingerprint": fingerprint(body),
    }
    json_object(dict(view), "view", limit=MAX_VIEW_BYTES)
    return view


def verify_view(view: object) -> bool:
    """Replay IR03 from its bound canonical record, rather than trust a checksum."""
    if not is_object(view):
        return False
    try:
        json_object(view, "view", limit=MAX_VIEW_BYTES)
        if view.get("method") != "action_traceability":
            return False
        reading = require_object(view.get("reading"), context="reading")
        record_fingerprint = text(view.get("record_fingerprint"), "record fingerprint")
        expected = project_actions(
            reading.get("canonical_record"),
            expected_fingerprint=record_fingerprint,
        )
        return canonical_bytes(view) == canonical_bytes(dict(expected))
    except (ValueError, TypeError, RecursionError, OverflowError):
        return False


def project_actions(
    record: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    """Preserve declared and typed action/support/evaluation links and disputes."""
    source = admit_record(record, expected_fingerprint, data_class)
    interface = render_view(
        {**source, "source_sha256": canonical_hash(source)},
        audience="auditor",
        data_class=data_class,
        view_context={
            "citations": [],
            "model_involvement": {"used": False},
            "limitations": LIMITATIONS,
            "approval_receipt_ids": [],
            "outstanding_review_ids": [],
        },
    )
    indexed = entity_index(source)
    if len(indexed) > MAX_NODES:
        raise ValueError("representation exceeds node or relationship limit; select a smaller view")
    links: list[tuple[str, str, str]] = []
    for row in object_rows(source.get("relationships")):
        links.append(
            (
                text(row["from_id"], "from_id"),
                text(row["to_id"], "to_id"),
                f"declared {text(row['relation'], 'relation')}",
            )
        )
    for identifier, (collection, row) in indexed.items():
        for key in REFERENCE_TARGETS.get(collection, {}):
            if key not in row:
                continue
            value = row[key]
            values = value if is_array(value) else [value]
            links.extend((identifier, text(item, key), f"field {key}") for item in values)
        provenance = row.get("provenance")
        if is_object(provenance):
            for key in ("source_id", "author_role_id", "reviewer_role_id"):
                if key in provenance:
                    links.append((identifier, text(provenance[key], key), f"provenance {key}"))
    reading: JsonObject = {
        "canonical_record": source,
        "interface_receipt_sha256": interface["receipt_sha256"],
        "relationships": [
            {"from_id": start, "to_id": end, "meaning": meaning} for start, end, meaning in links
        ],
        "effectiveness_inferred_from_completion": False,
        "causal_effect_estimated": False,
        "unlinked_entities_retained": True,
        "unavailable_fields": [
            "Due dates and measure/review definitions are not supplied by safety-work 1.1."
        ],
    }
    nodes = [
        (identifier, entity_label(collection, row))
        for identifier, (collection, row) in indexed.items()
    ]
    return make_view(
        method="action_traceability",
        profile="rca2-v2-2016-source-projection",
        record_fingerprint=expected_fingerprint,
        inputs=source,
        mermaid=flowchart("Action and evidence traceability", nodes, links),
        reading=reading,
    )
