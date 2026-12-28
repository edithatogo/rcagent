"""Source-linked structural event-tree hypotheses using the existing extension."""

from __future__ import annotations

from tools.investigation_defences import LINK_STATUSES
from tools.investigation_representations import (
    MAX_EDGES,
    View,
    admit_record,
    entity_index,
    extension_quote,
    json_object,
    make_view,
    text,
)
from tools.investigation_worksheet import (
    CLAIM_FIELDS,
    WORKSHEET_NODE_LIMIT,
    Claim,
    assessed_label,
    canonical_ids,
    make_claim,
    optional_statement,
    replay_verify,
    resolve_worksheet,
    rows,
    serialize_extension_model,
    shape,
)
from tools.json_shapes import JsonObject, is_array

EVENTTREE_PROFILE = "iec-eventtree-structure-1"
NODE_KINDS = frozenset({"initiating", "branch", "outcome"})
NODE_DESCRIPTIONS = {
    "initiating": "Supplied initiating condition",
    "branch": "Supplied branching safety/response function",
    "outcome": "Supplied terminal consequence outcome",
}
TITLE = "Supplied event-tree conditional branching hypothesis"
DESCRIPTION = (
    "Generated synthetic source-linked partial event-tree worksheet. Stages and branches are "
    "supplied conditional histories, not empirical failure rates or proven causation. "
    "Probabilities are preserved strictly as supplied declarations or null unknowns."
)


def project_eventtree(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "event-tree worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "scope_statement_id",
            "assumption_statement_ids",
            "stages",
            "nodes",
            "links",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "event-tree worksheet",
    )
    if supplied["schema_version"] != "eventtree-1":
        raise ValueError("event-tree schema_version must be eventtree-1")
    indexed = entity_index(source)

    raw_stages = supplied["stages"]
    if not is_array(raw_stages) or not raw_stages or len(raw_stages) > 16:
        raise ValueError("event-tree stages must be a non-empty bounded array")
    stages = [text(item, "event-tree stage name") for item in raw_stages]
    if len(stages) != len(set(stages)):
        raise ValueError("event-tree stage names must be distinct")

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="event-tree scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    node_rows = rows(supplied["nodes"], "event-tree node", WORKSHEET_NODE_LIMIT)
    if not node_rows:
        raise ValueError("event-tree worksheet requires at least one node")
    parsed_nodes: list[tuple[str, Claim, JsonObject]] = []
    node_ids: set[str] = set()
    for row in node_rows:
        shape(
            row,
            set(CLAIM_FIELDS) | {"kind"},
            {"stage", "exhaustive"},
            "event-tree node",
        )
        kind = text(row["kind"], "event-tree node kind")
        if kind not in NODE_KINDS:
            raise ValueError(f"unsupported event-tree node kind: {kind}")
        claim = make_claim(row, indexed, context="event-tree node")
        node_ids.add(claim["id"])
        attrs: JsonObject = {"canonicalId": claim["statement_id"]}
        if "stage" in row:
            stage_val = row["stage"]
            if isinstance(stage_val, bool) or not isinstance(stage_val, int):
                raise ValueError("event-tree node stage must be an integer")
            attrs["stage"] = stage_val
        if "exhaustive" in row:
            ex_val = row["exhaustive"]
            if not isinstance(ex_val, bool):
                raise ValueError("event-tree node exhaustive must be a boolean")
            attrs["exhaustive"] = ex_val
        parsed_nodes.append((kind, claim, attrs))

    link_rows = rows(supplied["links"], "event-tree link", MAX_EDGES)
    parsed_links: list[tuple[Claim, str, str, str, str, JsonObject]] = []
    for row in link_rows:
        shape(
            row,
            set(CLAIM_FIELDS) | {"from_id", "to_id", "branch_label", "status", "probability"},
            {"skips", "numerator", "denominator"},
            "event-tree link",
        )
        claim = make_claim(row, indexed, context="event-tree link")
        from_id = text(row["from_id"], "event-tree link from_id")
        to_id = text(row["to_id"], "event-tree link to_id")
        if from_id not in node_ids or to_id not in node_ids:
            raise ValueError("event-tree link references an absent node")
        status = text(row["status"], "event-tree link status")
        if status not in LINK_STATUSES:
            raise ValueError(f"unsupported event-tree link status: {status}")
        branch_label = text(row["branch_label"], "event-tree branch label")
        prob = row["probability"]
        if prob is not None and (
            isinstance(prob, bool)
            or not isinstance(prob, (int, float))
            or not (0.0 <= float(prob) <= 1.0)
        ):
            raise ValueError("event-tree link probability must be null or in [0, 1]")
        edge_attrs: JsonObject = {
            "canonicalId": claim["statement_id"],
            "status": status,
            "probability": prob,
        }
        if "skips" in row:
            skips_val = row["skips"]
            if not is_array(skips_val) or not all(
                not isinstance(s, bool) and isinstance(s, int) for s in skips_val
            ):
                raise ValueError("event-tree link skips must be an integer array")
            edge_attrs["skips"] = skips_val
        if "numerator" in row or "denominator" in row:
            if "numerator" not in row or "denominator" not in row:
                raise ValueError("event-tree link counts require both numerator and denominator")
            num, den = row["numerator"], row["denominator"]
            if (
                isinstance(num, bool)
                or not isinstance(num, int)
                or isinstance(den, bool)
                or not isinstance(den, int)
            ):
                raise ValueError("event-tree counts must be integers")
            edge_attrs["numerator"] = num
            edge_attrs["denominator"] = den
        parsed_links.append((claim, from_id, to_id, branch_label, status, edge_attrs))

    generated: dict[str, str] = {}
    rendered_nodes: list[JsonObject] = []
    bindings: list[JsonObject] = []
    for idx, (kind, claim_obj, attrs_json) in enumerate(
        sorted(parsed_nodes, key=lambda item: item[1]["id"])
    ):
        identity = f"n{idx}"
        decl_id = claim_obj["id"]
        generated[decl_id] = identity
        label = text(
            assessed_label(NODE_DESCRIPTIONS[kind], claim_obj, indexed),
            "event-tree node label",
        )
        extension_quote(label)
        rendered_nodes.append(
            {"id": identity, "type": kind, "label": label, "attributes": attrs_json}
        )
        bindings.append(
            {
                "id": identity,
                "kind": kind,
                "declaration_id": decl_id,
                "canonical_id": claim_obj["statement_id"],
                "display_label": label,
                "attributes": attrs_json,
            }
        )

    rendered_edges: list[JsonObject] = []
    relationships: list[JsonObject] = []
    for idx, (claim_data, from_id, to_id, branch_label, status, edge_attrs) in enumerate(
        sorted(parsed_links, key=lambda item: item[0]["id"])
    ):
        identity = f"e{idx}"
        extension_quote(branch_label)
        start, end = generated[from_id], generated[to_id]
        rendered_edges.append(
            {
                "id": identity,
                "from": start,
                "to": end,
                "label": branch_label,
                "attributes": edge_attrs,
            }
        )
        relationships.append(
            {
                "id": identity,
                "from_id": start,
                "to_id": end,
                "kind": "branch",
                "source_link_id": claim_data["id"],
                "from_declaration_id": from_id,
                "to_declaration_id": to_id,
                "statement_id": claim_data["statement_id"],
                "status": status,
                "assessment": claim_data["assessment"],
                "attributes": edge_attrs,
                "meaning": branch_label,
            }
        )

    render_model: JsonObject = {
        "kind": "eventtree",
        "title": TITLE,
        "description": DESCRIPTION,
        "accessibilityTitle": TITLE,
        "nodes": rendered_nodes,
        "edges": rendered_edges,
        "loops": [],
        "options": {"stages": stages},
        "series": None,
        "baseline": None,
    }
    worksheet, missing = resolve_worksheet(
        scope_statement_id=scope_id,
        assumption_statement_ids=assumptions,
        review_ids=review_ids,
        decision_statement_ids=decision_ids,
        action_ids=action_ids,
        indexed=indexed,
    )
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": supplied,
        "render_model": render_model,
        "bindings": bindings,
        "relationships": relationships,
        "worksheet": worksheet,
        "missing_selections": missing,
        "source_linked_partial_inventory": True,
        "specialist_structural_validation_performed": False,
        "specialist_structural_validation_required": "validateEventtree in the public TypeScript consumer",
        "complete_analysis_established": False,
        "causation_established": False,
        "empirical_rates_established": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="eventtree",
        profile=EVENTTREE_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=serialize_extension_model(render_model),
        reading=reading,
        limitations=[
            "Supplied event-tree conditional branching structure only; not an empirical failure-rate study or proven causal pathway.",
            "Python admission replays canonical references and projection bytes; validateEventtree in the public TypeScript consumer owns stage ordering, exhaustive probabilities and tree invariants.",
            "Unknown probabilities remain null and are never imputed or normalised.",
        ],
    )


def verify_eventtree_view(view: object) -> bool:
    return replay_verify(
        view,
        method="eventtree",
        profile=EVENTTREE_PROFILE,
        projector=project_eventtree,
    )
