"""Shared strict worksheet helpers for Track 18 investigation view adapters."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import TypedDict

from tools.evidence_core import canonical_bytes
from tools.investigation_defences import (
    Assessment,
    defence_assessment,
    defence_assessment_label,
    defence_entity_label,
)
from tools.investigation_factors import factor_identifiers, factor_typed_id
from tools.investigation_representations import (
    MAX_SOURCE_BYTES,
    MAX_VIEW_BYTES,
    View,
    extension_quote,
    json_object,
    text,
)
from tools.json_shapes import JsonObject, is_array, is_object, object_rows, require_object

Indexed = dict[str, tuple[str, JsonObject]]
WORKSHEET_NODE_LIMIT = 128
CLAIM_FIELDS = frozenset(
    {
        "id",
        "statement_id",
        "author_role_id",
        "basis_statement_ids",
        "counterevidence_statement_ids",
        "uncertainty",
    }
)


class Claim(TypedDict):
    id: str
    statement_id: str
    assessment: Assessment


def shape(row: JsonObject, required: set[str], optional: set[str], context: str) -> None:
    keys = set(row)
    if not required <= keys or not keys <= required | optional:
        raise ValueError(f"{context} fields are invalid or incomplete")


def rows(value: object, context: str, limit: int = WORKSHEET_NODE_LIMIT) -> list[JsonObject]:
    if not is_array(value) or len(value) > limit:
        raise ValueError(f"{context} must be a bounded array")
    parsed = [require_object(row, context=context) for row in value]
    identifiers = [text(row.get("id"), context + " id") for row in parsed]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError(f"duplicate {context} id")
    return parsed


def canonical_ids(
    value: object,
    collection: str,
    indexed: Indexed,
    *,
    limit: int = WORKSHEET_NODE_LIMIT,
) -> list[str]:
    identifiers = factor_identifiers(value, collection + " references")
    if len(identifiers) > limit:
        raise ValueError(f"canonical {collection} reference list exceeds worksheet limit")
    return [factor_typed_id(identity, collection, indexed) for identity in identifiers]


def make_claim(row: JsonObject, indexed: Indexed, *, context: str) -> Claim:
    return {
        "id": text(row["id"], f"{context} occurrence id"),
        "statement_id": factor_typed_id(row["statement_id"], "statements", indexed),
        "assessment": defence_assessment(row, indexed),
    }


def assessed_label(
    prefix: str,
    claim: Claim,
    indexed: Indexed,
    canonical_relationships: list[JsonObject] | None = None,
) -> str:
    rels = canonical_relationships if canonical_relationships is not None else []
    return " | ".join(
        [
            defence_entity_label(f"{prefix} {claim['id']}", claim["statement_id"], indexed, rels),
            defence_assessment_label(
                "Supplied interpretation",
                claim["assessment"],
                indexed,
                rels,
            ),
        ]
    )


def selected_record(
    identity: str,
    indexed: Indexed,
    canonical_relationships: list[JsonObject] | None = None,
) -> JsonObject:
    collection, row = indexed[identity]
    rels = canonical_relationships if canonical_relationships is not None else []
    return {
        "canonical_id": identity,
        "collection": collection,
        "display_label": defence_entity_label(
            "Selected existing canonical record", identity, indexed, rels
        ),
        "record": row,
    }


def optional_statement(value: object, indexed: Indexed, *, context: str) -> str | None:
    if value is None:
        return None
    return factor_typed_id(text(value, context), "statements", indexed)


def resolve_worksheet(
    *,
    scope_statement_id: str | None,
    assumption_statement_ids: list[str],
    review_ids: list[str],
    decision_statement_ids: list[str],
    action_ids: list[str],
    indexed: Indexed,
    canonical_relationships: list[JsonObject] | None = None,
) -> tuple[JsonObject, JsonObject]:
    rels = canonical_relationships if canonical_relationships is not None else []
    reviews: list[JsonObject] = []
    for identity in review_ids:
        row = indexed[identity][1]
        reviews.append(
            {
                **selected_record(identity, indexed, rels),
                "reviewer_roles": [
                    selected_record(role_id, indexed, rels)
                    for role_id in canonical_ids(row["reviewer_role_ids"], "roles", indexed)
                ],
                "linked_statements": [
                    selected_record(statement_id, indexed, rels)
                    for statement_id in canonical_ids(
                        row.get("statement_ids", []), "statements", indexed
                    )
                ],
            }
        )
    actions: list[JsonObject] = []
    for identity in action_ids:
        row = indexed[identity][1]
        actions.append(
            {
                **selected_record(identity, indexed, rels),
                "recommendation": selected_record(
                    text(row["recommendation_id"], "recommendation id"), indexed, rels
                ),
                "owner": selected_record(text(row["owner_role_id"], "action owner"), indexed, rels),
                "implementation_evidence": [
                    selected_record(evidence_id, indexed, rels)
                    for evidence_id in canonical_ids(
                        row.get("implementation_evidence_ids", []), "evidence", indexed
                    )
                ],
            }
        )
    worksheet: JsonObject = {
        "scope": (
            selected_record(scope_statement_id, indexed, rels)
            if scope_statement_id is not None
            else None
        ),
        "assumptions": [
            selected_record(identity, indexed, rels) for identity in assumption_statement_ids
        ],
        "reviews": reviews,
        "decisions": [
            selected_record(identity, indexed, rels) for identity in decision_statement_ids
        ],
        "actions": actions,
    }
    missing: JsonObject = {
        "scope_statement_id": scope_statement_id is None,
        "assumption_statement_ids": not assumption_statement_ids,
        "review_ids": not review_ids,
        "decision_statement_ids": not decision_statement_ids,
        "action_ids": not action_ids,
    }
    return worksheet, missing


def format_extension_value(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return json.dumps(value, allow_nan=False)
    if isinstance(value, str):
        return extension_quote(value)
    if is_array(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("#", "\\u0023")
    raise ValueError("unsupported extension attribute value")


def _format_attributes(attrs: JsonObject) -> str:
    parts = [f"{key}={format_extension_value(value)}" for key, value in attrs.items()]
    return (" " + " ".join(parts)) if parts else ""


def serialize_extension_model(model: JsonObject) -> str:
    kind = text(model["kind"], "extension kind")
    lines = [
        f"{kind}-beta",
        f"title {extension_quote(text(model['title'], 'extension title'))}",
        f"accTitle {extension_quote(text(model['accessibilityTitle'], 'extension accTitle'))}",
        f"accDescr {extension_quote(text(model['description'], 'extension accDescr'))}",
    ]
    options = require_object(model.get("options", {}), context="extension options")
    if options:
        lines.append("option" + _format_attributes(options))
    for node in object_rows(model.get("nodes", [])):
        attrs = require_object(node.get("attributes", {}), context="extension node attributes")
        lines.append(
            f"node {node['id']} {node['type']} "
            f"{extension_quote(text(node['label'], 'node label'))}"
            f"{_format_attributes(attrs)}"
        )
    for edge in object_rows(model.get("edges", [])):
        attrs = require_object(edge.get("attributes", {}), context="extension edge attributes")
        lines.append(
            f"edge {edge['id']} {edge['from']} -> {edge['to']} "
            f"{extension_quote(text(edge['label'], 'edge label'))}"
            f"{_format_attributes(attrs)}"
        )
    for loop in object_rows(model.get("loops", [])):
        edge_ids = loop.get("edges", [])
        if not is_array(edge_ids) or not edge_ids:
            raise ValueError("loop requires ordered edge ids")
        lines.append(
            f"loop {text(loop['id'], 'loop id')} "
            + " ".join(text(edge_id, "loop edge id") for edge_id in edge_ids)
        )
    series = model.get("series")
    if series is not None:
        series_obj = require_object(series, context="extension series")
        values = series_obj.get("values")
        if not is_array(values):
            raise ValueError("series values must be an array")
        encoded_values = " ".join(format_extension_value(item) for item in values)
        lines.append(
            f"series {extension_quote(text(series_obj['name'], 'series name'))} {encoded_values}"
        )
    baseline = model.get("baseline")
    if baseline is not None:
        lines.append(f"baseline {format_extension_value(baseline)}")
    source = "\n".join(lines) + "\n"
    if len(source.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise ValueError("serialized Mermaid extension source exceeds byte limit")
    return source


def replay_verify(
    view: object,
    *,
    method: str,
    profile: str,
    projector: Callable[..., View],
) -> bool:
    if not is_object(view):
        return False
    try:
        json_object(view, f"{method} view", limit=MAX_VIEW_BYTES)
        if view.get("method") != method or view.get("profile") != profile:
            return False
        reading = require_object(view.get("reading"), context=f"{method} reading")
        expected = projector(
            reading.get("canonical_record"),
            reading.get("method_spec"),
            expected_fingerprint=text(view.get("record_fingerprint"), "record fingerprint"),
        )
        return canonical_bytes(view) == canonical_bytes(dict(expected))
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        return False
