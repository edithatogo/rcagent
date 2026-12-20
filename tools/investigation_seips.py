"""Versioned synthetic SEIPS projections using shared records, Mermaid and D2."""

from __future__ import annotations

import json
from copy import deepcopy
from typing import TypedDict

from tools.evidence_core import REFERENCE_TARGETS, canonical_bytes
from tools.faw09_d2_timeline import assemble_timeline, verify_timeline
from tools.investigation_factors import (
    factor_display_label,
    factor_identifiers,
    factor_typed_id,
)
from tools.investigation_representations import (
    MAX_EDGES,
    MAX_NODES,
    MAX_SOURCE_BYTES,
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

PROFILE_2006 = "seips-2006-subset-1"
PROFILE_2013 = "seips-2.0-2013-1"
PROFILE_2020 = "seips-3.0-2020-1"
COMPONENTS = {
    PROFILE_2006: ("person", "task", "tool", "organisation", "environment"),
    PROFILE_2013: (
        "person",
        "task",
        "tool",
        "organisation",
        "internal_environment",
        "external_environment",
    ),
    PROFILE_2020: ("person", "task", "tool", "organisation", "internal_environment"),
}
SOURCES: dict[str, JsonObject] = {
    PROFILE_2006: {
        "title": "Work system design for patient safety: the SEIPS model",
        "publication_year": 2006,
        "doi": "10.1136/qshc.2005.015842",
        "source_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC2464868/",
        "scope": "Five-component subset supported by the existing rcagent seips-beta extension.",
    },
    PROFILE_2013: {
        "title": "SEIPS 2.0: a human factors framework for studying and improving the work of healthcare professionals and patients",
        "publication_year": 2013,
        "doi": "10.1080/00140139.2013.838643",
        "source_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC3835697/",
        "scope": "Six components, supplied configurations, process-scoped engagement and adaptation.",
    },
    PROFILE_2020: {
        "title": "SEIPS 3.0: Human-centered design of the patient journey for patient safety",
        "publication_year": 2020,
        "doi": "10.1016/j.apergo.2019.103033",
        "source_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC7152782/",
        "scope": "Retrospective journey snapshots, contexts, interfaces and existing D2 clocks.",
    },
}
CLAIM_FIELDS = {"author_role_id", "basis_statement_ids"}
Indexed = dict[str, tuple[str, JsonObject]]


class Claim(TypedDict):
    author_role_id: str
    basis_statement_ids: list[str]
    uncertainty: str | None


class Snapshot(Claim):
    id: str
    work_system_statement_id: str
    view: str


class Placement(Claim):
    id: str
    snapshot_id: str
    kind: str
    canonical_id: str


class Relation(Claim):
    id: str
    kind: str
    from_id: str | None
    to_id: str | None
    participant_ids: list[str]
    process_id: str | None


class Engagement(Claim):
    process_id: str
    work_type: str
    agent_role_ids: list[str]
    co_agent_role_ids: list[str]


class Adaptation(Claim):
    relation_id: str
    adaptation: str
    action_id: str | None


class Context(Claim):
    id: str
    snapshot_id: str
    kind: str
    statement_id: str


class Step(TypedDict):
    id: str
    snapshot_id: str
    timeline_event_id: str


class Interface(Claim):
    id: str
    from_step_id: str
    to_step_id: str


class Journey(Claim):
    focus_role_ids: list[str]
    perspective_statement_ids: list[str]
    snapshot_contexts: list[Context]
    steps: list[Step]
    interfaces: list[Interface]


class Specification(TypedDict):
    profile: str
    snapshots: list[Snapshot]
    placements: list[Placement]
    relations: list[Relation]
    engagement: list[Engagement]
    adaptations: list[Adaptation]
    journey: Journey | None


class Binding(TypedDict):
    id: str
    kind: str
    canonical_id: str | None
    declaration_id: str | None
    snapshot_id: str | None
    component_kind: str | None
    view: str | None
    display_label: str


def _shape(row: JsonObject, required: set[str], optional: set[str], context: str) -> None:
    if not required <= set(row) or not set(row) <= required | optional:
        raise ValueError(f"{context} fields are invalid or incomplete")


def _rows(
    value: object,
    required: set[str],
    context: str,
    *,
    optional: set[str] | None = None,
    limit: int = MAX_NODES,
) -> list[JsonObject]:
    if not is_array(value) or len(value) > limit:
        raise ValueError(f"{context} must be a bounded array")
    rows: list[JsonObject] = []
    identities: set[str] = set()
    for item in value:
        row = require_object(item, context=context)
        _shape(row, required, optional or set(), context)
        if "id" in required:
            identifier = text(row["id"], context + " id")
            if identifier in identities:
                raise ValueError(f"duplicate {context} id")
            identities.add(identifier)
        rows.append(row)
    return rows


def _typed_ids(value: object, collection: str, indexed: Indexed) -> list[str]:
    identifiers = factor_identifiers(value, collection + " references")
    for identifier in identifiers:
        factor_typed_id(identifier, collection, indexed)
    return identifiers


def _reference(value: object, known: set[str], context: str) -> str:
    identifier = text(value, context)
    if identifier not in known:
        raise ValueError(f"unknown {context}")
    return identifier


def _claim(row: JsonObject, indexed: Indexed) -> Claim:
    return {
        "author_role_id": factor_typed_id(row["author_role_id"], "roles", indexed),
        "basis_statement_ids": _typed_ids(row["basis_statement_ids"], "statements", indexed),
        "uncertainty": text(row["uncertainty"], "claim uncertainty")
        if "uncertainty" in row
        else None,
    }


def _journey(value: object, indexed: Indexed, snapshots: set[str]) -> Journey:
    row = require_object(value, context="journey")
    _shape(
        row,
        {"focus_role_ids", "perspective_statement_ids", "snapshot_contexts", "steps", "interfaces"}
        | CLAIM_FIELDS,
        {"uncertainty"},
        "journey",
    )
    focus = _typed_ids(row["focus_role_ids"], "roles", indexed)
    if not focus:
        raise ValueError("journey requires an explicitly supplied focal role")
    contexts: list[Context] = []
    for item in _rows(
        row["snapshot_contexts"],
        {"id", "snapshot_id", "kind", "statement_id"} | CLAIM_FIELDS,
        "snapshot context",
        optional={"uncertainty"},
    ):
        kind = text(item["kind"], "context kind")
        if kind not in {"socio_organisational", "external_environment"}:
            raise ValueError("unsupported journey context kind")
        contexts.append(
            {
                "id": text(item["id"], "context id"),
                "snapshot_id": _reference(item["snapshot_id"], snapshots, "context snapshot"),
                "kind": kind,
                "statement_id": factor_typed_id(item["statement_id"], "statements", indexed),
                **_claim(item, indexed),
            }
        )
    steps: list[Step] = []
    step_snapshots: set[str] = set()
    event_ids: set[str] = set()
    for item in _rows(row["steps"], {"id", "snapshot_id", "timeline_event_id"}, "journey step"):
        snapshot = _reference(item["snapshot_id"], snapshots, "journey snapshot")
        event_id = text(item["timeline_event_id"], "timeline_event_id")
        if snapshot in step_snapshots or event_id in event_ids:
            raise ValueError("each journey snapshot and D2 event must have one step binding")
        step_snapshots.add(snapshot)
        event_ids.add(event_id)
        steps.append(
            {
                "id": text(item["id"], "step id"),
                "snapshot_id": snapshot,
                "timeline_event_id": event_id,
            }
        )
    if step_snapshots != snapshots:
        raise ValueError("journey steps must bind every declared snapshot")
    step_ids = {step["id"] for step in steps}
    interfaces: list[Interface] = []
    for item in _rows(
        row["interfaces"],
        {"id", "from_step_id", "to_step_id"} | CLAIM_FIELDS,
        "journey interface",
        optional={"uncertainty"},
        limit=MAX_EDGES,
    ):
        start = _reference(item["from_step_id"], step_ids, "interface from_step_id")
        end = _reference(item["to_step_id"], step_ids, "interface to_step_id")
        if start == end:
            raise ValueError("journey interface requires distinct steps")
        interfaces.append(
            {
                "id": text(item["id"], "interface id"),
                "from_step_id": start,
                "to_step_id": end,
                **_claim(item, indexed),
            }
        )
    return {
        "focus_role_ids": focus,
        "perspective_statement_ids": _typed_ids(
            row["perspective_statement_ids"], "statements", indexed
        ),
        "snapshot_contexts": contexts,
        "steps": steps,
        "interfaces": interfaces,
        **_claim(row, indexed),
    }


def _specification(value: JsonObject, indexed: Indexed) -> Specification:
    _shape(
        value,
        {
            "schema_version",
            "profile",
            "snapshots",
            "placements",
            "relations",
            "engagement",
            "adaptations",
            "journey",
        },
        set(),
        "SEIPS specification",
    )
    if value["schema_version"] != "seips-1":
        raise ValueError("unsupported SEIPS specification version")
    profile = text(value["profile"], "SEIPS profile")
    if profile not in COMPONENTS:
        raise ValueError("unsupported SEIPS profile")
    components = COMPONENTS[profile]
    snapshots: list[Snapshot] = []
    for row in _rows(
        value["snapshots"],
        {"id", "work_system_statement_id", "view"} | CLAIM_FIELDS,
        "snapshot",
        optional={"uncertainty"},
    ):
        view = text(row["view"], "snapshot view")
        if view not in {"as_done", "as_imagined"}:
            raise ValueError("snapshot view must be as_done or as_imagined")
        snapshots.append(
            {
                "id": text(row["id"], "snapshot id"),
                "work_system_statement_id": factor_typed_id(
                    row["work_system_statement_id"], "statements", indexed
                ),
                "view": view,
                **_claim(row, indexed),
            }
        )
    if not snapshots:
        raise ValueError("SEIPS requires at least one supplied snapshot")
    snapshot_index = {row["id"]: row for row in snapshots}
    placements: list[Placement] = []
    for row in _rows(
        value["placements"],
        {"id", "snapshot_id", "kind", "canonical_id"} | CLAIM_FIELDS,
        "placement",
        optional={"uncertainty"},
    ):
        kind = text(row["kind"], "placement kind")
        if kind not in (*components, "process", "outcome"):
            raise ValueError("placement kind is outside the selected SEIPS profile")
        identifier = text(row["canonical_id"], "placement canonical_id")
        entry = indexed.get(identifier)
        allowed = {"factors"}
        if kind == "person":
            allowed = {"factors", "roles"}
        elif kind == "process":
            allowed = {"statements"}
        elif kind == "outcome":
            allowed = {"statements", "outcomes"}
        if entry is None or entry[0] not in allowed:
            raise ValueError("unknown or wrong-type SEIPS placement reference")
        placements.append(
            {
                "id": text(row["id"], "placement id"),
                "snapshot_id": _reference(
                    row["snapshot_id"], set(snapshot_index), "placement snapshot"
                ),
                "kind": kind,
                "canonical_id": identifier,
                **_claim(row, indexed),
            }
        )
    placement_index = {row["id"]: row for row in placements}
    journey = (
        _journey(value["journey"], indexed, set(snapshot_index))
        if profile == PROFILE_2020
        else None
    )
    if profile != PROFILE_2020 and value["journey"] is not None:
        raise ValueError("journey fields require the SEIPS 3.0 profile")
    endpoints = {row["id"]: (row["kind"], row["snapshot_id"]) for row in placements}
    if journey is not None:
        for row in journey["snapshot_contexts"]:
            if row["id"] in endpoints:
                raise ValueError("context id conflicts with a placement id")
            endpoints[row["id"]] = ("context", row["snapshot_id"])
    relations: list[Relation] = []
    relation_rows = value["relations"]
    if not is_array(relation_rows) or len(relation_rows) > MAX_EDGES:
        raise ValueError("relations must be a bounded array")
    relation_ids: set[str] = set()
    for value_row in relation_rows:
        row = require_object(value_row, context="relation")
        kind = text(row.get("kind"), "relation kind")
        required = {"id", "kind"} | CLAIM_FIELDS
        required |= (
            {"participant_ids", "process_id"}
            if kind == "joint_interaction"
            else {"from_id", "to_id"}
        )
        _shape(row, required, {"uncertainty"}, "relation")
        identity = text(row["id"], "relation id")
        if identity in relation_ids:
            raise ValueError("duplicate relation id")
        relation_ids.add(identity)
        start: str | None = None
        end: str | None = None
        participants: list[str] = []
        process: str | None = None
        if kind == "joint_interaction":
            if profile == PROFILE_2006:
                raise ValueError("joint interactions require a newer SEIPS profile")
            participants = factor_identifiers(row["participant_ids"], "joint participant_ids")
            if len(participants) < 3:
                raise ValueError("joint interaction requires at least three distinct components")
            for identifier in participants:
                _reference(identifier, set(placement_index), "joint participant")
            member_rows = [placement_index[identifier] for identifier in participants]
            if (
                any(member["kind"] not in components for member in member_rows)
                or len({member["snapshot_id"] for member in member_rows}) != 1
            ):
                raise ValueError("joint interaction requires same-snapshot work-system components")
            process = _reference(row["process_id"], set(placement_index), "joint process")
            target = placement_index[process]
            if (
                target["kind"] != "process"
                or target["snapshot_id"] != member_rows[0]["snapshot_id"]
            ):
                raise ValueError("joint process must be a process in the same snapshot")
        else:
            if kind not in {"interaction", "process", "outcome", "feedback", "comparison"}:
                raise ValueError("unsupported SEIPS relation kind")
            start = _reference(row["from_id"], set(endpoints), "relation from_id")
            end = _reference(row["to_id"], set(endpoints), "relation to_id")
            if start == end:
                raise ValueError("relation requires distinct endpoints")
            start_kind, start_snapshot = endpoints[start]
            end_kind, end_snapshot = endpoints[end]
            start_view = snapshot_index[start_snapshot]["view"]
            end_view = snapshot_index[end_snapshot]["view"]
            if kind == "comparison":
                if start_kind == "context" or start_kind != end_kind or start_view == end_view:
                    raise ValueError(
                        "comparison requires the same placement kind in opposite views"
                    )
            else:
                if start_view != end_view:
                    raise ValueError("ordinary SEIPS relation cannot cross views")
                if kind != "feedback" and start_snapshot != end_snapshot:
                    raise ValueError("ordinary interaction/process/outcome requires one snapshot")
                if kind == "interaction" and "context" in {start_kind, end_kind}:
                    raise ValueError("context bindings are not local interaction components")
                if kind == "process" and not (
                    start_kind in (*components, "process") and end_kind == "process"
                ):
                    raise ValueError("process relation requires component/process to process")
                if kind == "outcome" and not (
                    start_kind in {"process", "outcome"} and end_kind == "outcome"
                ):
                    raise ValueError("outcome relation requires process/outcome to outcome")
                if kind == "feedback" and not (
                    start_kind in {"process", "outcome"}
                    and end_kind in (*components, "process", "context")
                ):
                    raise ValueError(
                        "feedback requires process/outcome to component/process/context"
                    )
        relations.append(
            {
                "id": identity,
                "kind": kind,
                "from_id": start,
                "to_id": end,
                "participant_ids": participants,
                "process_id": process,
                **_claim(row, indexed),
            }
        )
    engagement: list[Engagement] = []
    seen: set[tuple[str, str]] = set()
    for row in _rows(
        value["engagement"],
        {"process_id", "work_type", "agent_role_ids", "co_agent_role_ids"} | CLAIM_FIELDS,
        "engagement",
        optional={"uncertainty"},
    ):
        process = _reference(row["process_id"], set(placement_index), "engagement process")
        if placement_index[process]["kind"] != "process":
            raise ValueError("engagement must reference a process placement")
        work_type = text(row["work_type"], "engagement work_type")
        if work_type not in {"professional", "patient", "collaborative", "unassessed"}:
            raise ValueError("unsupported process engagement work_type")
        claim = _claim(row, indexed)
        key = (process, claim["author_role_id"])
        if key in seen:
            raise ValueError("duplicate process/author engagement")
        seen.add(key)
        agents = _typed_ids(row["agent_role_ids"], "roles", indexed)
        co_agents = _typed_ids(row["co_agent_role_ids"], "roles", indexed)
        if set(agents) & set(co_agents):
            raise ValueError("an engagement row cannot assign the same role to both agent groups")
        engagement.append(
            {
                "process_id": process,
                "work_type": work_type,
                "agent_role_ids": agents,
                "co_agent_role_ids": co_agents,
                **claim,
            }
        )
    adaptations: list[Adaptation] = []
    relation_index = {row["id"]: row for row in relations}
    seen = set()
    for row in _rows(
        value["adaptations"],
        {"relation_id", "adaptation", "action_id"} | CLAIM_FIELDS,
        "adaptation",
        optional={"uncertainty"},
    ):
        relation = _reference(row["relation_id"], set(relation_index), "adaptation relation")
        if relation_index[relation]["kind"] != "feedback":
            raise ValueError("adaptation must bind a supplied feedback relation")
        adaptation = text(row["adaptation"], "adaptation")
        if adaptation not in {"planned", "unplanned", "unknown"}:
            raise ValueError("adaptation must be planned, unplanned or unknown")
        claim = _claim(row, indexed)
        key = (relation, claim["author_role_id"])
        if key in seen:
            raise ValueError("duplicate feedback/author adaptation")
        seen.add(key)
        action = row["action_id"]
        adaptations.append(
            {
                "relation_id": relation,
                "adaptation": adaptation,
                "action_id": None
                if action is None
                else factor_typed_id(action, "actions", indexed),
                **claim,
            }
        )
    if profile == PROFILE_2006 and (engagement or adaptations):
        raise ValueError("process engagement/adaptation annotations require a newer SEIPS profile")
    return {
        "profile": profile,
        "snapshots": snapshots,
        "placements": placements,
        "relations": relations,
        "engagement": engagement,
        "adaptations": adaptations,
        "journey": journey,
    }


def _extension_quote(value: str) -> str:
    """Use the existing JSON-string grammar and its UTF-16/token ceilings."""
    # Mermaid preprocesses entity-looking text even inside extension JSON strings.
    # JSON's ordinary Unicode escape preserves a literal hash through that pass;
    # the existing JSON parser restores the original label before SVG construction.
    quoted = json.dumps(value, ensure_ascii=False).replace("#", "\\u0023")
    if (
        len(value.encode("utf-16-le")) // 2 > 2000
        or len(quoted.encode("utf-16-le")) // 2 > 8000
        or "\x7f" in value
    ):
        raise ValueError("complete SEIPS extension label exceeds its UTF-16/token limit")
    return quoted


def project_seips(
    record: object,
    method_spec: object,
    *,
    expected_fingerprint: str,
    timeline_case: object = None,
    data_class: str = "generated_synthetic",
    presentation: str = "flowchart",
) -> View:
    """Project supplied SEIPS classifications; never infer cause, consent or event order."""
    if presentation not in {"flowchart", "seips_beta"}:
        raise ValueError("SEIPS presentation must be flowchart or seips_beta")
    source = admit_record(record, expected_fingerprint, data_class)
    indexed = entity_index(source)
    supplied_spec = deepcopy(json_object(method_spec, "SEIPS specification"))
    spec = _specification(supplied_spec, indexed)
    profile = spec["profile"]
    journey = spec["journey"]
    supplied_case: JsonObject | None = None
    timeline: JsonObject | None = None
    if journey is not None:
        supplied_case = deepcopy(json_object(timeline_case, "SEIPS retrospective D2 case"))
        if supplied_case.get("case_id") != source["case_id"]:
            raise ValueError("D2 case must belong to the admitted canonical case")
        timeline = json_object(dict(assemble_timeline(supplied_case)), "admitted D2 timeline")
        if not verify_timeline(supplied_case, timeline):
            raise ValueError("D2 timeline replay failed")
        event_ids = {text(row["id"], "D2 event id") for row in object_rows(timeline["events"])}
        if event_ids != {step["timeline_event_id"] for step in journey["steps"]}:
            raise ValueError("journey steps must bind every admitted D2 event exactly once")
    elif timeline_case is not None:
        raise ValueError("a D2 timeline is admitted only by the SEIPS 3.0 journey profile")
    extension = presentation == "seips_beta"
    snapshots = {row["id"]: row for row in spec["snapshots"]}
    if extension:
        if profile != PROFILE_2006:
            raise ValueError("seips_beta is limited to the explicit 2006 subset")
        if len({row["view"] for row in spec["snapshots"]}) != len(snapshots) or any(
            not any(placement["snapshot_id"] == identity for placement in spec["placements"])
            for identity in snapshots
        ):
            raise ValueError("seips_beta requires one nonempty snapshot per represented view")
        if len(spec["placements"]) > 128:
            raise ValueError("seips_beta exceeds its 128-node limit")
    canonical_relationships = object_rows(source.get("relationships"))

    def entity(prefix: str, identifier: str, basis: list[str]) -> str:
        parts = [factor_display_label(prefix, identifier, basis, indexed, canonical_relationships)]
        collection, row = indexed[identifier]
        if collection in {"actions", "outcomes"}:
            parts.append("Canonical fields: " + canonical_bytes(row).decode("utf-8"))
            for field in REFERENCE_TARGETS[collection]:
                value = row.get(field)
                if value is None:
                    continue
                for linked in value if is_array(value) else [value]:
                    parts.append(
                        factor_display_label(
                            "Stored " + field,
                            text(linked, field),
                            [],
                            indexed,
                            canonical_relationships,
                        )
                    )
        return text(" | ".join(parts), "SEIPS entity label")

    def attribution(claim: Claim) -> str:
        parts = [entity("Supplied author role", claim["author_role_id"], [])]
        if not claim["basis_statement_ids"]:
            parts.append("no supplied basis; unsupported declaration")
        for identifier in claim["basis_statement_ids"]:
            parts.append(entity("Supplied basis", identifier, []))
        if claim["uncertainty"] is not None:
            parts.append("Supplied uncertainty: " + claim["uncertainty"])
        return " | ".join(parts)

    missing_components = {
        snapshot["id"]: [
            kind
            for kind in COMPONENTS[profile]
            if not any(
                row["snapshot_id"] == snapshot["id"] and row["kind"] == kind
                for row in spec["placements"]
            )
        ]
        for snapshot in spec["snapshots"]
    }
    missing_engagement = [
        row["id"]
        for row in spec["placements"]
        if profile != PROFILE_2006
        and row["kind"] == "process"
        and not any(item["process_id"] == row["id"] for item in spec["engagement"])
    ]
    missing_context_kinds = (
        {
            snapshot["id"]: [
                kind
                for kind in ("socio_organisational", "external_environment")
                if not any(
                    row["snapshot_id"] == snapshot["id"] and row["kind"] == kind
                    for row in journey["snapshot_contexts"]
                )
            ]
            for snapshot in spec["snapshots"]
        }
        if journey is not None
        else {}
    )
    snapshot_labels = {
        snapshot["id"]: " | ".join(
            [
                f"Snapshot {snapshot['id']}; declared {snapshot['view']}",
                entity("Supplied work system", snapshot["work_system_statement_id"], []),
                attribution(snapshot),
                "Components not described: "
                + (", ".join(missing_components[snapshot["id"]]) or "none"),
                *(
                    [
                        "Context kinds not described: "
                        + (", ".join(missing_context_kinds[snapshot["id"]]) or "none")
                    ]
                    if journey is not None
                    else []
                ),
            ]
        )
        for snapshot in spec["snapshots"]
    }
    bindings: list[Binding] = []
    edges: list[tuple[str, str, str]] = []
    relationships: list[JsonObject] = []

    def add(
        kind: str,
        label: str,
        *,
        canonical_id: str | None = None,
        declaration_id: str | None = None,
        snapshot_id: str | None = None,
        component_kind: str | None = None,
    ) -> str:
        if len(bindings) >= MAX_NODES:
            raise ValueError("SEIPS exceeds the combined node limit")
        identifier = f"n{len(bindings)}"
        bindings.append(
            {
                "id": identifier,
                "kind": kind,
                "canonical_id": canonical_id,
                "declaration_id": declaration_id,
                "snapshot_id": snapshot_id,
                "component_kind": component_kind,
                "view": snapshots[snapshot_id]["view"] if snapshot_id is not None else None,
                "display_label": text(label, "SEIPS display label"),
            }
        )
        return identifier

    def link(
        start: str,
        end: str,
        meaning: str,
        kind: str,
        declaration_id: str | None = None,
        basis: list[str] | None = None,
    ) -> None:
        if len(edges) >= MAX_EDGES:
            raise ValueError("SEIPS exceeds the combined relationship limit")
        meaning = text(meaning, "SEIPS relationship label")
        edges.append((start, end, meaning))
        relationships.append(
            {
                "from_id": start,
                "to_id": end,
                "meaning": meaning,
                "kind": kind,
                "declaration_id": declaration_id,
                "basis_statement_ids": basis or [],
            }
        )

    snapshot_nodes: dict[str, str] = {}
    if not extension:
        for snapshot in spec["snapshots"]:
            snapshot_nodes[snapshot["id"]] = add(
                "snapshot",
                snapshot_labels[snapshot["id"]],
                canonical_id=snapshot["work_system_statement_id"],
                declaration_id=snapshot["id"],
                snapshot_id=snapshot["id"],
            )
    placement_nodes: dict[str, str] = {}
    for row in spec["placements"]:
        parts = [
            f"Declared {row['kind']} placement {row['id']}; snapshot {row['snapshot_id']}",
            entity("Canonical entity", row["canonical_id"], []),
            attribution(row),
        ]
        if extension:
            parts.append(snapshot_labels[row["snapshot_id"]])
        if row["id"] in missing_engagement:
            parts.append("Process engagement unassessed: no assessment supplied")
        node = add(
            "placement",
            " | ".join(parts),
            canonical_id=row["canonical_id"],
            declaration_id=row["id"],
            snapshot_id=row["snapshot_id"],
            component_kind=row["kind"],
        )
        placement_nodes[row["id"]] = node
        if not extension:
            link(
                node,
                snapshot_nodes[row["snapshot_id"]],
                "supplied snapshot placement; no causal inference",
                "placement",
                row["id"],
                row["basis_statement_ids"],
            )
    context_nodes: dict[str, str] = {}
    if journey is not None:
        for row in journey["snapshot_contexts"]:
            node = add(
                "context",
                " | ".join(
                    [
                        "Declared " + row["kind"] + " context",
                        entity("Context statement", row["statement_id"], []),
                        attribution(row),
                    ]
                ),
                canonical_id=row["statement_id"],
                declaration_id=row["id"],
                snapshot_id=row["snapshot_id"],
                component_kind=row["kind"],
            )
            context_nodes[row["id"]] = node
            link(
                node,
                snapshot_nodes[row["snapshot_id"]],
                "supplied context binding; no causal inference",
                "context",
                row["id"],
                row["basis_statement_ids"],
            )
    endpoint_nodes = {**placement_nodes, **context_nodes}
    for row in spec["relations"]:
        label = " | ".join(
            [
                f"Supplied {row['kind']} {row['id']}; no causal or temporal inference",
                attribution(row),
            ]
        )
        if row["kind"] == "joint_interaction":
            node = add("joint_interaction", label, declaration_id=row["id"])
            for participant in row["participant_ids"]:
                link(
                    placement_nodes[participant],
                    node,
                    "member of one supplied joint interaction; no pairwise claim",
                    "joint_member",
                    row["id"],
                    row["basis_statement_ids"],
                )
            if row["process_id"] is not None:
                link(
                    node,
                    placement_nodes[row["process_id"]],
                    "supplied configuration for this process; no demonstrated effect",
                    "joint_process",
                    row["id"],
                    row["basis_statement_ids"],
                )
        elif row["from_id"] is not None and row["to_id"] is not None:
            link(
                endpoint_nodes[row["from_id"]],
                endpoint_nodes[row["to_id"]],
                label,
                row["kind"],
                row["id"],
                row["basis_statement_ids"],
            )
    differing_engagement: list[str] = []
    for process_id in placement_nodes:
        rows = [row for row in spec["engagement"] if row["process_id"] == process_id]
        signatures = {
            (
                row["work_type"],
                tuple(sorted(row["agent_role_ids"])),
                tuple(sorted(row["co_agent_role_ids"])),
            )
            for row in rows
        }
        if len(signatures) > 1:
            differing_engagement.append(process_id)
        for row in rows:
            parts = [
                "Supplied process engagement: " + row["work_type"],
                attribution(row),
                "Different supplied engagement descriptions; no combined judgement"
                if len(signatures) > 1
                else "No combined engagement judgement",
            ]
            for key in ("agent_role_ids", "co_agent_role_ids"):
                roles = (
                    row["agent_role_ids"] if key == "agent_role_ids" else row["co_agent_role_ids"]
                )
                parts.append(key + ": " + (", ".join(roles) or "none supplied"))
                for identifier in roles:
                    parts.append(entity("Supplied " + key, identifier, []))
            node = add("engagement", " | ".join(parts), declaration_id=process_id)
            link(
                node,
                placement_nodes[process_id],
                "attributed engagement in this process; not consent or a permanent actor trait",
                "engagement",
                process_id,
                row["basis_statement_ids"],
            )
    relation_index = {row["id"]: row for row in spec["relations"]}
    for row in spec["adaptations"]:
        relation = relation_index[row["relation_id"]]
        parts = ["Supplied adaptation: " + row["adaptation"], attribution(row)]
        if row["action_id"] is None:
            parts.append("No canonical action supplied")
        else:
            parts.append(
                entity("Stored action; completion is not effectiveness", row["action_id"], [])
            )
        node = add(
            "adaptation",
            " | ".join(parts),
            canonical_id=row["action_id"],
            declaration_id=row["relation_id"],
        )
        if relation["from_id"] is not None and relation["to_id"] is not None:
            link(
                endpoint_nodes[relation["from_id"]],
                node,
                "supplied feedback origin; no effect inferred",
                "adaptation_origin",
                row["relation_id"],
                row["basis_statement_ids"],
            )
            link(
                node,
                endpoint_nodes[relation["to_id"]],
                "supplied adaptation target; no effect inferred",
                "adaptation_target",
                row["relation_id"],
                row["basis_statement_ids"],
            )
    missing_contexts: list[str] = []
    if journey is not None and timeline is not None:
        missing_contexts = [
            identity
            for identity in snapshots
            if not any(row["snapshot_id"] == identity for row in journey["snapshot_contexts"])
        ]
        parts = [
            "Retrospective SEIPS 3.0 journey; no actor-cutoff projection",
            attribution(journey),
        ]
        for identifier in journey["focus_role_ids"]:
            parts.append(entity("Supplied focal role; no consent inferred", identifier, []))
        if not journey["perspective_statement_ids"]:
            parts.append("No patient/workforce perspective statement supplied")
        for identifier in journey["perspective_statement_ids"]:
            parts.append(entity("Supplied perspective", identifier, []))
        parts.append(
            "Snapshots with no context supplied: " + (", ".join(missing_contexts) or "none")
        )
        focus_node = add("journey", " | ".join(parts))
        events = {text(row["id"], "D2 event id"): row for row in object_rows(timeline["events"])}
        step_nodes: dict[str, str] = {}
        event_nodes: dict[str, str] = {}
        for step in journey["steps"]:
            event_id = step["timeline_event_id"]
            node = add(
                "journey_step",
                "D2 event assertion and distinct occurrence/recording/recipient-availability clocks; "
                "source linkage is caller-declared, polarity is not interpreted | "
                + canonical_bytes(events[event_id]).decode("utf-8"),
                declaration_id=step["id"],
                snapshot_id=step["snapshot_id"],
            )
            step_nodes[step["id"]] = node
            event_nodes[event_id] = node
            link(
                node,
                snapshot_nodes[step["snapshot_id"]],
                "supplied journey snapshot binding; array position is not time",
                "journey_step",
                step["id"],
            )
            link(
                focus_node,
                node,
                "supplied journey scope; not consent or temporal order",
                "journey_scope",
            )
        for row in journey["interfaces"]:
            link(
                step_nodes[row["from_step_id"]],
                step_nodes[row["to_step_id"]],
                "Supplied interface; no temporal order inferred | " + attribution(row),
                "interface",
                row["id"],
                row["basis_statement_ids"],
            )
        clock_nodes: dict[str, str] = {}
        for clock in object_rows(timeline["clock_assertions"]):
            identity = text(clock["id"], "D2 clock id")
            node = add(
                "d2_clock",
                "D2 source-bound clock assertion | " + canonical_bytes(clock).decode("utf-8"),
                declaration_id=identity,
            )
            clock_nodes[identity] = node
            link(
                node,
                event_nodes[text(clock["event_id"], "D2 clock event")],
                "stored clock domain "
                + text(clock["kind"], "D2 clock kind")
                + "; recipient "
                + str(clock["recipient_id"]),
                "d2_clock",
                identity,
            )
        for relation in object_rows(timeline["relations"]):
            identity = text(relation["id"], "D2 relation id")
            node = add(
                "d2_relation",
                "D2 caller-declared before assertion; source identity is not truth | "
                + canonical_bytes(relation).decode("utf-8"),
                declaration_id=identity,
            )
            for key in ("before_event_id", "after_event_id"):
                link(
                    node,
                    event_nodes[text(relation[key], key)],
                    "stored " + key,
                    "d2_relation_binding",
                    identity,
                )
        for amendment in object_rows(timeline["amendments"]):
            identity = text(amendment["id"], "D2 amendment id")
            node = add(
                "d2_amendment",
                "D2 supplied clock amendment | " + canonical_bytes(amendment).decode("utf-8"),
                declaration_id=identity,
            )
            for key in ("earlier_clock_id", "later_clock_id"):
                link(
                    node,
                    clock_nodes[text(amendment[key], key)],
                    "stored " + key,
                    "d2_amendment_binding",
                    identity,
                )
        consistency = require_object(timeline["consistency"], context="D2 consistency")
        summary = add(
            "d2_status",
            "D2 partial order; no extra order from step position, interfaces, recording or availability. "
            "Direct edges do not enumerate every D2 pair result. Consult the retained pair results "
            "for transitive order, same reported time, unknown or inconsistency. "
            "Consistency: "
            + canonical_bytes(consistency).decode("utf-8")
            + "; source admission verifies full-source witnesses, not event truth.",
        )
        link(summary, focus_node, "retrospective D2 state; no D3 entitlement", "d2_status")
        for edge in object_rows(timeline["edges"]):
            link(
                event_nodes[text(edge["before_event_id"], "D2 before event")],
                event_nodes[text(edge["after_event_id"], "D2 after event")],
                "D2 supplied/derived order | "
                + canonical_bytes(edge).decode("utf-8")
                + "; consistency "
                + text(consistency["status"], "D2 consistency status"),
                "d2_" + text(edge["kind"], "D2 edge kind"),
            )
    if extension:
        views = {row["view"] for row in spec["snapshots"]}
        mode = "comparison" if len(views) == 2 else next(iter(views))
        lines = [
            "seips-beta",
            'title "SEIPS 2006 source-linked subset"',
            'accTitle "Synthetic SEIPS 2006 subset"',
            'accDescr "Supplied work-system descriptions; no causal inference, consent or effectiveness established."',
            "option mode=" + mode,
        ]
        for binding in bindings:
            lines.append(
                f"node {binding['id']} {binding['component_kind']} "
                + _extension_quote(binding["display_label"])
                + f" view={binding['view']} canonicalId="
                + _extension_quote(binding["canonical_id"] or "")
            )
        for index, relationship in enumerate(relationships):
            lines.append(
                f"edge e{index} {relationship['from_id']} -> {relationship['to_id']} "
                + _extension_quote(text(relationship["meaning"], "extension edge label"))
                + " kind="
                + text(relationship["kind"], "extension edge kind")
            )
        mermaid = "\n".join(lines) + "\n"
        if len(mermaid.encode("utf-8")) > MAX_SOURCE_BYTES:
            raise ValueError("SEIPS extension source exceeds the shared byte limit")
    else:
        mermaid = flowchart(
            "Source-linked " + profile,
            [(row["id"], row["display_label"]) for row in bindings],
            edges,
        )
    unique_ids = list(dict.fromkeys(row["canonical_id"] for row in spec["placements"]))
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": supplied_spec,
        "presentation": presentation,
        "timeline_case": supplied_case,
        "timeline": timeline,
        "source_profile": {
            "id": profile,
            **SOURCES[profile],
            "retrieved_on": "2026-12-20",
            "rights_scope": "Cited, paraphrased method and original synthetic examples; no reproduced figures or instrument.",
        },
        "bindings": bindings,
        "relationships": relationships,
        "unique_canonical_entity_ids": unique_ids,
        "unique_canonical_entity_count": len(unique_ids),
        "placement_count": len(spec["placements"]),
        "snapshot_count": len(snapshots),
        "missing_component_kinds": missing_components,
        "missing_engagement_process_ids": missing_engagement,
        "differing_engagement_process_ids": differing_engagement,
        "missing_context_snapshot_ids": missing_contexts,
        "missing_context_kinds": missing_context_kinds,
        "findings_promoted": False,
        "causal_effect_estimated": False,
        "effectiveness_inferred_from_completion": False,
        "consent_inferred": False,
        "step_order_is_temporal_evidence": False,
        "interface_is_temporal_evidence": False,
    }
    return make_view(
        method="seips",
        profile=profile,
        record_fingerprint=expected_fingerprint,
        inputs={
            "canonical_record": source,
            "method_spec": supplied_spec,
            "timeline_case": supplied_case,
        },
        mermaid=mermaid,
        reading=reading,
        limitations=[
            "Explicit versioned SEIPS projection; a diagram is not a completed or clinically qualified SEIPS analysis.",
            "Classifications, interactions, engagement and adaptations are attributed declarations, not demonstrated causes.",
            "Repeated placements share canonical identity; missing inventory or assessment is not evidence of absence.",
            "Patient/staff presence, source contribution and work engagement do not establish consent, co-design or endorsement.",
            "Action completion does not establish effectiveness; unplanned adaptation is not automatically improvement.",
            "SEIPS 3.0 here is retrospective synthetic D2 only; availability is not reading, understanding or actor-cutoff entitlement.",
            "Step-array order and interface links never establish temporal order; D2 uncertainty and inconsistency remain visible.",
            "Presentation: "
            + presentation
            + "; browser visual qualification is recorded separately.",
        ],
    )


def verify_seips_view(view: object) -> bool:
    """Replay the bound version, route, canonical record, overlay and optional D2 input."""
    if not is_object(view):
        return False
    try:
        json_object(view, "SEIPS view", limit=MAX_VIEW_BYTES)
        if view.get("method") != "seips":
            return False
        reading = require_object(view.get("reading"), context="reading")
        expected = project_seips(
            reading.get("canonical_record"),
            reading.get("method_spec"),
            expected_fingerprint=text(view.get("record_fingerprint"), "record fingerprint"),
            timeline_case=reading.get("timeline_case"),
            presentation=text(reading.get("presentation"), "presentation"),
        )
        return canonical_bytes(view) == canonical_bytes(expected)
    except (ValueError, TypeError, KeyError, RecursionError, OverflowError):
        return False
