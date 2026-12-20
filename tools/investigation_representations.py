"""Read-only synthetic views over the existing evidence and action contracts."""

from __future__ import annotations

import json
from copy import deepcopy
from typing import TypedDict

from tools.evidence_core import COLLECTION_IDS, canonical_bytes, fingerprint, validate_record
from tools.interface_actions import canonical_hash, render_view
from tools.json_shapes import JsonObject, is_array, is_object, object_rows, require_object

MAX_BYTES = 1_000_000
MAX_NODES = 160
MAX_EDGES = 320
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


def json_object(value: object, context: str) -> JsonObject:
    """Bound finite serialisable JSON before canonical fingerprinting."""
    try:
        encoded = json.dumps(value, allow_nan=False, ensure_ascii=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError, UnicodeError) as error:
        raise ValueError(f"{context} must be finite UTF-8 JSON") from error
    if len(encoded) > MAX_BYTES:
        raise ValueError(f"{context} exceeds the representation byte limit")
    return require_object(value, context=context)


def text(value: object, context: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 4096:
        raise ValueError(f"{context} must be non-empty bounded text")
    if any(ord(char) < 32 and char not in "\n\t\r" for char in value):
        raise ValueError(f"{context} contains an unsupported control character")
    return value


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
    for key in ("kind", "text", "title", "status", "effectiveness_state", "custody_state", "screening_state", "uncertainty"):
        value = row.get(key)
        if isinstance(value, str):
            parts.append(f"{key}: {value}")
    provenance = row.get("provenance")
    if is_object(provenance):
        parts.append(f"review_state: {provenance.get('review_state', 'unknown')}")
    return " | ".join(parts)


def mermaid_label(value: str) -> str:
    # Numeric entities keep labels literal. IDs never come from caller text.
    return "".join(char if char.isalnum() or char in " .,:;_/-?()" else f"#{ord(char)};" for char in value)


def flowchart(title: str, nodes: list[tuple[str, str]], edges: list[tuple[str, str, str]]) -> str:
    if len(nodes) > MAX_NODES or len(edges) > MAX_EDGES:
        raise ValueError("representation exceeds node or relationship limit; select a smaller view")
    ids = {identity: f"n{index}" for index, (identity, _) in enumerate(nodes)}
    if len(ids) != len(nodes):
        raise ValueError("duplicate representation node identity")
    lines = ["flowchart TB", f"accTitle: {mermaid_label(title)}", "accDescr: Synthetic source-linked view. Labels preserve declared states. Arrows do not establish causation."]
    lines.extend(f'    {ids[identity]}["{mermaid_label(label)}"]' for identity, label in nodes)
    for start, end, relation in edges:
        if start not in ids or end not in ids:
            raise ValueError("relationship references an absent representation node")
        lines.append(f'    {ids[start]} -. "{mermaid_label(relation)}" .-> {ids[end]}')
    return "\n".join(lines) + "\n"


def make_view(*, method: str, profile: str, record_fingerprint: str, inputs: object, mermaid: str, reading: JsonObject, limitations: list[str] | None = None) -> View:
    """Portable envelope retaining numeric JSON bytes for browser replay."""
    json_object(reading, "reading alternative")
    reading_json = canonical_bytes(reading).decode("utf-8")
    all_limits = [*LIMITATIONS, *(limitations or [])]
    input_fingerprint = fingerprint(inputs)
    body: JsonObject = {
        "schema_version": "investigation-view-1", "method": method, "profile": profile,
        "record_fingerprint": record_fingerprint, "input_fingerprint": input_fingerprint,
        "data_class": "generated_synthetic", "mermaid": mermaid,
        "reading_json": reading_json, "limitations": all_limits,
    }
    return {
        "schema_version": "investigation-view-1", "method": method, "profile": profile,
        "record_fingerprint": record_fingerprint, "input_fingerprint": input_fingerprint,
        "data_class": "generated_synthetic", "mermaid": mermaid, "reading": deepcopy(reading),
        "reading_json": reading_json, "limitations": all_limits, "view_fingerprint": fingerprint(body),
    }


def verify_view(view: object) -> bool:
    if not is_object(view):
        return False
    try:
        json_object(view, "view")
        if canonical_bytes(view.get("reading")).decode("utf-8") != view.get("reading_json"):
            return False
        expected = fingerprint({key: value for key, value in view.items() if key not in {"reading", "view_fingerprint"}})
        return view.get("view_fingerprint") == expected
    except (ValueError, TypeError, RecursionError):
        return False


def project_actions(record: object, *, expected_fingerprint: str, data_class: str = "generated_synthetic") -> View:
    """Preserve declared action/support/evaluation links, including disputes."""
    source = admit_record(record, expected_fingerprint, data_class)
    interface = render_view(
        {**source, "source_sha256": canonical_hash(source)}, audience="auditor", data_class=data_class,
        view_context={"citations": [], "model_involvement": {"used": False},
                      "limitations": LIMITATIONS, "approval_receipt_ids": [], "outstanding_review_ids": []},
    )
    indexed = entity_index(source)
    links: list[tuple[str, str, str]] = []
    for row in object_rows(source.get("relationships")):
        links.append((text(row["from_id"], "from_id"), text(row["to_id"], "to_id"), f"declared {text(row['relation'], 'relation')}"))
    fields = {"evidence": "source_id", "artefacts": "source_id", "factors": "statement_id", "actions": "recommendation_id", "outcomes": "statement_id"}
    for identifier, (collection, row) in indexed.items():
        target_key = fields.get(collection)
        if target_key and isinstance(row.get(target_key), str):
            links.append((identifier, text(row[target_key], target_key), f"field {target_key}"))
        provenance = row.get("provenance")
        if is_object(provenance):
            links.append((identifier, text(provenance["source_id"], "source_id"), "recorded source"))
        for key in ("implementation_evidence_ids", "evidence_ids"):
            evidence_ids = row.get(key)
            if is_array(evidence_ids):
                links.extend((identifier, text(value, key), f"field {key}") for value in evidence_ids)
        if collection == "actions":
            links.append((identifier, text(row["owner_role_id"], "owner_role_id"), "declared owner"))
    reading: JsonObject = {
        "canonical_record": source, "interface_receipt_sha256": interface["receipt_sha256"],
        "relationships": [{"from_id": a, "to_id": b, "meaning": meaning} for a, b, meaning in links],
        "effectiveness_inferred_from_completion": False, "causal_effect_estimated": False,
        "unlinked_entities_retained": True,
        "unavailable_fields": ["Due dates and measure/review definitions are not supplied by safety-work 1.1."],
    }
    nodes = [(identifier, entity_label(collection, row)) for identifier, (collection, row) in indexed.items()]
    return make_view(method="action_traceability", profile="rca2-v2-2016-source-projection", record_fingerprint=expected_fingerprint,
                     inputs=source, mermaid=flowchart("Action and evidence traceability", nodes, links), reading=reading)
