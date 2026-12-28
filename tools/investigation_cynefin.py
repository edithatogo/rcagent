"""Source-linked Cynefin sensemaking triage views using native Mermaid."""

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

CYNEFIN_PROFILE = "cynefin-sensemaking-triage-1"
DOMAINS = frozenset({"clear", "complicated", "complex", "chaotic", "confused"})
TITLE = "Supplied Cynefin sensemaking and method-selection view"


def project_cynefin(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "Cynefin worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "scope_statement_id",
            "assumption_statement_ids",
            "placements",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "Cynefin worksheet",
    )
    if supplied["schema_version"] != "cynefin-1":
        raise ValueError("cynefin schema_version must be cynefin-1")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="Cynefin scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    placement_rows = rows(supplied["placements"], "Cynefin placement", WORKSHEET_NODE_LIMIT)
    if not placement_rows:
        raise ValueError("Cynefin worksheet requires at least one placement")
    nodes: list[tuple[str, str]] = []
    edges: list[tuple[str, str, str]] = []
    domain_seen: set[str] = set()
    bindings: list[JsonObject] = []
    for row in sorted(placement_rows, key=lambda r: text(r.get("id"), "placement id")):
        shape(
            row,
            set(CLAIM_FIELDS) | {"domain", "proposed_method"},
            set(),
            "Cynefin placement",
        )
        claim = make_claim(row, indexed, context="Cynefin placement")
        domain = text(row["domain"], "Cynefin domain")
        if domain not in DOMAINS:
            raise ValueError(f"unsupported Cynefin domain: {domain}")
        proposed_method = text(row["proposed_method"], "Cynefin proposed_method")
        domain_id = f"domain_{domain}"
        if domain_id not in domain_seen:
            domain_seen.add(domain_id)
            nodes.append((domain_id, f"Cynefin domain: {domain}"))
        label = (
            assessed_label("Sensemaking placement", claim, indexed)
            + f" | proposed method: {proposed_method}"
        )
        nodes.append((claim["id"], label))
        edges.append((domain_id, claim["id"], "supplied classification"))
        bindings.append(
            {
                "id": claim["id"],
                "domain": domain,
                "proposed_method": proposed_method,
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
        "automated_severity_decision": False,
        "automated_pathway_decision": False,
        "causation_established": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="cynefin",
        profile=CYNEFIN_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=flowchart(TITLE, nodes, edges, direction="TB"),
        reading=reading,
        limitations=[
            "Cynefin placements are attributed human sensemaking declarations, not automated severity or review-pathway decisions.",
            "Competing domain placements for the same situation remain visible without collapsing disagreement.",
        ],
    )


def verify_cynefin_view(view: object) -> bool:
    return replay_verify(view, method="cynefin", profile=CYNEFIN_PROFILE, projector=project_cynefin)
