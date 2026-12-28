"""Source-linked Domain Storytelling views using the existing extension."""

from __future__ import annotations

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

DOMAINSTORYTELLING_PROFILE = "domain-storytelling-narrative-1"
MODES = frozenset({"unspecified", "as_done", "as_imagined"})
ACTOR_ICONS = frozenset({"person", "people", "system"})
OBJECT_ICONS = frozenset({"document", "folder", "call", "email", "conversation", "info"})
TITLE = "Supplied Domain Storytelling work narrative"
DESCRIPTION = (
    "Generated synthetic source-linked Domain Storytelling narrative. Step numbers record "
    "supplied narrative order, not measured timing, effectiveness or work-as-done proof."
)


def project_domainstorytelling(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "Domain Storytelling worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "mode",
            "scope_statement_id",
            "assumption_statement_ids",
            "actors",
            "work_objects",
            "sentences",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "Domain Storytelling worksheet",
    )
    if supplied["schema_version"] != "domainstorytelling-1":
        raise ValueError("domainstorytelling schema_version must be domainstorytelling-1")
    mode = text(supplied["mode"], "Domain Storytelling mode")
    if mode not in MODES:
        raise ValueError(f"unsupported Domain Storytelling mode: {mode}")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="DST scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    actor_rows = rows(supplied["actors"], "DST actor", 48)
    if not actor_rows:
        raise ValueError("Domain Storytelling worksheet requires at least one actor")
    object_rows_list = rows(supplied["work_objects"], "DST work object", 48)
    sentence_rows = rows(supplied["sentences"], "DST sentence", WORKSHEET_NODE_LIMIT)
    if not sentence_rows:
        raise ValueError("Domain Storytelling worksheet requires at least one sentence")
    if len(sentence_rows) * 2 > MAX_EDGES:
        raise ValueError("Domain Storytelling worksheet exceeds edge limit")

    generated: dict[str, str] = {}
    rendered_nodes: list[JsonObject] = []
    bindings: list[JsonObject] = []
    entity_types: dict[str, str] = {}

    for row in sorted(actor_rows, key=lambda r: text(r.get("id"), "actor id")):
        shape(row, set(CLAIM_FIELDS) | {"icon"}, set(), "DST actor")
        claim = make_claim(row, indexed, context="DST actor")
        icon = text(row["icon"], "DST actor icon")
        if icon not in ACTOR_ICONS:
            raise ValueError(f"unsupported DST actor icon: {icon}")
        nid = f"n{len(rendered_nodes)}"
        generated[claim["id"]] = nid
        entity_types[claim["id"]] = "actor"
        label = text(assessed_label("Actor", claim, indexed), "DST actor label")
        extension_quote(label)
        rendered_nodes.append(
            {"id": nid, "type": "actor", "label": label, "attributes": {"icon": icon}}
        )
        bindings.append(
            {
                "id": nid,
                "kind": "actor",
                "declaration_id": claim["id"],
                "canonical_id": claim["statement_id"],
                "assessment": claim["assessment"],
                "display_label": label,
            }
        )

    for row in sorted(object_rows_list, key=lambda r: text(r.get("id"), "work object id")):
        shape(row, set(CLAIM_FIELDS) | {"icon"}, set(), "DST work object")
        claim = make_claim(row, indexed, context="DST work object")
        if claim["id"] in generated:
            raise ValueError("duplicate DST entity id across actors and work objects")
        icon = text(row["icon"], "DST work object icon")
        if icon not in OBJECT_ICONS:
            raise ValueError(f"unsupported DST work object icon: {icon}")
        nid = f"n{len(rendered_nodes)}"
        generated[claim["id"]] = nid
        entity_types[claim["id"]] = "work_object"
        label = text(assessed_label("Work object", claim, indexed), "DST work object label")
        extension_quote(label)
        rendered_nodes.append(
            {"id": nid, "type": "work_object", "label": label, "attributes": {"icon": icon}}
        )
        bindings.append(
            {
                "id": nid,
                "kind": "work_object",
                "declaration_id": claim["id"],
                "canonical_id": claim["statement_id"],
                "assessment": claim["assessment"],
                "display_label": label,
            }
        )

    rendered_edges: list[JsonObject] = []
    relationships: list[JsonObject] = []
    parsed_sentences: list[tuple[Claim, int, str, str]] = []
    for row in sentence_rows:
        shape(
            row,
            set(CLAIM_FIELDS) | {"step", "subject_id", "object_id"},
            set(),
            "DST sentence",
        )
        claim = make_claim(row, indexed, context="DST sentence")
        step = row["step"]
        if isinstance(step, bool) or not isinstance(step, int) or step < 1:
            raise ValueError("DST sentence step must be a positive integer")
        subject_id = text(row["subject_id"], "DST sentence subject_id")
        object_id = text(row["object_id"], "DST sentence object_id")
        if subject_id not in entity_types or object_id not in entity_types:
            raise ValueError("DST sentence references an absent actor or work object")
        parsed_sentences.append((claim, step, subject_id, object_id))

    for claim, step, subject_id, object_id in sorted(
        parsed_sentences, key=lambda s: (s[1], s[0]["id"])
    ):
        aid = f"n{len(rendered_nodes)}"
        label = text(assessed_label(f"Step {step}", claim, indexed), "DST activity label")
        extension_quote(label)
        rendered_nodes.append(
            {
                "id": aid,
                "type": "activity",
                "label": label,
                "attributes": {"step": step, "mode": mode, "sentenceId": claim["id"]},
            }
        )
        bindings.append(
            {
                "id": aid,
                "kind": "activity",
                "declaration_id": claim["id"],
                "canonical_id": claim["statement_id"],
                "assessment": claim["assessment"],
                "display_label": label,
            }
        )
        e_subj = f"e{len(rendered_edges)}"
        rendered_edges.append(
            {
                "id": e_subj,
                "from": generated[subject_id],
                "to": aid,
                "label": "acts",
                "attributes": {"kind": "subject"},
            }
        )
        e_obj = f"e{len(rendered_edges)}"
        rendered_edges.append(
            {
                "id": e_obj,
                "from": aid,
                "to": generated[object_id],
                "label": "on",
                "attributes": {"kind": "object"},
            }
        )
        relationships.append(
            {
                "sentence_id": claim["id"],
                "step": step,
                "subject_id": subject_id,
                "object_id": object_id,
                "canonical_id": claim["statement_id"],
                "edge_ids": [e_subj, e_obj],
            }
        )

    render_model: JsonObject = {
        "kind": "domainstorytelling",
        "title": TITLE,
        "description": DESCRIPTION,
        "accessibilityTitle": TITLE,
        "nodes": rendered_nodes,
        "edges": rendered_edges,
        "loops": [],
        "options": {"mode": mode},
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
        "mode": mode,
        "render_model": render_model,
        "bindings": bindings,
        "relationships": relationships,
        "worksheet": worksheet,
        "missing_selections": missing,
        "source_linked_partial_inventory": True,
        "specialist_structural_validation_performed": False,
        "specialist_structural_validation_required": "validateDomainstorytelling in the public TypeScript consumer",
        "causation_established": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="domainstorytelling",
        profile=DOMAINSTORYTELLING_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=serialize_extension_model(render_model),
        reading=reading,
        limitations=[
            "Supplied Domain Storytelling narrative only; step numbers do not establish quantitative timing or causation.",
            "Mode (unspecified, as_done, as_imagined) is a declared viewpoint, not independently verified practice.",
            "Python admission replays canonical references; validateDomainstorytelling owns structure validation.",
        ],
    )


def verify_domainstorytelling_view(view: object) -> bool:
    return replay_verify(
        view,
        method="domainstorytelling",
        profile=DOMAINSTORYTELLING_PROFILE,
        projector=project_domainstorytelling,
    )
