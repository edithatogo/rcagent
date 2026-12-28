"""Source-linked incident review pathway composition views using native Mermaid."""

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

REVIEW_ROUTES_PROFILE = "review-route-composition-1"
ROUTE_KINDS = frozenset({"rca", "focused_review", "sae", "heaps", "mortality", "other"})
ROUTE_STATES = frozenset({"proposed", "active", "paused", "completed", "withdrawn", "unknown"})
TITLE = "Supplied concurrent incident review pathways"


def project_review_routes(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "review routes worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "scope_statement_id",
            "assumption_statement_ids",
            "routes",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "review routes worksheet",
    )
    if supplied["schema_version"] != "review-routes-1":
        raise ValueError("review_routes schema_version must be review-routes-1")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="review routes scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    route_rows = rows(supplied["routes"], "review route", WORKSHEET_NODE_LIMIT)
    if not route_rows:
        raise ValueError("review routes worksheet requires at least one route")
    nodes: list[tuple[str, str]] = [
        ("case_root", "Canonical synthetic case record (shared source)")
    ]
    edges: list[tuple[str, str, str]] = []
    bindings: list[JsonObject] = []
    for row in sorted(route_rows, key=lambda r: text(r.get("id"), "route id")):
        shape(
            row,
            set(CLAIM_FIELDS) | {"route_kind", "route_state", "authority_status"},
            {"linked_review_ids"},
            "review route",
        )
        claim = make_claim(row, indexed, context="review route")
        rkind = text(row["route_kind"], "review route_kind")
        if rkind not in ROUTE_KINDS:
            raise ValueError(f"unsupported review route_kind: {rkind}")
        rstate = text(row["route_state"], "review route_state")
        if rstate not in ROUTE_STATES:
            raise ValueError(f"unsupported review route_state: {rstate}")
        auth_status = text(row["authority_status"], "review authority_status")
        linked_reviews = (
            canonical_ids(row["linked_review_ids"], "reviews", indexed)
            if "linked_review_ids" in row
            else []
        )
        label = (
            assessed_label(f"Route ({rkind})", claim, indexed)
            + f" | state: {rstate} | authority: {auth_status}"
        )
        nodes.append((claim["id"], label))
        edges.append(("case_root", claim["id"], "concurrent route reference"))
        bindings.append(
            {
                "id": claim["id"],
                "route_kind": rkind,
                "route_state": rstate,
                "authority_status": auth_status,
                "linked_review_ids": linked_reviews,
                "canonical_id": claim["statement_id"],
                "assessment": claim["assessment"],
                "display_label": label,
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
        "worksheet": worksheet,
        "missing_selections": missing,
        "source_linked_partial_inventory": True,
        "concurrent_routes_preserved": True,
        "statutory_authority_conferred": False,
        "causation_established": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="review_routes",
        profile=REVIEW_ROUTES_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=flowchart(TITLE, nodes, edges, direction="TB"),
        reading=reading,
        limitations=[
            "Concurrent review pathways reference the shared canonical record without duplicating evidence or conferring statutory authority.",
            "Authority status is a supplied declaration pending verified local governance evidence.",
        ],
    )


def verify_review_routes_view(view: object) -> bool:
    return replay_verify(
        view,
        method="review_routes",
        profile=REVIEW_ROUTES_PROFILE,
        projector=project_review_routes,
    )
