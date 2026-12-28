"""Source-linked inventory of supplied decision-time and assistance declarations."""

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

DECISION_DISPLAY_PROFILE = "decision-time-abstention-1"
COMPARTMENTS = frozenset({"available_at_decision_time", "retrospective_only", "unknown"})
ASSIST_STATES = frozenset(
    {"abstained", "insufficient_evidence", "suggestion_unqualified", "human_only", "unavailable"}
)
TITLE = "Supplied decision-time uncertainty and abstention inventory"


def project_decision_display(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "decision display worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "scope_statement_id",
            "assumption_statement_ids",
            "decision_points",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "decision display worksheet",
    )
    if supplied["schema_version"] != "decision-display-1":
        raise ValueError("decision_display schema_version must be decision-display-1")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="decision display scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    dp_rows = rows(supplied["decision_points"], "decision point", WORKSHEET_NODE_LIMIT)
    if not dp_rows:
        raise ValueError("decision display worksheet requires at least one decision point")
    nodes: list[tuple[str, str]] = []
    bindings: list[JsonObject] = []
    for row in sorted(dp_rows, key=lambda r: text(r.get("id"), "decision point id")):
        shape(
            row,
            set(CLAIM_FIELDS) | {"compartment", "assistance_state", "uncertainty_note"},
            {"human_authority_role_id"},
            "decision point",
        )
        claim = make_claim(row, indexed, context="decision point")
        compartment = text(row["compartment"], "decision point compartment")
        if compartment not in COMPARTMENTS:
            raise ValueError(f"unsupported decision point compartment: {compartment}")
        assist_state = text(row["assistance_state"], "decision point assistance_state")
        if assist_state not in ASSIST_STATES:
            raise ValueError(f"unsupported decision point assistance_state: {assist_state}")
        uncertainty = text(row["uncertainty_note"], "decision point uncertainty_note")
        authority_role = (
            canonical_ids([row["human_authority_role_id"]], "roles", indexed)[0]
            if "human_authority_role_id" in row
            else None
        )
        label = (
            assessed_label(f"Decision point [declared {compartment}]", claim, indexed)
            + f" | assist: {assist_state} | uncertainty: {uncertainty}"
        )
        nodes.append((claim["id"], label))
        bindings.append(
            {
                "id": claim["id"],
                "compartment": compartment,
                "assistance_state": assist_state,
                "uncertainty_note": uncertainty,
                "human_authority_role_id": authority_role,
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
        "model_qualification_established": False,
        "clinical_authority_delegated": False,
        "chronology_inferred": False,
        "decision_time_admission_performed": False,
        "retrospective_leakage_prevented_by_compartment": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="decision_display",
        profile=DECISION_DISPLAY_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=flowchart(TITLE, nodes, [], direction="TB"),
        reading=reading,
        limitations=[
            "Information compartments are supplied declarations; this inventory does not verify temporal availability or recipient entitlement.",
            "Decision identifiers and presentation order do not establish chronological relationships.",
            "Use the existing D3-admitted decision-time view for recipient/cutoff availability; this inventory performs no D3 admission.",
            "Assistance states and selected human-authority roles are supplied annotations, not model qualification or delegated clinical authority.",
        ],
    )


def verify_decision_display_view(view: object) -> bool:
    return replay_verify(
        view,
        method="decision_display",
        profile=DECISION_DISPLAY_PROFILE,
        projector=project_decision_display,
    )
