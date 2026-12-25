"""Source-linked Bow-Tie roles using shared defences and native Mermaid flowchart."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from typing import TypedDict

from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_defences import (
    LAYER_STATUSES,
    LINK_STATUSES,
    Assessment,
    Barrier,
    defence_assessment,
    defence_assessment_label,
    defence_barrier_label,
    defence_barriers,
    defence_entity_label,
)
from tools.investigation_factors import factor_identifiers, factor_typed_id
from tools.investigation_representations import (
    MAX_EDGES,
    MAX_NODES,
    MAX_VIEW_BYTES,
    View,
    admit_record,
    entity_index,
    flowchart,
    json_object,
    make_view,
    text,
)
from tools.json_shapes import JsonObject, is_array, is_object, object_rows, require_object

BOWTIE_PROFILE = "caa-bowtie-elements-1"
ELEMENT_KINDS = ("hazard", "top_event", "threat", "consequence", "escalation_factor")
CONTROL_FUNCTIONS = {
    "preventive_control": frozenset({"elimination", "prevention"}),
    "recovery_control": frozenset({"reduction", "mitigation"}),
    "escalation_factor_control": frozenset({"manage_escalation"}),
}
FUNCTION_MEANINGS = {
    "elimination": "eliminate the threat",
    "prevention": "prevent the threat developing into the top event",
    "reduction": "reduce the likelihood of the consequence after the top event",
    "mitigation": "reduce the severity of the consequence",
    "manage_escalation": "manage the specified escalation factor",
}
ROLE_MEANINGS = {
    "hazard": "Hazard: supplied source of potential harm",
    "top_event": "Top event: supplied loss of control over the hazard, distinct from final harm",
    "threat": "Threat: supplied possible direct cause of the top event, not a relabelled failed control",
    "consequence": "Consequence: supplied potential harm, loss or damage, distinct from the top event",
    "escalation_factor": "Escalation factor: supplied condition degrading a specified control placement",
}
ENDPOINT_ROLES = {
    "context": frozenset({("hazard", "top_event")}),
    "threat_path": frozenset(
        {
            ("threat", "preventive_control"),
            ("preventive_control", "top_event"),
            ("threat", "top_event"),
        }
    ),
    "consequence_path": frozenset(
        {
            ("top_event", "recovery_control"),
            ("recovery_control", "consequence"),
            ("top_event", "consequence"),
        }
    ),
    "degrades": frozenset(
        {
            ("escalation_factor", "preventive_control"),
            ("escalation_factor", "recovery_control"),
        }
    ),
    "manages_escalation": frozenset({("escalation_factor_control", "escalation_factor")}),
}
ASSESSMENT_FIELDS = {"author_role_id", "basis_statement_ids", "counterevidence_statement_ids"}


class Element(Assessment):
    id: str
    kind: str
    statement_id: str


class Control(Assessment):
    id: str
    kind: str
    barrier_id: str
    functions: list[str]
    status: str


class Link(Assessment):
    id: str
    from_id: str
    to_id: str
    kind: str
    status: str


class Specification(TypedDict):
    barriers: list[Barrier]
    elements: list[Element]
    controls: list[Control]
    links: list[Link]


def _rows(value: object, context: str, limit: int) -> list[JsonObject]:
    if not is_array(value) or len(value) > limit:
        raise ValueError(f"{context} must be a bounded array")
    return [require_object(row, context=context) for row in value]


def _fields(row: JsonObject, required: set[str], context: str) -> None:
    required = required | ASSESSMENT_FIELDS
    if not required <= set(row) or not set(row) <= required | {"uncertainty"}:
        raise ValueError(f"{context} fields are invalid")


def _specification(value: JsonObject, indexed: dict[str, tuple[str, JsonObject]]) -> Specification:
    if set(value) != {"schema_version", "barriers", "elements", "controls", "links"}:
        raise ValueError("Bow-Tie specification fields are invalid")
    if value["schema_version"] != "bowtie-1":
        raise ValueError("unsupported Bow-Tie specification version")
    raw_barriers = value["barriers"]
    # A scenario with no selected controls needs no invented placeholder barrier.
    barriers: list[Barrier] = (
        []
        if is_array(raw_barriers) and not raw_barriers
        else defence_barriers(raw_barriers, indexed)
    )
    barrier_ids = {row["barrier_id"] for row in barriers}
    node_kinds: dict[str, str] = {}
    elements: list[Element] = []
    for row in _rows(value["elements"], "Bow-Tie elements", MAX_NODES):
        _fields(row, {"id", "kind", "statement_id"}, "Bow-Tie element")
        identity = text(row["id"], "element id")
        kind = text(row["kind"], "supplied element role")
        if identity in node_kinds or kind not in ELEMENT_KINDS:
            raise ValueError("duplicate declaration id or unsupported Bow-Tie element role")
        node_kinds[identity] = kind
        elements.append(
            {
                "id": identity,
                "kind": kind,
                "statement_id": factor_typed_id(row["statement_id"], "statements", indexed),
                **defence_assessment(row, indexed),
            }
        )
    role_counts = Counter(row["kind"] for row in elements)
    if role_counts["hazard"] != 1 or role_counts["top_event"] != 1:
        raise ValueError("Bow-Tie requires exactly one declared hazard and top event")
    if not role_counts["threat"] or not role_counts["consequence"]:
        raise ValueError("Bow-Tie requires a declared threat and consequence")
    controls: list[Control] = []
    for row in _rows(value["controls"], "Bow-Tie controls", MAX_NODES):
        _fields(row, {"id", "kind", "barrier_id", "functions", "status"}, "Bow-Tie control")
        identity = text(row["id"], "control placement id")
        kind = text(row["kind"], "supplied control role")
        if identity in node_kinds or kind not in CONTROL_FUNCTIONS:
            raise ValueError("duplicate declaration id or unsupported Bow-Tie control role")
        node_kinds[identity] = kind
        barrier_id = text(row["barrier_id"], "control barrier id")
        if barrier_id not in barrier_ids:
            raise ValueError("control placement references an unknown barrier")
        functions = factor_identifiers(row["functions"], "supplied control functions")
        if any(function not in CONTROL_FUNCTIONS[kind] for function in functions):
            raise ValueError("supplied control function does not match its declared role")
        status = text(row["status"], "supplied control status")
        if status not in LAYER_STATUSES:
            raise ValueError("unsupported supplied control status")
        controls.append(
            {
                "id": identity,
                "kind": kind,
                "barrier_id": barrier_id,
                "functions": functions,
                "status": status,
                **defence_assessment(row, indexed),
            }
        )
    if len(elements) + len(controls) > MAX_NODES:
        raise ValueError("Bow-Tie exceeds the combined node limit")
    if {row["barrier_id"] for row in controls} != barrier_ids:
        raise ValueError("every selected barrier requires a declared control placement")
    links: list[Link] = []
    link_ids: set[str] = set()
    for row in _rows(value["links"], "Bow-Tie links", MAX_EDGES):
        _fields(row, {"id", "from_id", "to_id", "kind", "status"}, "Bow-Tie link")
        identity = text(row["id"], "link id")
        if identity in link_ids:
            raise ValueError("duplicate Bow-Tie link id")
        link_ids.add(identity)
        start, end = text(row["from_id"], "link from_id"), text(row["to_id"], "link to_id")
        if start not in node_kinds or end not in node_kinds:
            raise ValueError("Bow-Tie link has an unknown endpoint")
        kind = text(row["kind"], "supplied link kind")
        if (
            kind not in ENDPOINT_ROLES
            or (node_kinds[start], node_kinds[end]) not in ENDPOINT_ROLES[kind]
        ):
            raise ValueError("Bow-Tie link violates the explicit role endpoint contract")
        status = text(row["status"], "supplied link status")
        if status not in LINK_STATUSES:
            raise ValueError("unsupported supplied Bow-Tie link status")
        links.append(
            {
                "id": identity,
                "from_id": start,
                "to_id": end,
                "kind": kind,
                "status": status,
                **defence_assessment(row, indexed),
            }
        )
    outgoing = {
        kind: {row["from_id"] for row in links if row["kind"] == kind} for kind in ENDPOINT_ROLES
    }
    incoming = {
        kind: {row["to_id"] for row in links if row["kind"] == kind} for kind in ENDPOINT_ROLES
    }
    # Fixed role membership checks need no graph engine or inferred path expansion.
    for element in elements:
        identity, kind = element["id"], element["kind"]
        if (
            (kind == "hazard" and identity not in outgoing["context"])
            or (kind == "threat" and identity not in outgoing["threat_path"])
            or (kind == "consequence" and identity not in incoming["consequence_path"])
            or (kind == "escalation_factor" and identity not in outgoing["degrades"])
        ):
            raise ValueError("selected Bow-Tie element lacks its explicit role association")
    for control in controls:
        identity, kind = control["id"], control["kind"]
        path_kind = "threat_path" if kind == "preventive_control" else "consequence_path"
        if kind == "escalation_factor_control":
            if identity not in outgoing["manages_escalation"]:
                raise ValueError("escalation-factor control needs its selected escalation factor")
        elif identity not in incoming[path_kind] or identity not in outgoing[path_kind]:
            raise ValueError("control placement needs both explicitly supplied path memberships")
    return {"barriers": barriers, "elements": elements, "controls": controls, "links": links}


def project_bowtie(
    record: object,
    method_spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    """Preserve declared risk roles and placement-specific control associations."""
    source = admit_record(record, expected_fingerprint, data_class)
    indexed = entity_index(source)
    supplied_spec = deepcopy(json_object(method_spec, "Bow-Tie specification"))
    spec = _specification(supplied_spec, indexed)
    canonical_relationships = object_rows(source.get("relationships"))
    barriers = {row["barrier_id"]: row for row in spec["barriers"]}
    placement_counts = Counter(row["barrier_id"] for row in spec["controls"])
    reference_counts = Counter(
        identity
        for row in spec["barriers"]
        for identity in [*row["factor_ids"], *row["action_ids"]]
    )
    statement_counts = Counter(row["statement_id"] for row in spec["elements"])
    shared_ids = [identity for identity in reference_counts if reference_counts[identity] > 1]
    repeated_barriers = [
        row["barrier_id"] for row in spec["barriers"] if placement_counts[row["barrier_id"]] > 1
    ]
    repeated_statements = [
        identity for identity in statement_counts if statement_counts[identity] > 1
    ]
    factors = list(
        dict.fromkeys(identity for row in spec["barriers"] for identity in row["factor_ids"])
    )
    actions = list(
        dict.fromkeys(identity for row in spec["barriers"] for identity in row["action_ids"])
    )
    kinds = {row["id"]: row["kind"] for row in [*spec["elements"], *spec["controls"]]}
    threats_without_controls = [
        row["id"]
        for row in spec["elements"]
        if row["kind"] == "threat"
        and not any(
            link["from_id"] == row["id"] and kinds[link["to_id"]] == "preventive_control"
            for link in spec["links"]
        )
    ]
    consequences_without_controls = [
        row["id"]
        for row in spec["elements"]
        if row["kind"] == "consequence"
        and not any(
            link["to_id"] == row["id"] and kinds[link["from_id"]] == "recovery_control"
            for link in spec["links"]
        )
    ]
    controls_without_escalation = [
        row["id"]
        for row in spec["controls"]
        if row["kind"] != "escalation_factor_control"
        and not any(
            link["to_id"] == row["id"] and link["kind"] == "degrades" for link in spec["links"]
        )
    ]
    escalation_without_controls = [
        row["id"]
        for row in spec["elements"]
        if row["kind"] == "escalation_factor"
        and not any(
            link["to_id"] == row["id"] and link["kind"] == "manages_escalation"
            for link in spec["links"]
        )
    ]
    bindings: list[JsonObject] = []
    node_ids: dict[str, str] = {}
    for element in sorted(
        spec["elements"], key=lambda row: (ELEMENT_KINDS.index(row["kind"]), row["id"])
    ):
        identity = f"n{len(bindings)}"
        node_ids[element["id"]] = identity
        parts = [
            f"Declared element {element['id']}; {ROLE_MEANINGS[element['kind']]}",
            defence_entity_label(
                "Stored statement; role is supplied, not a new finding",
                element["statement_id"],
                indexed,
                canonical_relationships,
            ),
            defence_assessment_label(
                "Supplied role attribution; occurrence and causation not established",
                element,
                indexed,
                canonical_relationships,
            ),
        ]
        if element["statement_id"] in repeated_statements:
            parts.append("Repeated canonical statement identity; not independent findings")
        if element["id"] in threats_without_controls:
            parts.append(
                "No preventive control association selected in this overlay; actual control presence unknown"
            )
        if element["id"] in consequences_without_controls:
            parts.append(
                "No recovery control association selected in this overlay; actual control presence unknown"
            )
        if element["id"] in escalation_without_controls:
            parts.append(
                "No escalation-factor control association selected; actual control presence unknown"
            )
        bindings.append(
            {
                "id": identity,
                "kind": element["kind"],
                "declaration_id": element["id"],
                "canonical_id": element["statement_id"],
                "statement_id": element["statement_id"],
                "display_label": text(" | ".join(parts), "complete Bow-Tie element label"),
            }
        )
    for control in sorted(
        spec["controls"], key=lambda row: (tuple(CONTROL_FUNCTIONS).index(row["kind"]), row["id"])
    ):
        identity = f"n{len(bindings)}"
        node_ids[control["id"]] = identity
        barrier = barriers[control["barrier_id"]]
        parts = [
            f"Declared {control['kind']} placement {control['id']}; role retained regardless of supplied status",
            defence_barrier_label(
                barrier,
                indexed,
                canonical_relationships,
                placement_count=placement_counts[control["barrier_id"]],
                shared_canonical_ids=shared_ids,
            ),
            "Supplied intended functions: "
            + "; ".join(
                function + ": " + FUNCTION_MEANINGS[function] for function in control["functions"]
            )
            if control["functions"]
            else "Control function not supplied; function not inferred",
            defence_assessment_label(
                "Supplied control status: " + control["status"] + "; not independently established",
                control,
                indexed,
                canonical_relationships,
            ),
        ]
        if control["id"] in controls_without_escalation:
            parts.append(
                "No escalation factor association selected for this placement; absence of degradation not established"
            )
        bindings.append(
            {
                "id": identity,
                "kind": control["kind"],
                "declaration_id": control["id"],
                "canonical_id": None,
                "barrier_id": control["barrier_id"],
                "factor_ids": barrier["factor_ids"],
                "action_ids": barrier["action_ids"],
                "functions": control["functions"],
                "status": control["status"],
                "display_label": text(" | ".join(parts), "complete Bow-Tie control label"),
            }
        )
    relationships: list[JsonObject] = []
    for link in sorted(spec["links"], key=lambda row: row["id"]):
        meaning = "Supplied scenario/control association; not actual chronology, AND/OR logic, sufficiency or causal proof"
        if link["kind"] == "context":
            meaning = "Supplied hazard context for the loss-of-control top event; actual occurrence not established"
        elif link["kind"] == "degrades":
            meaning = "Supplied degradation of only this control placement; not all placements sharing its barrier identity"
        elif link["kind"] == "manages_escalation":
            meaning = "Supplied control of this escalation factor, not a direct control of the threat or primary control"
        elif (kinds[link["from_id"]], kinds[link["to_id"]]) in {
            ("threat", "top_event"),
            ("top_event", "consequence"),
        }:
            meaning += "; no control placement selected on this association, not proof of an uncontrolled bypass"
        meaning = defence_assessment_label(
            f"Supplied {link['kind']} link {link['id']}; status {link['status']}; {meaning}",
            link,
            indexed,
            canonical_relationships,
        )
        relationships.append(
            {
                "id": f"e{len(relationships)}",
                "source_link_id": link["id"],
                "kind": link["kind"],
                "from_id": node_ids[link["from_id"]],
                "to_id": node_ids[link["to_id"]],
                "from_declaration_id": link["from_id"],
                "to_declaration_id": link["to_id"],
                "status": link["status"],
                "author_role_id": link["author_role_id"],
                "basis_statement_ids": link["basis_statement_ids"],
                "counterevidence_statement_ids": link["counterevidence_statement_ids"],
                "uncertainty": link["uncertainty"],
                "meaning": meaning,
            }
        )
    mermaid = flowchart(
        "Synthetic Bow-Tie roles, control placements and escalation",
        [
            (text(row["id"], "node id"), text(row["display_label"], "complete node label"))
            for row in bindings
        ],
        [
            (
                text(row["from_id"], "from_id"),
                text(row["to_id"], "to_id"),
                text(row["meaning"], "complete relationship meaning"),
            )
            for row in relationships
        ],
        direction="LR",
    )
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": supplied_spec,
        "presentation": "flowchart",
        "source_profile": {
            "id": BOWTIE_PROFILE,
            "publisher": "UK Civil Aviation Authority",
            "title": "BowTie elements and guidance",
            "publication_date": None,
            "edition": None,
            "effective_date": None,
            "retrieved_on": "2026-12-21",
            "retrieved_timezone": "Australia/Brisbane",
            "source_urls": [
                "https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/about-bowtie/how-does-bowtie-work/",
                "https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/bowtie-elements/prevention-controls/",
                "https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/bowtie-elements/recovery-controls/",
                "https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/bowtie-elements/escalation-factors/",
                "https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/bowtie-elements/escalation-factor-controls/",
            ],
            "rights_scope": "CAA copyrighted web guidance; method citation only, no copied diagram, template or open-licence claim.",
        },
        "barrier_bindings": [
            {**row, "binding_fingerprint": fingerprint(row)} for row in spec["barriers"]
        ],
        "bindings": bindings,
        "relationships": relationships,
        "hazard_declaration_id": next(
            row["id"] for row in spec["elements"] if row["kind"] == "hazard"
        ),
        "top_event_declaration_id": next(
            row["id"] for row in spec["elements"] if row["kind"] == "top_event"
        ),
        "unique_barrier_count": len(spec["barriers"]),
        "control_placement_count": len(spec["controls"]),
        "unique_bound_factor_ids": factors,
        "unique_bound_action_ids": actions,
        "unique_factor_count": len(factors),
        "unique_action_count": len(actions),
        "unique_statement_ids": list(statement_counts),
        "unique_statement_count": len(statement_counts),
        "repeated_barrier_ids": repeated_barriers,
        "shared_canonical_ids": shared_ids,
        "repeated_statement_ids": repeated_statements,
        "threats_without_selected_controls": threats_without_controls,
        "consequences_without_selected_controls": consequences_without_controls,
        "controls_without_selected_escalation_factors": controls_without_escalation,
        "escalation_factors_without_selected_controls": escalation_without_controls,
        "elements_without_selected_basis": [
            row["id"] for row in spec["elements"] if not row["basis_statement_ids"]
        ],
        "controls_without_selected_basis": [
            row["id"] for row in spec["controls"] if not row["basis_statement_ids"]
        ],
        "links_without_selected_basis": [
            row["id"] for row in spec["links"] if not row["basis_statement_ids"]
        ],
        "count_scope": "Selected element statement identities and barrier bindings; not independent findings or protection.",
        "findings_promoted": False,
        "causation_established": False,
        "chronology_inferred": False,
        "control_sequence_inferred": False,
        "and_or_logic_inferred": False,
        "probability_estimated": False,
        "effectiveness_inferred": False,
        "independent_controls_assumed": False,
        "action_state_changed": False,
    }
    return make_view(
        method="bowtie",
        profile=BOWTIE_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied_spec},
        mermaid=mermaid,
        reading=reading,
        limitations=[
            "CAA web guidance was retrieved on 21 December 2026 (Australia/Brisbane); its publication, edition and effective dates are unknown.",
            "The project profile is bounded source-linked composition, not a dated CAA edition, copied template or clinical qualification.",
            "Hazard, loss-of-control top event, threat, consequence and escalation factor remain distinct supplied roles.",
            "Control functions are supplied intentions: elimination/prevention differ from recovery likelihood reduction/severity mitigation.",
            "A failed, unknown or unassessed control keeps its control role; no control state is converted into a threat.",
            "Every drawn edge is supplied explicitly; path membership does not establish chronology, operation order, AND/OR logic or protection.",
            "This bounded profile admits no serial control-to-control links and does not infer that controls actually operate in parallel.",
            "An escalation factor targets a specific preventive/recovery placement; sharing a barrier does not propagate degradation.",
            "An escalation-factor control targets its factor; a second escalation level is outside this profile.",
            "Canonical barrier definitions and binding fingerprints are shared unchanged with Swiss Cheese; repeated placements are not independent controls.",
            "Canonical factor review, action implementation, effectiveness and literal residual-risk context remain separate from supplied assessments.",
            "Empty selected controls or basis are gaps in this overlay, not proof of absent real controls or absent evidence.",
            "Counts describe selected identities and placements, never adequacy, probability, risk reduction or independent evidence.",
            "Native Mermaid flowchart supports all explicit roles; the existing six-type bowtie-beta extension cannot encode escalation semantics.",
            "Select for an unanswered threat/control/consequence or escalation question; use Swiss Cheese for its distinct defence-layer question.",
            "Stop or retain uncertainty when role assignments or associations cannot be supported; no missing control or causal claim is invented.",
            "Generated-synthetic fully-local source review only; operational, clinical, legal, cultural and audience-release decisions require their own accountable review.",
        ],
    )


def verify_bowtie_view(view: object) -> bool:
    """Replay the complete supplied model, rather than accepting rehashed interpretations."""
    if not is_object(view):
        return False
    try:
        json_object(view, "Bow-Tie view", limit=MAX_VIEW_BYTES)
        if view.get("method") != "bowtie":
            return False
        reading = require_object(view.get("reading"), context="reading")
        expected = project_bowtie(
            reading.get("canonical_record"),
            reading.get("method_spec"),
            expected_fingerprint=text(view.get("record_fingerprint"), "record fingerprint"),
        )
        return canonical_bytes(view) == canonical_bytes(expected)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return False
