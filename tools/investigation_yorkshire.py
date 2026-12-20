"""Yorkshire practical-checklist mapping over the shared canonical factor view."""

from __future__ import annotations

from copy import deepcopy
from typing import Literal, TypedDict

from tools.evidence_core import canonical_bytes
from tools.investigation_factors import (
    factor_display_label,
    factor_identifiers,
    factor_typed_id,
)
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

PROFILE = "ycff-improvement-academy-checklist-1"
SOURCE_URL = (
    "https://improvementacademy.org/wp-content/uploads/2022/02/"
    "Yorkshire-Contributory-Factors-Framework-Checklist.pdf"
)
GROUPS: tuple[tuple[str, str, tuple[tuple[str, str], ...]], ...] = (
    (
        "situational",
        "Situational Factors",
        (
            ("team_factors", "Team factors"),
            ("individual_staff_factors", "Individual staff factors"),
            ("task_characteristics", "Task characteristics"),
            ("patient_factors", "Patient factors"),
        ),
    ),
    (
        "local_working",
        "Local Working Conditions",
        (
            ("workload_staffing", "Workload and staffing issues"),
            ("leadership_supervision_roles", "Leadership, Supervision and Roles"),
            ("drugs_equipment_supplies", "Drugs, Equipment and Supplies"),
        ),
    ),
    (
        "organisational",
        "Organisational Factors",
        (
            ("physical_environment", "Physical environment"),
            ("support_other_departments", "Support from other departments"),
            ("scheduling_bed_management", "Scheduling and Bed Management"),
            ("staff_training_education", "Staff training and Education"),
        ),
    ),
    (
        "external",
        "External Factors",
        (
            ("equipment_supplies_drugs_design", "Design of Equipment, Supplies and Drugs"),
            ("national_policies", "National policies"),
        ),
    ),
    (
        "communication_culture",
        "Communication and Culture",
        (
            ("safety_culture", "Safety culture"),
            ("verbal_written_communication", "Verbal and Written communication"),
        ),
    ),
)
CATEGORY_IDS = frozenset(
    category_id for _, _, categories in GROUPS for category_id, _ in categories
)


class Membership(TypedDict):
    factor_id: str
    category_id: str
    basis_statement_ids: list[str]


class Assessment(TypedDict):
    category_id: str
    author_role_id: str
    state: str
    basis_statement_ids: list[str]
    uncertainty: str | None


class Specification(TypedDict):
    problem_statement_id: str
    factor_ids: list[str]
    memberships: list[Membership]
    assessments: list[Assessment]


class Binding(TypedDict):
    id: str
    kind: Literal["problem", "group", "category", "factor", "unclassified_group"]
    canonical_id: str | None
    group_id: str | None
    category_id: str | None
    display_label: str


def _category(value: object) -> str:
    identifier = text(value, "category_id")
    if identifier not in CATEGORY_IDS:
        raise ValueError("unknown category in the fixed Yorkshire practical-checklist profile")
    return identifier


def _basis(value: object, indexed: dict[str, tuple[str, JsonObject]]) -> list[str]:
    identifiers = factor_identifiers(value, "basis_statement_ids")
    for identifier in identifiers:
        factor_typed_id(identifier, "statements", indexed)
    return identifiers


def _specification(value: JsonObject, indexed: dict[str, tuple[str, JsonObject]]) -> Specification:
    required = {"schema_version", "problem_statement_id", "factor_ids", "memberships"}
    if not required <= set(value) or not set(value) <= required | {"assessments"}:
        raise ValueError("Yorkshire specification fields are invalid")
    if value["schema_version"] != "yorkshire-checklist-1":
        raise ValueError("unsupported Yorkshire specification version")
    problem = factor_typed_id(value["problem_statement_id"], "statements", indexed)
    factor_ids = factor_identifiers(value["factor_ids"], "factor_ids")
    for factor_id in factor_ids:
        factor_typed_id(factor_id, "factors", indexed)
    selected = set(factor_ids)
    rows = value["memberships"]
    if not is_array(rows) or len(rows) > MAX_EDGES:
        raise ValueError("memberships must be a bounded array")
    memberships: list[Membership] = []
    seen: set[tuple[str, str]] = set()
    for value_row in rows:
        row = require_object(value_row, context="membership")
        if not {"factor_id", "category_id"} <= set(row) or not set(row) <= {
            "factor_id",
            "category_id",
            "basis_statement_ids",
        }:
            raise ValueError("Yorkshire membership fields are invalid")
        factor_id = text(row["factor_id"], "membership factor_id")
        if factor_id not in selected:
            raise ValueError("membership references an unselected factor")
        category_id = _category(row["category_id"])
        key = (factor_id, category_id)
        if key in seen:
            raise ValueError("duplicate factor-to-category membership")
        seen.add(key)
        memberships.append(
            {
                "factor_id": factor_id,
                "category_id": category_id,
                "basis_statement_ids": _basis(row.get("basis_statement_ids", []), indexed),
            }
        )
    rows = value.get("assessments", [])
    if not is_array(rows) or len(rows) > MAX_NODES:
        raise ValueError("assessments must be a bounded array")
    assessments: list[Assessment] = []
    seen = set()
    for value_row in rows:
        row = require_object(value_row, context="assessment")
        required_fields = {"category_id", "author_role_id", "state", "basis_statement_ids"}
        if not required_fields <= set(row) or not set(row) <= required_fields | {"uncertainty"}:
            raise ValueError("Yorkshire assessment fields are invalid or incomplete")
        category_id = _category(row["category_id"])
        author = factor_typed_id(row["author_role_id"], "roles", indexed)
        state = row["state"]
        if not isinstance(state, str) or state not in {"yes", "maybe", "no", "unassessed"}:
            raise ValueError("assessment state must be yes, maybe, no or unassessed")
        key = (category_id, author)
        # ponytail: one response per role/category snapshot; dated history stays in source records.
        if key in seen:
            raise ValueError("duplicate assessment for the same category and author role")
        seen.add(key)
        assessments.append(
            {
                "category_id": category_id,
                "author_role_id": author,
                "state": state,
                "basis_statement_ids": _basis(row["basis_statement_ids"], indexed),
                "uncertainty": text(row["uncertainty"], "assessment uncertainty")
                if "uncertainty" in row
                else None,
            }
        )
    return {
        "problem_statement_id": problem,
        "factor_ids": factor_ids,
        "memberships": memberships,
        "assessments": assessments,
    }


def project_yorkshire(
    record: object,
    method_spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    """Preserve attributed checklist responses without inferring a causal finding."""
    source = admit_record(record, expected_fingerprint, data_class)
    indexed = entity_index(source)
    supplied_spec = deepcopy(json_object(method_spec, "Yorkshire specification"))
    spec = _specification(supplied_spec, indexed)
    classified = {row["factor_id"] for row in spec["memberships"]}
    unclassified = [identifier for identifier in spec["factor_ids"] if identifier not in classified]
    node_count = 1 + len(GROUPS) + len(CATEGORY_IDS) + len(spec["factor_ids"]) + bool(unclassified)
    edge_count = len(GROUPS) + len(CATEGORY_IDS) + len(spec["memberships"])
    edge_count += len(unclassified) + bool(unclassified)
    if node_count > MAX_NODES or edge_count > MAX_EDGES:
        raise ValueError("Yorkshire exceeds the shared node or relationship limit")
    canonical_relationships = object_rows(source.get("relationships"))
    bindings: list[Binding] = []
    edges: list[tuple[str, str, str]] = []
    graph_relationships: list[JsonObject] = []

    def add(
        kind: Literal["problem", "group", "category", "factor", "unclassified_group"],
        canonical_id: str | None,
        group_id: str | None,
        category_id: str | None,
        label: str,
    ) -> str:
        identifier = f"n{len(bindings)}"
        bindings.append(
            {
                "id": identifier,
                "kind": kind,
                "canonical_id": canonical_id,
                "group_id": group_id,
                "category_id": category_id,
                "display_label": text(label, "Yorkshire display label"),
            }
        )
        return identifier

    def link(start: str, end: str, meaning: str, basis_ids: list[str]) -> None:
        edges.append((start, end, meaning))
        graph_relationships.append(
            {
                "from_id": start,
                "to_id": end,
                "meaning": meaning,
                "basis_statement_ids": basis_ids,
            }
        )

    problem = spec["problem_statement_id"]
    root = add(
        "problem",
        problem,
        None,
        None,
        factor_display_label("Problem", problem, [], indexed, canonical_relationships),
    )
    category_nodes: dict[str, str] = {}
    missing_assessments: list[str] = []
    differing_assessments: list[str] = []
    for group_id, group_label, categories in GROUPS:
        group_node = add("group", None, group_id, None, "Checklist group: " + group_label)
        link(group_node, root, "fixed checklist group; no causal inference", [])
        for category_id, category_label in categories:
            rows = [row for row in spec["assessments"] if row["category_id"] == category_id]
            parts = ["Checklist category: " + category_label]
            if not rows:
                missing_assessments.append(category_id)
                parts.append("unassessed: no assessment supplied")
            states = {row["state"] for row in rows if row["state"] != "unassessed"}
            if len(states) > 1:
                differing_assessments.append(category_id)
                parts.append("different supplied assessments; no combined judgement")
            for assessment in rows:
                parts.append(
                    factor_display_label(
                        "Supplied assessment " + assessment["state"] + "; attributed to",
                        assessment["author_role_id"],
                        [],
                        indexed,
                        canonical_relationships,
                    )
                )
                if not assessment["basis_statement_ids"]:
                    parts.append("no assessment basis supplied")
                for statement_id in assessment["basis_statement_ids"]:
                    parts.append(
                        factor_display_label(
                            "Supplied assessment basis",
                            statement_id,
                            [],
                            indexed,
                            canonical_relationships,
                        )
                    )
                if assessment["uncertainty"] is not None:
                    parts.append("Supplied assessment uncertainty: " + assessment["uncertainty"])
            category_node = add("category", None, group_id, category_id, " | ".join(parts))
            category_nodes[category_id] = category_node
            link(category_node, group_node, "fixed checklist category; no causal inference", [])
    factor_nodes: dict[str, str] = {}
    for factor_id in spec["factor_ids"]:
        basis_ids = list(
            dict.fromkeys(
                identifier
                for row in spec["memberships"]
                if row["factor_id"] == factor_id
                for identifier in row["basis_statement_ids"]
            )
        )
        factor_nodes[factor_id] = add(
            "factor",
            factor_id,
            None,
            None,
            factor_display_label("Factor", factor_id, basis_ids, indexed, canonical_relationships),
        )
    for row in spec["memberships"]:
        basis = row["basis_statement_ids"]
        meaning = "supplied category mapping; " + (
            "basis statements: " + ", ".join(basis) if basis else "no basis statement supplied"
        )
        link(factor_nodes[row["factor_id"]], category_nodes[row["category_id"]], meaning, basis)
    if unclassified:
        group_node = add(
            "unclassified_group",
            None,
            None,
            None,
            "Unclassified: no supplied checklist category mapping",
        )
        link(group_node, root, "unclassified factors retained; no category inferred", [])
        for factor_id in unclassified:
            link(factor_nodes[factor_id], group_node, "no supplied category mapping", [])
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": supplied_spec,
        "source_profile": {
            "id": PROFILE,
            "title": "Yorkshire Contributory Factors Framework practical checklist",
            "source_url": SOURCE_URL,
            "publisher_version": None,
            "publication_date": None,
            "snapshot_date": "2026-12-20",
            "acknowledgement": (
                "Yorkshire and Humber Improvement Academy; "
                "Bradford Teaching Hospitals NHS Foundation Trust"
            ),
            "rights_notice": (
                "The source permits adaptation and sharing with acknowledgement. "
                "Its Creative Commons notice does not identify a licence variant."
            ),
        },
        "bindings": bindings,
        "relationships": graph_relationships,
        "unique_factor_count": len(spec["factor_ids"]),
        "placement_count": len(spec["memberships"]),
        "classified_factor_count": len(classified),
        "unclassified_factor_ids": unclassified,
        "assessment_count": len(spec["assessments"]),
        "missing_assessment_category_ids": missing_assessments,
        "differing_assessment_category_ids": differing_assessments,
        "findings_promoted": False,
        "causal_effect_estimated": False,
    }
    return make_view(
        method="yorkshire",
        profile=PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied_spec},
        mermaid=flowchart(
            "Yorkshire practical-checklist factor mapping",
            [(binding["id"], binding["display_label"]) for binding in bindings],
            edges,
        ),
        reading=reading,
        limitations=[
            "This is the unversioned Improvement Academy practical checklist, not the original research taxonomy.",
            "Checklist groupings and supplied factor mappings do not demonstrate causation.",
            "Assessments are attributed declarations; missing responses are unassessed, never No.",
            "Different supplied assessments remain separate; this view gives no combined judgement.",
            "A factor has one canonical identity even when mapped to several categories.",
            "Selection is optional; no SAC threshold or second London Protocol classification is imposed.",
            "A framework label does not authorise clinical or organisational use or establish source licence rights.",
        ],
    )


def verify_yorkshire_view(view: object) -> bool:
    """Replay the fixed profile and all bound states, rather than trust a checksum."""
    if not is_object(view):
        return False
    try:
        json_object(view, "Yorkshire view", limit=MAX_VIEW_BYTES)
        if view.get("method") != "yorkshire":
            return False
        reading = require_object(view.get("reading"), context="reading")
        expected = project_yorkshire(
            reading.get("canonical_record"),
            reading.get("method_spec"),
            expected_fingerprint=text(view.get("record_fingerprint"), "record fingerprint"),
        )
        return canonical_bytes(view) == canonical_bytes(expected)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return False
