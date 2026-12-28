"""Source-linked participation, Just Culture and open-disclosure governance views."""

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

PARTICIPATION_PROFILE = "participation-disclosure-governance-1"
PARTICIPATION_ROLES = frozenset(
    {"patient_family", "clinician", "staff", "cultural_advisor", "governance", "other"}
)
CONSENT_STATES = frozenset({"recorded", "pending", "declined", "uncertain", "not_applicable"})
CONTEXT_TYPES = frozenset({"open_disclosure", "just_culture", "participation", "support"})
TITLE = "Supplied participation and open-disclosure governance view"


def project_participation(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "participation worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "scope_statement_id",
            "assumption_statement_ids",
            "entries",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "participation worksheet",
    )
    if supplied["schema_version"] != "participation-1":
        raise ValueError("participation schema_version must be participation-1")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="participation scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    entry_rows = rows(supplied["entries"], "participation entry", WORKSHEET_NODE_LIMIT)
    if not entry_rows:
        raise ValueError("participation worksheet requires at least one entry")
    nodes: list[tuple[str, str]] = [("gov_root", "Supplied governance and participation boundary")]
    edges: list[tuple[str, str, str]] = []
    bindings: list[JsonObject] = []
    for row in sorted(entry_rows, key=lambda r: text(r.get("id"), "entry id")):
        shape(
            row,
            set(CLAIM_FIELDS) | {"participant_role", "consent_state", "context_type"},
            set(),
            "participation entry",
        )
        claim = make_claim(row, indexed, context="participation entry")
        prole = text(row["participant_role"], "participant_role")
        if prole not in PARTICIPATION_ROLES:
            raise ValueError(f"unsupported participant_role: {prole}")
        consent = text(row["consent_state"], "consent_state")
        if consent not in CONSENT_STATES:
            raise ValueError(f"unsupported consent_state: {consent}")
        ctype = text(row["context_type"], "context_type")
        if ctype not in CONTEXT_TYPES:
            raise ValueError(f"unsupported context_type: {ctype}")
        label = assessed_label(f"{ctype} ({prole})", claim, indexed) + f" | consent: {consent}"
        nodes.append((claim["id"], label))
        edges.append(("gov_root", claim["id"], ctype.replace("_", " ")))
        bindings.append(
            {
                "id": claim["id"],
                "participant_role": prole,
                "consent_state": consent,
                "context_type": ctype,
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
        "consent_verified": False,
        "legal_or_employment_decision": False,
        "non_punitive_boundary_preserved": True,
        "method_approval_inferred": False,
    }
    return make_view(
        method="participation",
        profile=PARTICIPATION_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=flowchart(TITLE, nodes, edges, direction="TB"),
        reading=reading,
        limitations=[
            "Consent and participation states are supplied declarations; uncertain or pending consent remains explicit.",
            "This view does not confer legal, employment, open-disclosure or cultural-safety authority.",
        ],
    )


def verify_participation_view(view: object) -> bool:
    return replay_verify(
        view,
        method="participation",
        profile=PARTICIPATION_PROFILE,
        projector=project_participation,
    )
