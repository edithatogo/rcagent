"""Source-linked causal-loop hypothesis diagrams using the existing extension."""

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

CAUSALLOOP_PROFILE = "system-dynamics-cld-1"
POLARITIES = frozenset({"+", "-", "?"})
TITLE = "Supplied causal-loop feedback hypothesis"
DESCRIPTION = (
    "Generated synthetic source-linked causal-loop worksheet. Polarity signs and feedback loops "
    "represent supplied response-direction hypotheses, not empirical causal estimates or "
    "validated system dynamics models."
)


def project_causalloop(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "causal-loop worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "scope_statement_id",
            "assumption_statement_ids",
            "nodes",
            "links",
            "loops",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "causal-loop worksheet",
    )
    if supplied["schema_version"] != "causalloop-1":
        raise ValueError("causalloop schema_version must be causalloop-1")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="causal-loop scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    node_rows = rows(supplied["nodes"], "causal-loop variable", WORKSHEET_NODE_LIMIT)
    if not node_rows:
        raise ValueError("causal-loop worksheet requires at least one variable")
    parsed_nodes: list[tuple[Claim, str | None]] = []
    node_ids: set[str] = set()
    for row in node_rows:
        shape(row, set(CLAIM_FIELDS), {"version"}, "causal-loop variable")
        claim = make_claim(row, indexed, context="causal-loop variable")
        version = text(row["version"], "causal-loop variable version") if "version" in row else None
        node_ids.add(claim["id"])
        parsed_nodes.append((claim, version))

    link_rows = rows(supplied["links"], "causal-loop link", MAX_EDGES)
    parsed_links: list[tuple[Claim, str, str, str, str, bool | str | None]] = []
    link_ids: set[str] = set()
    for row in link_rows:
        shape(
            row,
            set(CLAIM_FIELDS) | {"from_id", "to_id", "sign", "status"},
            {"delay"},
            "causal-loop link",
        )
        claim = make_claim(row, indexed, context="causal-loop link")
        from_id = text(row["from_id"], "causal-loop link from_id")
        to_id = text(row["to_id"], "causal-loop link to_id")
        if from_id not in node_ids or to_id not in node_ids:
            raise ValueError("causal-loop link references an absent variable")
        sign = text(row["sign"], "causal-loop link sign")
        if sign not in POLARITIES:
            raise ValueError(f"unsupported causal-loop polarity sign: {sign}")
        status = text(row["status"], "causal-loop link status")
        if status not in LINK_STATUSES:
            raise ValueError(f"unsupported causal-loop link status: {status}")
        delay_val: bool | str | None = None
        if "delay" in row:
            raw_delay = row["delay"]
            if isinstance(raw_delay, bool):
                delay_val = raw_delay
            else:
                delay_val = text(raw_delay, "causal-loop link delay")
        link_ids.add(claim["id"])
        parsed_links.append((claim, from_id, to_id, sign, status, delay_val))

    loop_rows = rows(supplied["loops"], "causal-loop loop", 64)
    parsed_loops: list[tuple[str, list[str]]] = []
    for row in loop_rows:
        shape(row, {"id", "link_ids"}, set(), "causal-loop loop")
        loop_id = text(row["id"], "causal-loop loop id")
        raw_edges = row["link_ids"]
        if not is_array(raw_edges) or not raw_edges or len(raw_edges) > 64:
            raise ValueError("causal-loop loop link_ids must be a non-empty bounded array")
        edge_refs = [text(item, "causal-loop loop link id") for item in raw_edges]
        if any(ref not in link_ids for ref in edge_refs):
            raise ValueError("causal-loop loop references an absent link")
        parsed_loops.append((loop_id, edge_refs))

    generated_nodes: dict[str, str] = {}
    rendered_nodes: list[JsonObject] = []
    bindings: list[JsonObject] = []
    for idx, (claim, version) in enumerate(sorted(parsed_nodes, key=lambda item: item[0]["id"])):
        identity = f"n{idx}"
        generated_nodes[claim["id"]] = identity
        label = text(assessed_label("Supplied variable", claim, indexed), "causal-loop node label")
        extension_quote(label)
        attrs: JsonObject = {"canonicalId": claim["statement_id"]}
        if version is not None:
            attrs["version"] = version
        rendered_nodes.append(
            {"id": identity, "type": "variable", "label": label, "attributes": attrs}
        )
        bindings.append(
            {
                "id": identity,
                "kind": "variable",
                "declaration_id": claim["id"],
                "canonical_id": claim["statement_id"],
                "display_label": label,
                "attributes": attrs,
            }
        )

    generated_edges: dict[str, str] = {}
    rendered_edges: list[JsonObject] = []
    relationships: list[JsonObject] = []
    for idx, (claim, from_id, to_id, sign, status, delay_val) in enumerate(
        sorted(parsed_links, key=lambda item: item[0]["id"])
    ):
        identity = f"e{idx}"
        generated_edges[claim["id"]] = identity
        meaning = text(
            assessed_label("Supplied influence hypothesis", claim, indexed)
            + f" | sign: {sign} | status: {status}",
            "causal-loop link label",
        )
        extension_quote(meaning)
        edge_attrs: JsonObject = {
            "canonicalId": claim["statement_id"],
            "sign": sign,
            "status": status,
        }
        if delay_val is not None:
            edge_attrs["delay"] = delay_val
        start, end = generated_nodes[from_id], generated_nodes[to_id]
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
                "kind": "influence",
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

    rendered_loops: list[JsonObject] = []
    loop_bindings: list[JsonObject] = []
    for idx, (loop_id, edge_refs) in enumerate(sorted(parsed_loops, key=lambda item: item[0])):
        identity = f"l{idx}"
        mapped_edges = [generated_edges[ref] for ref in edge_refs]
        rendered_loops.append({"id": identity, "edges": mapped_edges})
        loop_bindings.append(
            {"id": identity, "declaration_id": loop_id, "source_link_ids": edge_refs}
        )

    render_model: JsonObject = {
        "kind": "causalloop",
        "title": TITLE,
        "description": DESCRIPTION,
        "accessibilityTitle": TITLE,
        "nodes": rendered_nodes,
        "edges": rendered_edges,
        "loops": rendered_loops,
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
        "loops": loop_bindings,
        "worksheet": worksheet,
        "missing_selections": missing,
        "source_linked_partial_inventory": True,
        "specialist_structural_validation_performed": False,
        "specialist_structural_validation_required": "validateCausalloop in the public TypeScript consumer",
        "complete_analysis_established": False,
        "causation_established": False,
        "simulation_performed": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="causalloop",
        profile=CAUSALLOOP_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=serialize_extension_model(render_model),
        reading=reading,
        limitations=[
            "Signed arrows and loops represent supplied feedback hypotheses, not empirical causal estimates or quantitative dynamics.",
            "Python admission replays canonical references; validateCausalloop in the public TypeScript consumer owns loop closure and polarity calculation.",
            "Unknown polarity '?' remains explicit and produces unknown loop polarity.",
        ],
    )


def verify_causalloop_view(view: object) -> bool:
    return replay_verify(
        view,
        method="causalloop",
        profile=CAUSALLOOP_PROFILE,
        projector=project_causalloop,
    )
