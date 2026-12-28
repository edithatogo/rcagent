"""Source-linked Event Modeling / Eventstorming views using native Mermaid."""

from __future__ import annotations

from tools.investigation_representations import (
    View,
    admit_record,
    entity_index,
    flowchart,
    json_object,
    make_view,
    text,
)
from tools.investigation_worksheet import (
    CLAIM_FIELDS,
    WORKSHEET_NODE_LIMIT,
    assessed_label,
    canonical_ids,
    make_claim,
    optional_statement,
    replay_verify,
    resolve_worksheet,
    rows,
    shape,
)
from tools.json_shapes import JsonObject

EVENTMODELING_PROFILE = "event-command-readmodel-1"
ELEMENT_KINDS = frozenset({"command", "event", "read_model", "policy", "actor", "gap"})
LINK_KINDS = frozenset({"triggers", "produces", "updates", "reads", "unknown_order"})
TITLE = "Supplied event-command-read-model chronology"


def project_eventmodeling(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "event modeling worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "scope_statement_id",
            "assumption_statement_ids",
            "elements",
            "links",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "event modeling worksheet",
    )
    if supplied["schema_version"] != "eventmodeling-1":
        raise ValueError("eventmodeling schema_version must be eventmodeling-1")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="event modeling scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    elem_rows = rows(supplied["elements"], "event modeling element", WORKSHEET_NODE_LIMIT)
    if not elem_rows:
        raise ValueError("event modeling worksheet requires at least one element")
    nodes: list[tuple[str, str]] = []
    bindings: list[JsonObject] = []
    elem_ids: set[str] = set()
    for row in sorted(elem_rows, key=lambda r: text(r.get("id"), "element id")):
        shape(row, set(CLAIM_FIELDS) | {"kind"}, {"time_order"}, "event modeling element")
        kind = text(row["kind"], "event modeling element kind")
        if kind not in ELEMENT_KINDS:
            raise ValueError(f"unsupported event modeling element kind: {kind}")
        claim = make_claim(row, indexed, context="event modeling element")
        order_label = (
            text(row["time_order"], "event modeling time_order")
            if "time_order" in row
            else "unspecified order"
        )
        elem_ids.add(claim["id"])
        label = assessed_label(kind.replace("_", " ").title(), claim, indexed) + f" | {order_label}"
        nodes.append((claim["id"], label))
        bindings.append(
            {
                "id": claim["id"],
                "kind": kind,
                "canonical_id": claim["statement_id"],
                "time_order": order_label,
                "assessment": claim["assessment"],
                "display_label": label,
            }
        )

    link_rows = rows(supplied["links"], "event modeling link", 256)
    edges: list[tuple[str, str, str]] = []
    relationships: list[JsonObject] = []
    for row in sorted(link_rows, key=lambda r: text(r.get("id"), "link id")):
        shape(row, set(CLAIM_FIELDS) | {"from_id", "to_id", "kind"}, set(), "event modeling link")
        claim = make_claim(row, indexed, context="event modeling link")
        from_id = text(row["from_id"], "event modeling link from_id")
        to_id = text(row["to_id"], "event modeling link to_id")
        if from_id not in elem_ids or to_id not in elem_ids:
            raise ValueError("event modeling link references an absent element")
        kind = text(row["kind"], "event modeling link kind")
        if kind not in LINK_KINDS:
            raise ValueError(f"unsupported event modeling link kind: {kind}")
        edges.append((from_id, to_id, kind.replace("_", " ")))
        relationships.append(
            {
                "id": claim["id"],
                "from_id": from_id,
                "to_id": to_id,
                "kind": kind,
                "canonical_id": claim["statement_id"],
                "assessment": claim["assessment"],
            }
        )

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
        "bindings": bindings,
        "relationships": relationships,
        "worksheet": worksheet,
        "missing_selections": missing,
        "source_linked_partial_inventory": True,
        "causation_established": False,
        "quantitative_time_scale": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="eventmodeling",
        profile=EVENTMODELING_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=flowchart(TITLE, nodes, edges, direction="LR"),
        reading=reading,
        limitations=[
            "Native Mermaid flowchart representation distinguishing commands, events, read models, policies, actors and gaps.",
            "Supplied links and order labels do not prove physical timing, system execution or causation.",
        ],
    )


def verify_eventmodeling_view(view: object) -> bool:
    return replay_verify(
        view,
        method="eventmodeling",
        profile=EVENTMODELING_PROFILE,
        projector=project_eventmodeling,
    )
