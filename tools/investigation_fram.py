"""Source-linked FRAM / Safety-II coupling views using the existing extension."""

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
from tools.json_shapes import JsonObject

FRAM_PROFILE = "hollnagel-fram-coupling-1"
ASPECTS = ("input", "output", "precondition", "resource", "control", "time")
RECEIVING_ASPECTS = frozenset({"I", "P", "R", "C", "T"})
ROLES = frozenset({"foreground", "background_source", "background_sink"})
TITLE = "Supplied FRAM functional coupling hypothesis"
DESCRIPTION = (
    "Generated synthetic source-linked FRAM worksheet. Couplings express supplied functional "
    "dependencies across six aspects, not causal fault arrows or performance variability proof."
)


def project_fram(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "FRAM worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "scope_statement_id",
            "assumption_statement_ids",
            "functions",
            "couplings",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "FRAM worksheet",
    )
    if supplied["schema_version"] != "fram-1":
        raise ValueError("fram schema_version must be fram-1")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="FRAM scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    fn_rows = rows(supplied["functions"], "FRAM function", WORKSHEET_NODE_LIMIT)
    if not fn_rows:
        raise ValueError("FRAM worksheet requires at least one function")
    parsed_fns: list[tuple[Claim, dict[str, str], str, str | None]] = []
    fn_ids: set[str] = set()
    for row in fn_rows:
        shape(
            row,
            set(CLAIM_FIELDS) | set(ASPECTS),
            {"role", "variability"},
            "FRAM function",
        )
        claim = make_claim(row, indexed, context="FRAM function")
        aspects = {aspect: text(row[aspect], f"FRAM function {aspect}") for aspect in ASPECTS}
        role = text(row["role"], "FRAM function role") if "role" in row else "foreground"
        if role not in ROLES:
            raise ValueError(f"unsupported FRAM function role: {role}")
        variability = (
            text(row["variability"], "FRAM function variability") if "variability" in row else None
        )
        fn_ids.add(claim["id"])
        parsed_fns.append((claim, aspects, role, variability))

    coupling_rows = rows(supplied["couplings"], "FRAM coupling", MAX_EDGES)
    parsed_couplings: list[tuple[Claim, str, str, str, str, str]] = []
    for row in coupling_rows:
        shape(
            row,
            set(CLAIM_FIELDS) | {"from_id", "to_id", "from_aspect", "to_aspect", "status"},
            set(),
            "FRAM coupling",
        )
        claim = make_claim(row, indexed, context="FRAM coupling")
        from_id = text(row["from_id"], "FRAM coupling from_id")
        to_id = text(row["to_id"], "FRAM coupling to_id")
        if from_id not in fn_ids or to_id not in fn_ids:
            raise ValueError("FRAM coupling references an absent function")
        from_aspect = text(row["from_aspect"], "FRAM coupling from_aspect")
        if from_aspect != "O":
            raise ValueError("FRAM coupling from_aspect must be O")
        to_aspect = text(row["to_aspect"], "FRAM coupling to_aspect")
        if to_aspect not in RECEIVING_ASPECTS:
            raise ValueError(f"unsupported FRAM coupling to_aspect: {to_aspect}")
        status = text(row["status"], "FRAM coupling status")
        if status not in LINK_STATUSES:
            raise ValueError(f"unsupported FRAM coupling status: {status}")
        parsed_couplings.append((claim, from_id, to_id, from_aspect, to_aspect, status))

    generated: dict[str, str] = {}
    rendered_nodes: list[JsonObject] = []
    bindings: list[JsonObject] = []
    for idx, (claim, aspects, role, variability) in enumerate(
        sorted(parsed_fns, key=lambda item: item[0]["id"])
    ):
        identity = f"n{idx}"
        generated[claim["id"]] = identity
        label = text(assessed_label("Supplied function", claim, indexed), "FRAM function label")
        extension_quote(label)
        attrs: JsonObject = {"canonicalId": claim["statement_id"], "role": role, **aspects}
        if variability is not None:
            attrs["variability"] = variability
        rendered_nodes.append(
            {"id": identity, "type": "function", "label": label, "attributes": attrs}
        )
        bindings.append(
            {
                "id": identity,
                "kind": "function",
                "declaration_id": claim["id"],
                "canonical_id": claim["statement_id"],
                "display_label": label,
                "attributes": attrs,
            }
        )

    rendered_edges: list[JsonObject] = []
    relationships: list[JsonObject] = []
    for idx, (claim, from_id, to_id, from_aspect, to_aspect, status) in enumerate(
        sorted(parsed_couplings, key=lambda item: item[0]["id"])
    ):
        identity = f"e{idx}"
        meaning = text(
            assessed_label("Supplied functional coupling", claim, indexed)
            + f" | {from_aspect}->{to_aspect} | status: {status}",
            "FRAM coupling label",
        )
        extension_quote(meaning)
        edge_attrs: JsonObject = {
            "canonicalId": claim["statement_id"],
            "fromAspect": from_aspect,
            "toAspect": to_aspect,
            "status": status,
        }
        start, end = generated[from_id], generated[to_id]
        rendered_edges.append(
            {
                "id": identity,
                "from": start,
                "to": end,
                "label": meaning,
                "attributes": edge_attrs,
            }
        )
        relationships.append(
            {
                "id": identity,
                "from_id": start,
                "to_id": end,
                "kind": "coupling",
                "source_link_id": claim["id"],
                "from_declaration_id": from_id,
                "to_declaration_id": to_id,
                "statement_id": claim["statement_id"],
                "status": status,
                "assessment": claim["assessment"],
                "attributes": edge_attrs,
                "meaning": meaning,
            }
        )

    render_model: JsonObject = {
        "kind": "fram",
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
        "specialist_structural_validation_required": "validateFram in the public TypeScript consumer",
        "complete_analysis_established": False,
        "causation_established": False,
        "resonance_quantified": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="fram",
        profile=FRAM_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=serialize_extension_model(render_model),
        reading=reading,
        limitations=[
            "Supplied FRAM six-aspect functional couplings only; not causal fault paths or observed performance resonance.",
            "Python admission replays canonical references; validateFram in the public TypeScript consumer owns aspect, role and coupling validation.",
            "Unfilled aspects retain explicit unknown or not_applicable declarations; variability belongs to functions, never couplings.",
        ],
    )


def verify_fram_view(view: object) -> bool:
    return replay_verify(
        view,
        method="fram",
        profile=FRAM_PROFILE,
        projector=project_fram,
    )
