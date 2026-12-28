"""Source-linked organisational learning, lookback and cluster review views."""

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

LEARNING_PROFILE = "organisational-learning-view-1"
ITEM_KINDS = frozenset({"lookback", "cluster", "theme", "indicator", "learning_action", "risk"})
EFFECTIVENESS_STATES = frozenset(
    {"not_evaluated", "pending", "effective_reported", "ineffective_reported", "mixed", "unknown"}
)
TITLE = "Supplied organisational learning and cluster review view"


def project_organisational_learning(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "organisational learning worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "scope_statement_id",
            "assumption_statement_ids",
            "items",
            "links",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "organisational learning worksheet",
    )
    if supplied["schema_version"] != "organisational-learning-1":
        raise ValueError("organisational_learning schema_version must be organisational-learning-1")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="learning scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    item_rows = rows(supplied["items"], "learning item", WORKSHEET_NODE_LIMIT)
    if not item_rows:
        raise ValueError("organisational learning worksheet requires at least one item")
    nodes: list[tuple[str, str]] = []
    bindings: list[JsonObject] = []
    item_ids: set[str] = set()
    for row in sorted(item_rows, key=lambda r: text(r.get("id"), "learning item id")):
        shape(
            row,
            set(CLAIM_FIELDS) | {"item_kind", "source_system", "effectiveness_state"},
            set(),
            "learning item",
        )
        claim = make_claim(row, indexed, context="learning item")
        ikind = text(row["item_kind"], "learning item_kind")
        if ikind not in ITEM_KINDS:
            raise ValueError(f"unsupported learning item_kind: {ikind}")
        source_sys = text(row["source_system"], "learning source_system")
        eff = text(row["effectiveness_state"], "learning effectiveness_state")
        if eff not in EFFECTIVENESS_STATES:
            raise ValueError(f"unsupported learning effectiveness_state: {eff}")
        item_ids.add(claim["id"])
        label = (
            assessed_label(f"{ikind.replace('_', ' ').title()} [{source_sys}]", claim, indexed)
            + f" | effectiveness: {eff}"
        )
        nodes.append((claim["id"], label))
        bindings.append(
            {
                "id": claim["id"],
                "item_kind": ikind,
                "source_system": source_sys,
                "effectiveness_state": eff,
                "canonical_id": claim["statement_id"],
                "assessment": claim["assessment"],
                "display_label": label,
            }
        )

    link_rows = rows(supplied["links"], "learning link", 256)
    edges: list[tuple[str, str, str]] = []
    relationships: list[JsonObject] = []
    for row in sorted(link_rows, key=lambda r: text(r.get("id"), "learning link id")):
        shape(row, set(CLAIM_FIELDS) | {"from_id", "to_id", "relation"}, set(), "learning link")
        claim = make_claim(row, indexed, context="learning link")
        from_id = text(row["from_id"], "learning link from_id")
        to_id = text(row["to_id"], "learning link to_id")
        if from_id not in item_ids or to_id not in item_ids:
            raise ValueError("learning link references an absent item")
        relation = text(row["relation"], "learning link relation")
        edges.append((from_id, to_id, relation))
        relationships.append(
            {
                "id": claim["id"],
                "from_id": from_id,
                "to_id": to_id,
                "relation": relation,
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
        "effectiveness_independently_verified": False,
        "causation_established": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="organisational_learning",
        profile=LEARNING_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=flowchart(TITLE, nodes, edges, direction="LR"),
        reading=reading,
        limitations=[
            "Aggregate lookback, cluster and learning views preserve source-system boundaries without establishing causation.",
            "Reported effectiveness states are distinct from implementation and are not independently verified.",
        ],
    )


def verify_organisational_learning_view(view: object) -> bool:
    return replay_verify(
        view,
        method="organisational_learning",
        profile=LEARNING_PROFILE,
        projector=project_organisational_learning,
    )
