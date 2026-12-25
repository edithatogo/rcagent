"""Source-linked defence placements using the existing Swiss Cheese extension."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from typing import Literal, TypedDict

from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_factors import (
    factor_display_label,
    factor_identifiers,
    factor_typed_id,
)
from tools.investigation_representations import (
    MAX_EDGES,
    MAX_VIEW_BYTES,
    View,
    admit_record,
    entity_index,
    extension_quote,
    flowchart,
    json_object,
    make_view,
    text,
)
from tools.json_shapes import JsonObject, is_array, is_object, object_rows, require_object

SWISS_CHEESE_PROFILE = "reason-2000-defence-layers-1"
SWISS_LAYER_LIMIT = 128
LAYER_STATUSES = frozenset({"unknown", "failed", "effective", "unassessed"})
UNCERTAIN_LINK_STATUSES = frozenset({"hypothesis", "unknown", "unassessed", "contested"})
LINK_STATUSES = UNCERTAIN_LINK_STATUSES | {"observed"}


class Barrier(TypedDict):
    barrier_id: str
    label: str
    factor_ids: list[str]
    action_ids: list[str]


class Assessment(TypedDict):
    author_role_id: str
    basis_statement_ids: list[str]
    counterevidence_statement_ids: list[str]
    uncertainty: str | None


class Layer(Assessment):
    id: str
    barrier_id: str
    order: int
    status: str
    gap_present: bool
    gap: int | float | None


class LayerLink(Assessment):
    id: str
    from_layer_id: str
    to_layer_id: str
    kind: str
    status: str


class Specification(TypedDict):
    barriers: list[Barrier]
    layers: list[Layer]
    links: list[LayerLink]


class Binding(TypedDict):
    id: str
    kind: Literal["layer"]
    canonical_id: None
    layer_id: str
    barrier_id: str
    factor_ids: list[str]
    action_ids: list[str]
    order: int
    status: str
    gap_present: bool
    gap: int | float | None
    display_label: str


def _rows(value: object, context: str, limit: int, *, nonempty: bool = False) -> list[JsonObject]:
    if not is_array(value) or len(value) > limit or (nonempty and not value):
        raise ValueError(f"{context} must be a {'nonempty ' if nonempty else ''}bounded array")
    return [require_object(row, context=context) for row in value]


def _ids(
    value: object,
    context: str,
    collection: str,
    indexed: dict[str, tuple[str, JsonObject]],
) -> list[str]:
    identifiers = factor_identifiers(value, context)
    if len(identifiers) > SWISS_LAYER_LIMIT:
        raise ValueError(f"{context} exceeds the bounded reference limit")
    for identity in identifiers:
        factor_typed_id(identity, collection, indexed)
    return identifiers


def defence_assessment(row: JsonObject, indexed: dict[str, tuple[str, JsonObject]]) -> Assessment:
    return {
        "author_role_id": factor_typed_id(row["author_role_id"], "roles", indexed),
        "basis_statement_ids": _ids(
            row["basis_statement_ids"], "basis_statement_ids", "statements", indexed
        ),
        "counterevidence_statement_ids": _ids(
            row["counterevidence_statement_ids"],
            "counterevidence_statement_ids",
            "statements",
            indexed,
        ),
        "uncertainty": text(row["uncertainty"], "supplied uncertainty")
        if "uncertainty" in row
        else None,
    }


def defence_barriers(value: object, indexed: dict[str, tuple[str, JsonObject]]) -> list[Barrier]:
    """Admit method-scoped barrier identities over existing factors/actions."""
    barriers: list[Barrier] = []
    barrier_ids: set[str] = set()
    for row in _rows(value, "barriers", SWISS_LAYER_LIMIT, nonempty=True):
        if set(row) != {"barrier_id", "label", "factor_ids", "action_ids"}:
            raise ValueError("barrier binding fields are invalid")
        identity = text(row["barrier_id"], "barrier id")
        if identity in barrier_ids:
            raise ValueError("duplicate method-scoped barrier id")
        barrier_ids.add(identity)
        factors = _ids(row["factor_ids"], "factor_ids", "factors", indexed)
        actions = _ids(row["action_ids"], "action_ids", "actions", indexed)
        if not factors and not actions:
            raise ValueError("barrier binding requires at least one canonical factor or action")
        barriers.append(
            {
                "barrier_id": identity,
                "label": text(row["label"], "supplied barrier label"),
                "factor_ids": factors,
                "action_ids": actions,
            }
        )
    return barriers


def _specification(value: JsonObject, indexed: dict[str, tuple[str, JsonObject]]) -> Specification:
    if set(value) != {"schema_version", "barriers", "layers", "links"}:
        raise ValueError("Swiss Cheese specification fields are invalid")
    if value["schema_version"] != "swiss-cheese-1":
        raise ValueError("unsupported Swiss Cheese specification version")
    barriers = defence_barriers(value["barriers"], indexed)
    barrier_ids = {row["barrier_id"] for row in barriers}
    assessment_fields = {"author_role_id", "basis_statement_ids", "counterevidence_statement_ids"}
    layers: list[Layer] = []
    layer_ids: set[str] = set()
    orders: set[int] = set()
    for row in _rows(value["layers"], "layers", SWISS_LAYER_LIMIT, nonempty=True):
        required = {"id", "barrier_id", "order", "status"} | assessment_fields
        if not required <= set(row) or not set(row) <= required | {"uncertainty", "gap"}:
            raise ValueError("layer placement fields are invalid")
        identity, barrier_id = (
            text(row["id"], "layer id"),
            text(row["barrier_id"], "layer barrier id"),
        )
        if identity in layer_ids:
            raise ValueError("duplicate layer id")
        layer_ids.add(identity)
        if barrier_id not in barrier_ids:
            raise ValueError("layer references an unknown barrier binding")
        order = row["order"]
        if isinstance(order, bool) or not isinstance(order, int) or not 0 < order <= 2**53 - 1:
            raise ValueError("layer order must be a positive safe integer")
        if order in orders:
            raise ValueError("layer order must be unique")
        orders.add(order)
        status = text(row["status"], "supplied layer status")
        if status not in LAYER_STATUSES:
            raise ValueError("unsupported supplied layer status")
        gap = row.get("gap")
        if gap is not None and (
            isinstance(gap, bool) or not isinstance(gap, (int, float)) or not 0 <= gap <= 1
        ):
            raise ValueError("gap must be an illustrative position from 0 to 1, null or omitted")
        layers.append(
            {
                "id": identity,
                "barrier_id": barrier_id,
                "order": order,
                "status": status,
                "gap_present": "gap" in row,
                "gap": gap,
                **defence_assessment(row, indexed),
            }
        )
    used = {row["barrier_id"] for row in layers}
    if used != barrier_ids:
        raise ValueError("every selected barrier binding must have a declared layer placement")
    by_id = {row["id"]: row for row in layers}
    positions = {
        row["id"]: index
        for index, row in enumerate(sorted(layers, key=lambda layer: layer["order"]))
    }
    links: list[LayerLink] = []
    link_ids: set[str] = set()
    for row in _rows(value["links"], "links", MAX_EDGES):
        required = {"id", "from_layer_id", "to_layer_id", "kind", "status"} | assessment_fields
        if not required <= set(row) or not set(row) <= required | {"uncertainty"}:
            raise ValueError("layer link fields are invalid")
        identity = text(row["id"], "link id")
        if identity in link_ids:
            raise ValueError("duplicate layer link id")
        link_ids.add(identity)
        start, end = (
            text(row["from_layer_id"], "from_layer_id"),
            text(row["to_layer_id"], "to_layer_id"),
        )
        if start not in by_id or end not in by_id:
            raise ValueError("layer link has an unknown endpoint")
        kind = text(row["kind"], "declared link kind")
        status = text(row["status"], "supplied link status")
        if kind not in {"sequence", "trajectory"} or status not in LINK_STATUSES:
            raise ValueError("unsupported layer link kind or supplied status")
        if by_id[start]["order"] >= by_id[end]["order"]:
            raise ValueError("layer link must advance in declared order, not inferred chronology")
        if kind == "trajectory":
            if positions[end] != positions[start] + 1:
                raise ValueError("trajectory must connect adjacent declared layers")
            endpoints = {by_id[start]["status"], by_id[end]["status"]}
            if "effective" in endpoints:
                raise ValueError("trajectory cannot pass through a layer declared effective")
            if endpoints != {"failed"} and status not in UNCERTAIN_LINK_STATUSES:
                raise ValueError(
                    "trajectory needs an explicit uncertain status unless both endpoints are declared failed"
                )
        links.append(
            {
                "id": identity,
                "from_layer_id": start,
                "to_layer_id": end,
                "kind": kind,
                "status": status,
                **defence_assessment(row, indexed),
            }
        )
    return {"barriers": barriers, "layers": layers, "links": links}


def defence_entity_label(
    prefix: str,
    identity: str,
    indexed: dict[str, tuple[str, JsonObject]],
    canonical_relationships: list[JsonObject],
) -> str:
    parts = [factor_display_label(prefix, identity, [], indexed, canonical_relationships)]
    collection, entity = indexed[identity]
    if collection == "factors":
        entity = indexed[text(entity["statement_id"], "factor statement_id")][1]
        collection = "statements"
    if collection == "statements":
        provenance = require_object(entity["provenance"], context="stored provenance")
        parts.append("Stored provenance: " + canonical_bytes(provenance).decode("utf-8"))
    return text(" | ".join(parts), "defence stored label")


def defence_assessment_label(
    prefix: str,
    row: Assessment,
    indexed: dict[str, tuple[str, JsonObject]],
    canonical_relationships: list[JsonObject],
) -> str:
    def stored(prefix: str, identity: str) -> str:
        return defence_entity_label(prefix, identity, indexed, canonical_relationships)

    parts = [prefix, stored("Supplied assessment author role", row["author_role_id"])]
    if not row["basis_statement_ids"]:
        parts.append("No basis statement selected; this does not establish absence of evidence")
    for identity in row["basis_statement_ids"]:
        parts.append(stored("Selected assessment basis", identity))
    if not row["counterevidence_statement_ids"]:
        parts.append(
            "No counterevidence statement selected; this does not establish absence of counterevidence"
        )
    for identity in row["counterevidence_statement_ids"]:
        parts.append(stored("Selected counterevidence", identity))
    parts.append(
        "Supplied uncertainty: " + row["uncertainty"]
        if row["uncertainty"] is not None
        else "Uncertainty explanation not supplied; certainty not inferred"
    )
    return text(" | ".join(parts), "defence assessment label")


def defence_barrier_label(
    barrier: Barrier,
    indexed: dict[str, tuple[str, JsonObject]],
    canonical_relationships: list[JsonObject],
    *,
    placement_count: int,
    shared_canonical_ids: list[str],
) -> str:
    def stored(prefix: str, identity: str) -> str:
        return defence_entity_label(prefix, identity, indexed, canonical_relationships)

    parts = [f"Method barrier {barrier['barrier_id']}; supplied function: {barrier['label']}"]
    for identity in barrier["factor_ids"]:
        parts.append(
            stored("Bound canonical factor; acceptance is not measured effectiveness", identity)
        )
    for identity in barrier["action_ids"]:
        action = indexed[identity][1]
        parts.append(
            stored(
                "Bound canonical action; implementation and effectiveness remain separate",
                identity,
            )
        )
        parts.append(
            stored(
                "Action recommendation",
                text(action["recommendation_id"], "action recommendation"),
            )
        )
        parts.append(stored("Action owner role", text(action["owner_role_id"], "action owner")))
        if "residual_risk" in action:
            residual_risk = action["residual_risk"]
            if not isinstance(residual_risk, str):
                raise ValueError("stored action residual risk must be a string")
            parts.append("Stored action residual risk: " + residual_risk)
        evidence_values = action.get("implementation_evidence_ids", [])
        if not is_array(evidence_values):
            raise ValueError("stored implementation evidence IDs must be an array")
        evidence = [text(value, "implementation evidence ID") for value in evidence_values]
        if not evidence:
            parts.append("No implementation evidence selected in this action record")
        for evidence_id in evidence:
            parts.append(
                stored("Stored implementation evidence; not effectiveness proof", evidence_id)
            )
    if placement_count > 1:
        parts.append("Repeated barrier identity across placements; not independent defences")
    shared = [
        identity
        for identity in [*barrier["factor_ids"], *barrier["action_ids"]]
        if identity in shared_canonical_ids
    ]
    if shared:
        parts.append(
            "Shared canonical bindings: " + ", ".join(shared) + "; independence not inferred"
        )
    return text(" | ".join(parts), "defence barrier label")


def project_swiss_cheese(
    record: object,
    method_spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
    presentation: str = "swisscheese_beta",
) -> View:
    """Render supplied layer assessments without estimating control reliability."""
    if presentation not in {"swisscheese_beta", "flowchart"}:
        raise ValueError("Swiss Cheese presentation must be swisscheese_beta or flowchart")
    source = admit_record(record, expected_fingerprint, data_class)
    indexed = entity_index(source)
    supplied_spec = deepcopy(json_object(method_spec, "Swiss Cheese specification"))
    spec = _specification(supplied_spec, indexed)
    canonical_relationships = object_rows(source.get("relationships"))
    barrier_map = {row["barrier_id"]: row for row in spec["barriers"]}
    placement_counts = Counter(row["barrier_id"] for row in spec["layers"])
    reference_counts = Counter(
        identity
        for row in spec["barriers"]
        for identity in [*row["factor_ids"], *row["action_ids"]]
    )
    factors = list(
        dict.fromkeys(identity for row in spec["barriers"] for identity in row["factor_ids"])
    )
    actions = list(
        dict.fromkeys(identity for row in spec["barriers"] for identity in row["action_ids"])
    )
    repeated_barriers = [
        row["barrier_id"] for row in spec["barriers"] if placement_counts[row["barrier_id"]] > 1
    ]
    shared_canonical_ids = [
        identity for identity in reference_counts if reference_counts[identity] > 1
    ]

    def assessment(prefix: str, row: Assessment) -> str:
        return defence_assessment_label(prefix, row, indexed, canonical_relationships)

    def barrier_context(barrier: Barrier) -> str:
        return defence_barrier_label(
            barrier,
            indexed,
            canonical_relationships,
            placement_count=placement_counts[barrier["barrier_id"]],
            shared_canonical_ids=shared_canonical_ids,
        )

    bindings: list[Binding] = []
    layer_nodes: dict[str, str] = {}
    for layer in sorted(spec["layers"], key=lambda row: row["order"]):
        barrier = barrier_map[layer["barrier_id"]]
        identity = f"n{len(bindings)}"
        layer_nodes[layer["id"]] = identity
        parts = [
            f"Declared layer {layer['id']}; order {layer['order']} is presentation, not chronology",
            barrier_context(barrier),
            assessment(
                "Supplied layer status: " + layer["status"] + "; not independently established",
                layer,
            ),
        ]
        if layer["gap"] is not None:
            parts.append(
                "Illustrative gap position: "
                + str(layer["gap"])
                + "; not weakness size, probability, independent reliability or measured effectiveness"
            )
        else:
            parts.append(
                "Gap geometry unknown: "
                + ("null supplied" if layer["gap_present"] else "not supplied")
            )
        bindings.append(
            {
                "id": identity,
                "kind": "layer",
                "canonical_id": None,
                "layer_id": layer["id"],
                "barrier_id": layer["barrier_id"],
                "factor_ids": barrier["factor_ids"],
                "action_ids": barrier["action_ids"],
                "order": layer["order"],
                "status": layer["status"],
                "gap_present": layer["gap_present"],
                "gap": layer["gap"],
                "display_label": text(" | ".join(parts), "Swiss Cheese display label"),
            }
        )
    relationships: list[JsonObject] = []
    for row in spec["links"]:
        prefix = (
            f"Supplied {row['kind']} link {row['id']}; status {row['status']}; "
            "not independently established causation, chronology or reliability"
        )
        meaning = assessment(prefix, row)
        relationships.append(
            {
                "id": f"e{len(relationships)}",
                "source_link_id": row["id"],
                "kind": row["kind"],
                "from_id": layer_nodes[row["from_layer_id"]],
                "to_id": layer_nodes[row["to_layer_id"]],
                "from_layer_id": row["from_layer_id"],
                "to_layer_id": row["to_layer_id"],
                "status": row["status"],
                "author_role_id": row["author_role_id"],
                "basis_statement_ids": row["basis_statement_ids"],
                "counterevidence_statement_ids": row["counterevidence_statement_ids"],
                "uncertainty": row["uncertainty"],
                "meaning": meaning,
            }
        )
    title = "Synthetic declared defence layers and separate trajectories"
    if presentation == "swisscheese_beta":
        lines = [
            "swisscheese-beta",
            "title " + extension_quote(title, context="Swiss Cheese"),
            "accTitle "
            + extension_quote(
                "Source-linked Swiss Cheese defence declarations", context="Swiss Cheese"
            ),
            "accDescr "
            + extension_quote(
                "Synthetic layer placements. Gap positions are illustrative, not probabilities, weakness sizes "
                "or effectiveness measurements. Sequence and trajectory are separately supplied. "
                "No independence, chronology or causal proof is inferred.",
                context="Swiss Cheese",
            ),
        ]
        for binding in bindings:
            line = (
                f"node {binding['id']} layer "
                + extension_quote(binding["display_label"], context="Swiss Cheese")
                + f" order={binding['order']} status={binding['status']}"
            )
            if binding["gap_present"]:
                line += " gap=" + canonical_bytes(binding["gap"]).decode("utf-8")
            lines.append(line)
        for row in relationships:
            lines.append(
                f"edge {row['id']} {row['from_id']} -> {row['to_id']} "
                + extension_quote(text(row["meaning"], "link meaning"), context="Swiss Cheese")
                + f" kind={row['kind']} status={row['status']}"
            )
        mermaid = "\n".join(lines) + "\n"
    else:
        mermaid = flowchart(
            title,
            [(row["id"], row["display_label"]) for row in bindings],
            [
                (
                    text(row["from_id"], "from_id"),
                    text(row["to_id"], "to_id"),
                    text(row["meaning"], "meaning"),
                )
                for row in relationships
            ],
        )
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": supplied_spec,
        "presentation": presentation,
        "source_profile": {
            "id": SWISS_CHEESE_PROFILE,
            "author": "James Reason",
            "title": "Human error: models and management",
            "publication_date": "2000-03-18",
            "journal": "BMJ",
            "volume": 320,
            "issue": 7237,
            "pages": "768-770",
            "doi": "10.1136/bmj.320.7237.768",
            "source_url": "https://www.bmj.com/content/320/7237/768",
            "retrieved_on": "2026-12-20",
            "rights_scope": "Original BMJ copyrighted article; method citation only, no copied figure or open-licence claim.",
        },
        "barrier_bindings": [
            {**row, "binding_fingerprint": fingerprint(row)} for row in spec["barriers"]
        ],
        "bindings": bindings,
        "relationships": relationships,
        "unique_barrier_count": len(spec["barriers"]),
        "placement_count": len(spec["layers"]),
        "unique_bound_factor_ids": factors,
        "unique_bound_action_ids": actions,
        "unique_factor_count": len(factors),
        "unique_action_count": len(actions),
        "repeated_barrier_ids": repeated_barriers,
        "shared_canonical_ids": shared_canonical_ids,
        "sequence_count": sum(row["kind"] == "sequence" for row in spec["links"]),
        "trajectory_count": sum(row["kind"] == "trajectory" for row in spec["links"]),
        "gap_geometry_unknown_layer_ids": [
            row["layer_id"] for row in bindings if row["gap"] is None
        ],
        "layers_without_selected_basis": [
            row["id"] for row in spec["layers"] if not row["basis_statement_ids"]
        ],
        "links_without_selected_basis": [
            row["id"] for row in spec["links"] if not row["basis_statement_ids"]
        ],
        "findings_promoted": False,
        "causal_effect_estimated": False,
        "chronology_inferred": False,
        "trajectory_inferred_from_geometry": False,
        "probability_estimated": False,
        "effectiveness_inferred": False,
        "independent_controls_assumed": False,
        "action_state_changed": False,
    }
    return make_view(
        method="swiss_cheese",
        profile=SWISS_CHEESE_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={
            "canonical_record": source,
            "method_spec": supplied_spec,
            "presentation": presentation,
        },
        mermaid=mermaid,
        reading=reading,
        limitations=[
            "The primary source is Reason's 2000 defence-layer metaphor; no original figure or quantitative risk model is reproduced.",
            "Barrier bindings are method-scoped references to existing canonical factors/actions, not a new canonical schema or action workflow.",
            "Repeated placements and shared canonical references do not establish independent controls or multiply independent evidence.",
            "Layer status is a supplied author's scoped assessment; factor acceptance and action implementation do not establish performance.",
            "Action implementation evidence and source effectiveness_state remain separate and are not converted to layer status.",
            "Gap values are illustrative positions only, not weakness size, probability, control independence or effectiveness.",
            "Null and omitted gaps retain unknown geometry; their absence is not an intact or effective defence.",
            "Order is supplied presentation, not temporal precedence or causation; order and alignment never generate edges.",
            "Trajectories are separate supplied claims; an observed declaration and nonempty basis do not authenticate it.",
            "Forward adjacent trajectories without effective endpoints are this bounded profile's consistency rules, not causal laws.",
            "Unsupported trajectories fail without changing assessments, deleting counterevidence or inventing an intermediate path.",
            "This is a static snapshot; changing weaknesses, persistence, active/latent classification and guaranteed protection are not inferred.",
            "Select for an unanswered defence-layer question; use the same barrier bindings in a separately qualified Bow-Tie view when its hazard/top-event distinctions are needed.",
            "Stop or retain unknown/unassessed status when the supplied evidence does not support further interpretation.",
            "Existing external Mermaid extension and explicit native flowchart presentations retain identical source semantics; browser/operational qualification is separate.",
        ],
    )


def verify_swiss_cheese_view(view: object) -> bool:
    """Replay complete bindings and declarations, without accepting altered interpretations."""
    if not is_object(view):
        return False
    try:
        json_object(view, "Swiss Cheese view", limit=MAX_VIEW_BYTES)
        if view.get("method") != "swiss_cheese":
            return False
        reading = require_object(view.get("reading"), context="reading")
        expected = project_swiss_cheese(
            reading.get("canonical_record"),
            reading.get("method_spec"),
            expected_fingerprint=text(view.get("record_fingerprint"), "record fingerprint"),
            presentation=text(reading.get("presentation"), "presentation"),
        )
        return canonical_bytes(view) == canonical_bytes(expected)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return False
