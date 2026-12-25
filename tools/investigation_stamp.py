"""Evidence-bound partial STAMP/CAST/STPA worksheets using the existing extension."""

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

STAMP_PROFILE = "mit-control-worksheet-1"
STAMP_NODE_LIMIT = 128
MODES = frozenset({"STAMP", "CAST", "STPA"})
NODE_KINDS = frozenset({"controller", "process", "constraint", "unsafe_action"})
LINK_KINDS = frozenset({"control", "feedback", "constraint", "unsafe_action"})
STAMP_LINK_STATUSES = LINK_STATUSES | {"absent"}
UCA_CATEGORIES = frozenset({"not_provided", "provided", "timing_order", "duration"})
CLAIM_FIELDS = {
    "id",
    "statement_id",
    "author_role_id",
    "basis_statement_ids",
    "counterevidence_statement_ids",
}
MODE_TITLES = {
    "STAMP": "STAMP supplied partial control-structure inventory",
    "CAST": "CAST retrospective supplied control contributions",
    "STPA": "STPA prospective supplied partial control worksheet",
}
DESCRIPTION = (
    "Generated synthetic source-linked partial inventory. All roles, contexts, contributions and "
    "relationships are supplied assertions. Missing selections do not establish absence. "
    "No complete analysis, causation, effective control or method approval is inferred."
)
Indexed = dict[str, tuple[str, JsonObject]]


class Claim(TypedDict):
    id: str
    statement_id: str
    assessment: Assessment


class Hazard(Claim):
    loss_ids: list[str]


class Node(Claim):
    kind: str
    responsibility_statement_ids: list[str]
    hazard_ids: list[str]
    control_action_statement_id: str | None
    actual_context_statement_ids: list[str]
    uca_category: str | None


class Link(Claim):
    from_id: str
    to_id: str
    kind: str
    status: str


class Belief(TypedDict):
    controller_id: str
    statement_ids: list[str]


class Scenario(Claim):
    hazard_ids: list[str]
    unsafe_action_ids: list[str]
    control_link_ids: list[str]
    actual_context_statement_ids: list[str]
    controller_beliefs: list[Belief]


class Specification(TypedDict):
    mode: str
    scope_statement_id: str
    losses: list[Claim]
    hazards: list[Hazard]
    nodes: list[Node]
    links: list[Link]
    scenarios: list[Scenario]
    review_ids: list[str]
    decision_statement_ids: list[str]
    action_ids: list[str]


def _shape(row: JsonObject, required: set[str], optional: set[str], context: str) -> None:
    if not required <= set(row) or not set(row) <= required | optional:
        raise ValueError(f"{context} fields are invalid or incomplete")


def _rows(value: object, context: str, limit: int = STAMP_NODE_LIMIT) -> list[JsonObject]:
    if not is_array(value) or len(value) > limit:
        raise ValueError(f"{context} must be a bounded array")
    rows = [require_object(row, context=context) for row in value]
    identifiers = [text(row.get("id"), context + " id") for row in rows]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError(f"duplicate {context} id")
    return rows


def _canonical_ids(value: object, collection: str, indexed: Indexed) -> list[str]:
    identities = factor_identifiers(value, collection + " references")
    if len(identities) > STAMP_NODE_LIMIT:
        raise ValueError("canonical reference list exceeds STAMP worksheet limit")
    return [factor_typed_id(identity, collection, indexed) for identity in identities]


def _method_ids(value: object, context: str, known: set[str]) -> list[str]:
    identities = factor_identifiers(value, context)
    if len(identities) > STAMP_NODE_LIMIT:
        raise ValueError("method reference list exceeds STAMP worksheet limit")
    if any(identity not in known for identity in identities):
        raise ValueError(f"unknown or wrong-role {context}")
    return identities


def _method_id(value: object, context: str, known: set[str]) -> str:
    identity = text(value, context)
    if identity not in known:
        raise ValueError(f"unknown {context}")
    return identity


def _claim(row: JsonObject, indexed: Indexed) -> Claim:
    return {
        "id": text(row["id"], "method occurrence id"),
        "statement_id": factor_typed_id(row["statement_id"], "statements", indexed),
        "assessment": defence_assessment(row, indexed),
    }


def _specification(value: JsonObject, indexed: Indexed) -> Specification:
    _shape(
        value,
        {
            "schema_version",
            "mode",
            "scope_statement_id",
            "losses",
            "hazards",
            "nodes",
            "links",
            "scenarios",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "STAMP worksheet",
    )
    if value["schema_version"] != "stamp-1":
        raise ValueError("unsupported STAMP worksheet version")
    mode = text(value["mode"], "supplied analytical mode")
    if mode not in MODES:
        raise ValueError("unsupported STAMP analytical mode")
    scope = factor_typed_id(value["scope_statement_id"], "statements", indexed)
    losses: list[Claim] = []
    for row in _rows(value["losses"], "loss"):
        _shape(row, CLAIM_FIELDS, {"uncertainty"}, "loss")
        losses.append(_claim(row, indexed))
    loss_ids = {row["id"] for row in losses}
    hazards: list[Hazard] = []
    for row in _rows(value["hazards"], "hazard"):
        _shape(row, CLAIM_FIELDS | {"loss_ids"}, {"uncertainty"}, "hazard")
        hazards.append(
            {
                **_claim(row, indexed),
                "loss_ids": _method_ids(row["loss_ids"], "hazard loss reference", loss_ids),
            }
        )
    hazard_ids = {row["id"] for row in hazards}
    nodes: list[Node] = []
    for row in _rows(value["nodes"], "control node"):
        kind = text(row.get("kind"), "supplied node kind")
        if kind not in NODE_KINDS:
            raise ValueError("unsupported STAMP node kind")
        fields = {"kind"}
        if kind == "controller":
            fields.add("responsibility_statement_ids")
        elif kind == "constraint":
            fields.add("hazard_ids")
        elif kind == "unsafe_action":
            fields.update(
                {"control_action_statement_id", "actual_context_statement_ids", "hazard_ids"}
            )
        optional = {"uncertainty", "UCAcategory"} if kind == "unsafe_action" else {"uncertainty"}
        _shape(row, CLAIM_FIELDS | fields, optional, "control node")
        action = row.get("control_action_statement_id")
        action_id = None if action is None else factor_typed_id(action, "statements", indexed)
        contexts = _canonical_ids(
            row.get("actual_context_statement_ids", []), "statements", indexed
        )
        selected_hazards = _method_ids(
            row.get("hazard_ids", []), "node hazard reference", hazard_ids
        )
        category = (
            text(row["UCAcategory"], "supplied UCA category") if "UCAcategory" in row else None
        )
        if category is not None and category not in UCA_CATEGORIES:
            raise ValueError("unsupported supplied UCA category")
        if (
            mode == "STPA"
            and kind == "unsafe_action"
            and (action_id is None or not contexts or not selected_hazards or category is None)
        ):
            raise ValueError(
                "STPA annotation requires supplied action, actual context, category and hazard linkage"
            )
        nodes.append(
            {
                **_claim(row, indexed),
                "kind": kind,
                "responsibility_statement_ids": _canonical_ids(
                    row.get("responsibility_statement_ids", []), "statements", indexed
                ),
                "hazard_ids": selected_hazards,
                "control_action_statement_id": action_id,
                "actual_context_statement_ids": contexts,
                "uca_category": category,
            }
        )
    node_ids = {row["id"] for row in nodes}
    links: list[Link] = []
    for row in _rows(value["links"], "control link", MAX_EDGES):
        _shape(
            row,
            CLAIM_FIELDS | {"from_id", "to_id", "kind", "status"},
            {"uncertainty"},
            "control link",
        )
        kind, status = (
            text(row["kind"], "supplied link kind"),
            text(row["status"], "supplied link status"),
        )
        if kind not in LINK_KINDS or status not in STAMP_LINK_STATUSES:
            raise ValueError("unsupported supplied STAMP link kind or status")
        links.append(
            {
                **_claim(row, indexed),
                "from_id": _method_id(row["from_id"], "link start", node_ids),
                "to_id": _method_id(row["to_id"], "link end", node_ids),
                "kind": kind,
                "status": status,
            }
        )
    controllers = {row["id"] for row in nodes if row["kind"] == "controller"}
    annotations = {row["id"] for row in nodes if row["kind"] == "unsafe_action"}
    controls = {row["id"] for row in links if row["kind"] == "control"}
    scenarios: list[Scenario] = []
    for row in _rows(value["scenarios"], "scenario"):
        _shape(
            row,
            CLAIM_FIELDS
            | {
                "hazard_ids",
                "unsafe_action_ids",
                "control_link_ids",
                "actual_context_statement_ids",
                "controller_beliefs",
            },
            {"uncertainty"},
            "scenario",
        )
        raw_beliefs = row["controller_beliefs"]
        if not is_array(raw_beliefs) or len(raw_beliefs) > STAMP_NODE_LIMIT:
            raise ValueError("controller beliefs must be a bounded array")
        beliefs: list[Belief] = []
        for raw in raw_beliefs:
            belief = require_object(raw, context="controller belief")
            _shape(belief, {"controller_id", "statement_ids"}, set(), "controller belief")
            beliefs.append(
                {
                    "controller_id": _method_id(
                        belief["controller_id"], "belief controller", controllers
                    ),
                    "statement_ids": _canonical_ids(belief["statement_ids"], "statements", indexed),
                }
            )
        if len({belief["controller_id"] for belief in beliefs}) != len(beliefs):
            raise ValueError("duplicate controller belief group")
        scenarios.append(
            {
                **_claim(row, indexed),
                "hazard_ids": _method_ids(
                    row["hazard_ids"], "scenario hazard reference", hazard_ids
                ),
                "unsafe_action_ids": _method_ids(
                    row["unsafe_action_ids"], "scenario control annotation", annotations
                ),
                "control_link_ids": _method_ids(
                    row["control_link_ids"], "scenario control link", controls
                ),
                "actual_context_statement_ids": _canonical_ids(
                    row["actual_context_statement_ids"], "statements", indexed
                ),
                "controller_beliefs": beliefs,
            }
        )
    decisions = _canonical_ids(value["decision_statement_ids"], "statements", indexed)
    if any(indexed[identity][1]["kind"] != "decision" for identity in decisions):
        raise ValueError("selected decision statement must retain canonical kind=decision")
    return {
        "mode": mode,
        "scope_statement_id": scope,
        "losses": losses,
        "hazards": hazards,
        "nodes": nodes,
        "links": links,
        "scenarios": scenarios,
        "review_ids": _canonical_ids(value["review_ids"], "reviews", indexed),
        "decision_statement_ids": decisions,
        "action_ids": _canonical_ids(value["action_ids"], "actions", indexed),
    }


def _quote(value: str) -> str:
    return extension_quote(value, context="STAMP")


def _serialize(model: JsonObject) -> str:
    """Serialize the existing DiagramModel DTO; no parser or specialist validation."""
    options = require_object(model["options"], context="render options")
    lines = [
        "stamp-beta",
        "title " + _quote(text(model["title"], "diagram title")),
        "accTitle " + _quote(text(model["accessibilityTitle"], "accessible title")),
        "accDescr " + _quote(text(model["description"], "diagram description")),
        "option mode=" + text(options["mode"], "render mode"),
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


def project_stamp(
    record: object,
    method_spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    """Admit canonical bindings and project a worksheet; analyseStamp remains stage two."""
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(method_spec, "STAMP worksheet")
    indexed = entity_index(source)
    spec = _specification(supplied, indexed)
    canonical_relationships = object_rows(source["relationships"])

    def stored(prefix: str, identity: str) -> str:
        return defence_entity_label(prefix, identity, indexed, canonical_relationships)

    def claim_label(prefix: str, row: Claim) -> str:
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
            "complete STAMP assessed claim",
        )

    def claim_reading(prefix: str, row: Claim) -> JsonObject:
        return {**row, "display_label": claim_label(prefix, row)}

    def selected_record(identity: str) -> JsonObject:
        return {
            "canonical_id": identity,
            "record": indexed[identity][1],
            "display_label": stored("Selected existing canonical record", identity),
        }

    bindings: list[JsonObject] = []
    rendered_nodes: list[JsonObject] = []
    generated: dict[str, str] = {}
    annotation_role = (
        "Supplied retrospective control contribution"
        if spec["mode"] == "CAST"
        else "Supplied prospective unsafe control action"
        if spec["mode"] == "STPA"
        else "Supplied control-action annotation"
    )
    for node in sorted(spec["nodes"], key=lambda row: row["id"]):
        identity = f"n{len(bindings)}"
        generated[node["id"]] = identity
        prefix = annotation_role if node["kind"] == "unsafe_action" else "Supplied " + node["kind"]
        parts = [claim_label(prefix, node)]
        for statement_id in node["responsibility_statement_ids"]:
            parts.append(stored("Supplied controller responsibility", statement_id))
        if node["kind"] == "controller" and not node["responsibility_statement_ids"]:
            parts.append("No responsibility selected; absence of responsibility is not established")
        if node["kind"] in {"constraint", "unsafe_action"}:
            parts.append(
                "Selected hazard references: " + (", ".join(node["hazard_ids"]) or "none selected")
            )
        attributes: JsonObject = {"canonicalId": node["statement_id"]}
        if node["kind"] == "unsafe_action":
            action_id = node["control_action_statement_id"]
            parts.append(
                stored("Supplied control action", action_id)
                if action_id is not None
                else "Control action statement not selected"
            )
            contexts = node["actual_context_statement_ids"]
            parts.append(
                "Actual-context assertion IDs: "
                + (", ".join(contexts) or "none selected")
                + "; controller beliefs are a separate worksheet field"
            )
            if contexts:
                attributes["context"] = "Supplied actual-context assertions:\n" + "\n".join(
                    stored("Supplied actual-context assertion", statement_id)
                    for statement_id in contexts
                )
            if node["uca_category"] is not None:
                attributes["UCAcategory"] = node["uca_category"]
            parts.append(
                "Source controller and controlled targets are supplied attachment links; structural validation is separate"
            )
        label = text(" | ".join(parts), "complete STAMP node label")
        _quote(label)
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
    for link in sorted(spec["links"], key=lambda row: row["id"]):
        identity = f"e{len(relationships)}"
        display_kind = (
            "control-contribution"
            if spec["mode"] == "CAST" and link["kind"] == "unsafe_action"
            else link["kind"]
        )
        meaning = text(
            claim_label("Supplied " + display_kind + " relationship", link)
            + f" | Supplied status: {link['status']}; not independently established",
            "complete STAMP link label",
        )
        _quote(meaning)
        start, end = generated[link["from_id"]], generated[link["to_id"]]
        edge_attributes: JsonObject = {
            "kind": link["kind"],
            "status": link["status"],
            "canonicalId": link["statement_id"],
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
                "kind": link["kind"],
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

    control_annotations: list[JsonObject] = []
    for node in spec["nodes"]:
        if node["kind"] != "unsafe_action":
            continue
        control_annotations.append(
            {
                "id": node["id"],
                "role": annotation_role,
                "statement_id": node["statement_id"],
                "control_action_statement_id": node["control_action_statement_id"],
                "actual_context_statement_ids": node["actual_context_statement_ids"],
                "hazard_ids": node["hazard_ids"],
                "UCAcategory": node["uca_category"],
                "source_attachment_link_ids": [
                    link["id"]
                    for link in spec["links"]
                    if link["kind"] == "unsafe_action" and link["to_id"] == node["id"]
                ],
                "target_attachment_link_ids": [
                    link["id"]
                    for link in spec["links"]
                    if link["kind"] == "unsafe_action" and link["from_id"] == node["id"]
                ],
            }
        )
    scenarios: list[JsonObject] = []
    for scenario in spec["scenarios"]:
        scenarios.append(
            {
                **claim_reading("Supplied loss scenario", scenario),
                "hazard_ids": scenario["hazard_ids"],
                "unsafe_action_ids": scenario["unsafe_action_ids"],
                "control_link_ids": scenario["control_link_ids"],
                "actual_context_statement_ids": scenario["actual_context_statement_ids"],
                "actual_context": [
                    selected_record(identity)
                    for identity in scenario["actual_context_statement_ids"]
                ],
                "controller_beliefs": [
                    {
                        **belief,
                        "statements": [
                            selected_record(identity) for identity in belief["statement_ids"]
                        ],
                    }
                    for belief in scenario["controller_beliefs"]
                ],
            }
        )
    reviews: list[JsonObject] = []
    for identity in spec["review_ids"]:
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
    for identity in spec["action_ids"]:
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
    title = MODE_TITLES[spec["mode"]]
    render_model: JsonObject = {
        "kind": "stamp",
        "title": title,
        "description": DESCRIPTION,
        "accessibilityTitle": title,
        "nodes": rendered_nodes,
        "edges": rendered_edges,
        "options": {"mode": spec["mode"]},
        "loops": [],
        "series": None,
        "baseline": None,
    }
    reading: JsonObject = {
        "mode": spec["mode"],
        "canonical_record": source,
        "method_spec": supplied,
        "render_model": render_model,
        "bindings": bindings,
        "relationships": relationships,
        "worksheet": {
            "scope": selected_record(spec["scope_statement_id"]),
            "losses": [claim_reading("Supplied loss", row) for row in spec["losses"]],
            "hazards": [
                {**claim_reading("Supplied hazard", row), "loss_ids": row["loss_ids"]}
                for row in spec["hazards"]
            ],
            "control_annotations": control_annotations,
            "scenarios": scenarios,
            "reviews": reviews,
            "decisions": [selected_record(identity) for identity in spec["decision_statement_ids"]],
            "actions": actions,
        },
        "missing_selections": {
            "loss_ids_for_hazards": [row["id"] for row in spec["hazards"] if not row["loss_ids"]],
            "responsibility_controller_ids": [
                row["id"]
                for row in spec["nodes"]
                if row["kind"] == "controller" and not row["responsibility_statement_ids"]
            ],
            "hazard_ids_for_scenarios": [
                row["id"] for row in spec["scenarios"] if not row["hazard_ids"]
            ],
            "review_ids": not spec["review_ids"],
            "decision_statement_ids": not spec["decision_statement_ids"],
        },
        "source_linked_partial_inventory": True,
        "specialist_structural_validation_performed": False,
        "specialist_structural_validation_required": "analyseStamp in the public TypeScript consumer",
        "complete_analysis_established": False,
        "causation_established": False,
        "method_approval_inferred": False,
        "feedback_presence_inferred": False,
        "action_mutation_performed": False,
        "control_links_inferred": False,
    }
    return make_view(
        method="stamp",
        profile=STAMP_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=_serialize(render_model),
        reading=reading,
        limitations=[
            "This source-linked partial worksheet preserves supplied STAMP, retrospective CAST or prospective STPA mode; these methods are not equivalent.",
            "Python admission and replay verify canonical references and exact projection, not specialist graph structure. The public consumer must compare the serialization manifest and run analyseStamp.",
            "STPA annotations retain controller attachment links, category, control action, actual-context assertions and hazard references; none proves an actual hazard or causal mechanism.",
            "Controller beliefs remain separate from supplied actual-context assertions. Duration categories do not prove that an action is continuous.",
            "Loss scenarios may concern control-action execution without any unsafe control action; no UCA, constraint or path is invented.",
            "Missing selections do not establish absence; a completed review is not method approval, and an implemented action is not evidence of effectiveness.",
            "In CAST mode, raw unsafe_action node and edge kinds are transport identifiers, displayed as supplied retrospective control contributions and supplied control-contribution relationships; these aliases preserve the raw kinds and IDs and do not assign blame.",
        ],
    )


def verify_stamp_view(view: object) -> bool:
    """Replay canonical/reference admission; specialist graph checks remain separate."""
    if not is_object(view):
        return False
    try:
        json_object(view, "STAMP view", limit=MAX_VIEW_BYTES)
        if view.get("method") != "stamp" or view.get("profile") != STAMP_PROFILE:
            return False
        reading = require_object(view.get("reading"), context="STAMP reading")
        expected = project_stamp(
            reading.get("canonical_record"),
            reading.get("method_spec"),
            expected_fingerprint=text(view.get("record_fingerprint"), "record fingerprint"),
        )
        return canonical_bytes(view) == canonical_bytes(dict(expected))
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        return False
