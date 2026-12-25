"""Source-linked structural fault-tree hypotheses using the existing extension."""

from __future__ import annotations

from typing import TypedDict

from tools.evidence_core import canonical_bytes
from tools.investigation_defences import (
    LINK_STATUSES,
    Assessment,
    defence_assessment,
    defence_assessment_label,
    defence_entity_label,
)
from tools.investigation_factors import factor_identifiers, factor_typed_id
from tools.investigation_representations import (
    MAX_EDGES,
    MAX_VIEW_BYTES,
    View,
    admit_record,
    entity_index,
    extension_quote,
    json_object,
    make_view,
    text,
)
from tools.json_shapes import JsonObject, is_array, is_object, object_rows, require_object

FAULTTREE_PROFILE = "nasa-faulttree-structure-1"
FAULTTREE_NODE_LIMIT = 128
NODE_KINDS = frozenset({"top", "intermediate", "basic", "undeveloped", "and", "or"})
CLAIM_FIELDS = {
    "id",
    "statement_id",
    "author_role_id",
    "basis_statement_ids",
    "counterevidence_statement_ids",
}
NODE_DESCRIPTIONS = {
    "top": "Supplied top event",
    "intermediate": "Supplied intermediate event",
    "basic": "Supplied basic event",
    "undeveloped": "Supplied undeveloped event",
    "and": "Supplied AND gate; all declared inputs",
    "or": "Supplied inclusive OR gate; at least one declared input",
}
TITLE = "Supplied structural AND/OR fault-tree hypothesis"
DESCRIPTION = (
    "Generated synthetic source-linked partial worksheet. Gates and links are supplied logical "
    "decomposition, not observed chronology or independently established causation. Missing scope "
    "or assumptions remain unselected. No probabilities, cut sets, truth values, independence, "
    "complete analysis or method approval are inferred."
)
Indexed = dict[str, tuple[str, JsonObject]]


class Claim(TypedDict):
    id: str
    statement_id: str
    assessment: Assessment


class Node(Claim):
    kind: str


class Link(Claim):
    from_id: str
    to_id: str
    status: str


class Specification(TypedDict):
    scope_statement_id: str | None
    assumption_statement_ids: list[str]
    nodes: list[Node]
    links: list[Link]
    review_ids: list[str]
    decision_statement_ids: list[str]
    action_ids: list[str]


def _shape(row: JsonObject, required: set[str], optional: set[str], context: str) -> None:
    if not required <= set(row) or not set(row) <= required | optional:
        raise ValueError(f"{context} fields are invalid or incomplete")


def _rows(value: object, context: str, limit: int) -> list[JsonObject]:
    if not is_array(value) or len(value) > limit:
        raise ValueError(f"{context} must be a bounded array")
    rows = [require_object(row, context=context) for row in value]
    identifiers = [text(row.get("id"), context + " id") for row in rows]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError(f"duplicate {context} id")
    return rows


def _canonical_ids(value: object, collection: str, indexed: Indexed) -> list[str]:
    identifiers = factor_identifiers(value, collection + " references")
    if len(identifiers) > FAULTTREE_NODE_LIMIT:
        raise ValueError("canonical reference list exceeds fault-tree worksheet limit")
    return [factor_typed_id(identity, collection, indexed) for identity in identifiers]


def _claim(row: JsonObject, indexed: Indexed) -> Claim:
    return {
        "id": text(row["id"], "fault-tree occurrence id"),
        "statement_id": factor_typed_id(row["statement_id"], "statements", indexed),
        "assessment": defence_assessment(row, indexed),
    }


def _specification(value: JsonObject, indexed: Indexed) -> Specification:
    _shape(
        value,
        {
            "schema_version",
            "scope_statement_id",
            "assumption_statement_ids",
            "nodes",
            "links",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "fault-tree worksheet",
    )
    if value["schema_version"] != "faulttree-1":
        raise ValueError("unsupported fault-tree worksheet version")
    scope = (
        None
        if value["scope_statement_id"] is None
        else factor_typed_id(value["scope_statement_id"], "statements", indexed)
    )
    nodes: list[Node] = []
    for row in _rows(value["nodes"], "fault-tree node", FAULTTREE_NODE_LIMIT):
        _shape(row, CLAIM_FIELDS | {"kind"}, {"uncertainty"}, "fault-tree node")
        kind = text(row["kind"], "supplied fault-tree node kind")
        if kind not in NODE_KINDS:
            raise ValueError("unsupported supplied fault-tree node kind")
        nodes.append({**_claim(row, indexed), "kind": kind})
    node_ids = {row["id"] for row in nodes}
    links: list[Link] = []
    for row in _rows(value["links"], "fault-tree link", MAX_EDGES):
        _shape(
            row,
            CLAIM_FIELDS | {"from_id", "to_id", "kind", "status"},
            {"uncertainty"},
            "fault-tree link",
        )
        if row["kind"] != "decomposition":
            raise ValueError("fault-tree link kind must be supplied decomposition")
        start, end = text(row["from_id"], "link start"), text(row["to_id"], "link end")
        if start not in node_ids or end not in node_ids:
            raise ValueError("fault-tree link references an unknown supplied node")
        status = text(row["status"], "supplied decomposition status")
        if status not in LINK_STATUSES:
            raise ValueError("unsupported supplied decomposition status")
        links.append({**_claim(row, indexed), "from_id": start, "to_id": end, "status": status})
    decisions = _canonical_ids(value["decision_statement_ids"], "statements", indexed)
    if any(indexed[identity][1]["kind"] != "decision" for identity in decisions):
        raise ValueError("selected decision statement must retain canonical kind=decision")
    return {
        "scope_statement_id": scope,
        "assumption_statement_ids": _canonical_ids(
            value["assumption_statement_ids"], "statements", indexed
        ),
        "nodes": nodes,
        "links": links,
        "review_ids": _canonical_ids(value["review_ids"], "reviews", indexed),
        "decision_statement_ids": decisions,
        "action_ids": _canonical_ids(value["action_ids"], "actions", indexed),
    }


def _quote(value: str) -> str:
    return extension_quote(value, context="faulttree")


def _serialize(model: JsonObject) -> str:
    """Serialize the existing DiagramModel DTO, without graph or Boolean analysis."""
    lines = [
        "faulttree-beta",
        "title " + _quote(text(model["title"], "diagram title")),
        "accTitle " + _quote(text(model["accessibilityTitle"], "accessible title")),
        "accDescr " + _quote(text(model["description"], "diagram description")),
    ]
    for collection in ("nodes", "edges"):
        for row in object_rows(model[collection]):
            attributes = require_object(row["attributes"], context="render attributes")
            suffix = "".join(
                f" {key}={_quote(text(value, 'render attribute'))}"
                for key, value in sorted(attributes.items())
            )
            label = _quote(text(row["label"], "complete rendered label"))
            if collection == "nodes":
                lines.append(f"node {row['id']} {row['type']} {label}{suffix}")
            else:
                lines.append(f"edge {row['id']} {row['from']} -> {row['to']} {label}{suffix}")
    return "\n".join(lines) + "\n"


def project_faulttree(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    """Admit canonical bindings; public TypeScript validateFaulttree remains stage two."""
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "fault-tree worksheet")
    indexed = entity_index(source)
    admitted = _specification(supplied, indexed)
    canonical_relationships = object_rows(source["relationships"])

    def stored(prefix: str, identity: str) -> str:
        return defence_entity_label(prefix, identity, indexed, canonical_relationships)

    def assessed(prefix: str, row: Claim) -> str:
        return text(
            " | ".join(
                [
                    stored(f"{prefix} {row['id']}", row["statement_id"]),
                    defence_assessment_label(
                        "Supplied interpretation",
                        row["assessment"],
                        indexed,
                        canonical_relationships,
                    ),
                ]
            ),
            "complete fault-tree assessed claim",
        )

    def selected_record(identity: str) -> JsonObject:
        return {
            "canonical_id": identity,
            "record": indexed[identity][1],
            "display_label": stored("Selected existing canonical record", identity),
        }

    generated: dict[str, str] = {}
    rendered_nodes: list[JsonObject] = []
    bindings: list[JsonObject] = []
    for node in sorted(admitted["nodes"], key=lambda row: row["id"]):
        identity = f"n{len(bindings)}"
        generated[node["id"]] = identity
        label = assessed(NODE_DESCRIPTIONS[node["kind"]], node)
        _quote(label)
        attributes: JsonObject = {"canonicalId": node["statement_id"]}
        rendered_nodes.append(
            {"id": identity, "type": node["kind"], "label": label, "attributes": attributes}
        )
        bindings.append(
            {
                "id": identity,
                "kind": node["kind"],
                "declaration_id": node["id"],
                "canonical_id": node["statement_id"],
                "display_label": label,
                "attributes": attributes,
            }
        )
    rendered_edges: list[JsonObject] = []
    relationships: list[JsonObject] = []
    for link in sorted(admitted["links"], key=lambda row: row["id"]):
        identity = f"e{len(relationships)}"
        meaning = text(
            assessed("Supplied decomposition relationship", link)
            + f" | Supplied status: {link['status']}; logical relation not independently established",
            "complete fault-tree decomposition label",
        )
        _quote(meaning)
        start, end = generated[link["from_id"]], generated[link["to_id"]]
        edge_attributes: JsonObject = {
            "canonicalId": link["statement_id"],
            "status": link["status"],
        }
        rendered_edges.append(
            {
                "id": identity,
                "from": start,
                "to": end,
                "label": meaning,
                "attributes": edge_attributes,
            }
        )
        relationships.append(
            {
                "id": identity,
                "from_id": start,
                "to_id": end,
                "kind": "decomposition",
                "source_link_id": link["id"],
                "from_declaration_id": link["from_id"],
                "to_declaration_id": link["to_id"],
                "statement_id": link["statement_id"],
                "status": link["status"],
                "assessment": link["assessment"],
                "attributes": edge_attributes,
                "meaning": meaning,
            }
        )

    reviews: list[JsonObject] = []
    for identity in admitted["review_ids"]:
        row = indexed[identity][1]
        reviews.append(
            {
                **selected_record(identity),
                "reviewer_roles": [
                    selected_record(role_id)
                    for role_id in _canonical_ids(row["reviewer_role_ids"], "roles", indexed)
                ],
                "linked_statements": [
                    selected_record(statement_id)
                    for statement_id in _canonical_ids(
                        row.get("statement_ids", []), "statements", indexed
                    )
                ],
            }
        )
    actions: list[JsonObject] = []
    for identity in admitted["action_ids"]:
        row = indexed[identity][1]
        actions.append(
            {
                **selected_record(identity),
                "recommendation": selected_record(
                    text(row["recommendation_id"], "recommendation id")
                ),
                "owner": selected_record(text(row["owner_role_id"], "action owner")),
                "implementation_evidence": [
                    selected_record(evidence_id)
                    for evidence_id in _canonical_ids(
                        row.get("implementation_evidence_ids", []), "evidence", indexed
                    )
                ],
            }
        )

    render_model: JsonObject = {
        "kind": "faulttree",
        "title": TITLE,
        "description": DESCRIPTION,
        "accessibilityTitle": TITLE,
        "nodes": rendered_nodes,
        "edges": rendered_edges,
        "loops": [],
        "options": {},
        "series": None,
        "baseline": None,
    }
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": supplied,
        "render_model": render_model,
        "bindings": bindings,
        "relationships": relationships,
        "worksheet": {
            "scope": (
                selected_record(admitted["scope_statement_id"])
                if admitted["scope_statement_id"] is not None
                else None
            ),
            "assumptions": [
                selected_record(identity) for identity in admitted["assumption_statement_ids"]
            ],
            "reviews": reviews,
            "decisions": [
                selected_record(identity) for identity in admitted["decision_statement_ids"]
            ],
            "actions": actions,
        },
        "missing_selections": {
            "scope_statement_id": admitted["scope_statement_id"] is None,
            "assumption_statement_ids": not admitted["assumption_statement_ids"],
            "review_ids": not admitted["review_ids"],
            "decision_statement_ids": not admitted["decision_statement_ids"],
            "action_ids": not admitted["action_ids"],
        },
        "source_linked_partial_inventory": True,
        "specialist_structural_validation_performed": False,
        "specialist_structural_validation_required": "validateFaulttree in the public TypeScript consumer",
        "complete_analysis_established": False,
        "causation_established": False,
        "probability_quantification_performed": False,
        "cut_sets_computed": False,
        "independence_assumed": False,
        "method_approval_inferred": False,
        "action_mutation_performed": False,
    }
    return make_view(
        method="faulttree",
        profile=FAULTTREE_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=_serialize(render_model),
        reading=reading,
        limitations=[
            "This is a supplied structural AND/OR fault-tree hypothesis within a partial worksheet, not a complete fault-tree analysis or independently established causation.",
            "Python admission and replay verify canonical references and exact projection, not specialist graph structure. The public consumer must compare the serialization manifest and run validateFaulttree.",
            "This canonical profile excludes every probability declaration, including null and zero. No probabilities, cut sets, Boolean results, truth values or risk estimates are computed.",
            "AND denotes all declared inputs and inclusive OR at least one declared input under the supplied scope and assumptions. Decomposition direction is not physical chronology or causal proof.",
            "A shared event retains one explicit method identity with multiple supplied references; labels do not merge identities and shared use does not establish independence or a common-cause explanation.",
            "Basic events are not further developed at the supplied granularity. The undeveloped kind does not establish absence, occurrence, investigation completeness or likelihood.",
            "Missing scope, assumptions or selections remain explicit; no scope or logic is filled from other records. A completed review is not method approval and an implemented action is not evidence of effectiveness.",
        ],
    )


def verify_faulttree_view(view: object) -> bool:
    """Replay canonical/reference admission; public specialist validation is separate."""
    if not is_object(view):
        return False
    try:
        json_object(view, "fault-tree view", limit=MAX_VIEW_BYTES)
        if view.get("method") != "faulttree" or view.get("profile") != FAULTTREE_PROFILE:
            return False
        reading = require_object(view.get("reading"), context="fault-tree reading")
        expected = project_faulttree(
            reading.get("canonical_record"),
            reading.get("method_spec"),
            expected_fingerprint=text(view.get("record_fingerprint"), "record fingerprint"),
        )
        return canonical_bytes(view) == canonical_bytes(dict(expected))
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        return False
