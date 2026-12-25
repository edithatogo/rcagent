"""Fixed, attributed taxonomy projections over shared canonical factor contracts."""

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

HFACS_PROFILE = "hfacs-faa-2000-taxonomy-1"
HFACS_SOURCE_URL = "https://rosap.ntl.bts.gov/view/dot/21482/dot_21482_DS1.pdf"
TaxonomyKind = Literal["level", "group", "category"]
# Original FAA February 2000 Figures 2-5: four levels, four groups and 17 leaves.
# This is trusted fixed data, not a caller-supplied taxonomy/graph language.
HFACS_NODES: tuple[tuple[str, str, str | None, TaxonomyKind], ...] = (
    ("unsafe_acts", "Unsafe Acts", None, "level"),
    ("errors", "Errors", "unsafe_acts", "group"),
    ("decision_errors", "Decision Errors", "errors", "category"),
    ("skill_based_errors", "Skill-Based Errors", "errors", "category"),
    ("perceptual_errors", "Perceptual Errors", "errors", "category"),
    ("violations", "Violations", "unsafe_acts", "group"),
    ("routine", "Routine", "violations", "category"),
    ("exceptional", "Exceptional", "violations", "category"),
    ("preconditions_for_unsafe_acts", "Preconditions for Unsafe Acts", None, "level"),
    (
        "substandard_conditions_of_operators",
        "Substandard Conditions of Operators",
        "preconditions_for_unsafe_acts",
        "group",
    ),
    (
        "adverse_mental_states",
        "Adverse Mental States",
        "substandard_conditions_of_operators",
        "category",
    ),
    (
        "adverse_physiological_states",
        "Adverse Physiological States",
        "substandard_conditions_of_operators",
        "category",
    ),
    (
        "physical_mental_limitations",
        "Physical/Mental Limitations",
        "substandard_conditions_of_operators",
        "category",
    ),
    (
        "substandard_practices_of_operators",
        "Substandard Practices of Operators",
        "preconditions_for_unsafe_acts",
        "group",
    ),
    (
        "crew_resource_mismanagement",
        "Crew Resource Mismanagement",
        "substandard_practices_of_operators",
        "category",
    ),
    ("personal_readiness", "Personal Readiness", "substandard_practices_of_operators", "category"),
    ("unsafe_supervision", "Unsafe Supervision", None, "level"),
    ("inadequate_supervision", "Inadequate Supervision", "unsafe_supervision", "category"),
    (
        "planned_inappropriate_operations",
        "Planned Inappropriate Operations",
        "unsafe_supervision",
        "category",
    ),
    ("failed_to_correct_problem", "Failed to Correct Problem", "unsafe_supervision", "category"),
    ("supervisory_violations", "Supervisory Violations", "unsafe_supervision", "category"),
    ("organizational_influences", "Organizational Influences", None, "level"),
    ("resource_management", "Resource Management", "organizational_influences", "category"),
    ("organizational_climate", "Organizational Climate", "organizational_influences", "category"),
    ("organizational_process", "Organizational Process", "organizational_influences", "category"),
)
HFACS_LEAVES = frozenset(identity for identity, _, _, kind in HFACS_NODES if kind == "category")


class Mapping(TypedDict):
    factor_id: str
    category_id: str | None
    author_role_id: str
    disposition: str
    basis_statement_ids: list[str]
    uncertainty: str | None


class Specification(TypedDict):
    problem_statement_id: str
    factor_ids: list[str]
    mappings: list[Mapping]


class Binding(TypedDict):
    id: str
    kind: Literal["problem", "level", "group", "category", "factor", "unclassified_group"]
    canonical_id: str | None
    taxonomy_id: str | None
    parent_id: str | None
    display_label: str


def _hfacs_specification(
    value: JsonObject, indexed: dict[str, tuple[str, JsonObject]]
) -> Specification:
    if set(value) != {"schema_version", "problem_statement_id", "factor_ids", "mappings"}:
        raise ValueError("HFACS specification fields are invalid")
    if value["schema_version"] != "hfacs-faa-2000-1":
        raise ValueError("unsupported HFACS taxonomy specification version")
    problem = factor_typed_id(value["problem_statement_id"], "statements", indexed)
    factor_ids = factor_identifiers(value["factor_ids"], "factor_ids")
    for identifier in factor_ids:
        factor_typed_id(identifier, "factors", indexed)
    selected = set(factor_ids)
    rows = value["mappings"]
    if not is_array(rows) or len(rows) > MAX_EDGES:
        raise ValueError("mappings must be a bounded array")
    mappings: list[Mapping] = []
    seen: set[tuple[str, str | None, str]] = set()
    for value_row in rows:
        row = require_object(value_row, context="HFACS mapping")
        required = {
            "factor_id",
            "category_id",
            "author_role_id",
            "disposition",
            "basis_statement_ids",
        }
        if not required <= set(row) or not set(row) <= required | {"uncertainty"}:
            raise ValueError("HFACS mapping fields are invalid or incomplete")
        factor_id = text(row["factor_id"], "mapping factor_id")
        if factor_id not in selected:
            raise ValueError("HFACS mapping references an unselected factor")
        category = row["category_id"]
        category_id = None if category is None else text(category, "category_id")
        if category_id is not None and category_id not in HFACS_LEAVES:
            raise ValueError("unknown leaf in the fixed FAA 2000 HFACS taxonomy")
        author = factor_typed_id(row["author_role_id"], "roles", indexed)
        disposition = text(row["disposition"], "mapping disposition")
        if disposition not in {"candidate", "ambiguous", "not_classifiable"}:
            raise ValueError("unsupported supplied HFACS mapping disposition")
        uncertainty = (
            text(row["uncertainty"], "mapping uncertainty") if "uncertainty" in row else None
        )
        if (category_id is None) != (disposition == "not_classifiable"):
            raise ValueError("only not_classifiable mappings have a null category")
        if disposition == "not_classifiable" and uncertainty is None:
            raise ValueError("not_classifiable requires a supplied reason in uncertainty")
        key = (factor_id, category_id, author)
        # ponytail: one declaration per factor/category/author snapshot; source revisions retain history.
        if key in seen:
            raise ValueError("duplicate factor/category/author mapping")
        seen.add(key)
        basis = factor_identifiers(row["basis_statement_ids"], "basis_statement_ids")
        for identifier in basis:
            factor_typed_id(identifier, "statements", indexed)
        mappings.append(
            {
                "factor_id": factor_id,
                "category_id": category_id,
                "author_role_id": author,
                "disposition": disposition,
                "basis_statement_ids": basis,
                "uncertainty": uncertainty,
            }
        )
    return {"problem_statement_id": problem, "factor_ids": factor_ids, "mappings": mappings}


def project_hfacs(
    record: object,
    method_spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    """Display supplied FAA 2000 classifications without inferring blame or approval."""
    source = admit_record(record, expected_fingerprint, data_class)
    indexed = entity_index(source)
    supplied_spec = deepcopy(json_object(method_spec, "HFACS specification"))
    spec = _hfacs_specification(supplied_spec, indexed)
    mappings = spec["mappings"]
    declared = {row["factor_id"] for row in mappings}
    mapped = {row["factor_id"] for row in mappings if row["category_id"] is not None}
    abstained = {row["factor_id"] for row in mappings if row["disposition"] == "not_classifiable"}
    ambiguous = {row["factor_id"] for row in mappings if row["disposition"] == "ambiguous"}
    unmapped = [identity for identity in spec["factor_ids"] if identity not in declared]
    unclassified = [identity for identity in spec["factor_ids"] if identity not in mapped]
    unclassified_group = bool(unmapped or abstained)
    used_categories = {row["category_id"] for row in mappings if row["category_id"] is not None}
    unused_categories = [
        identity
        for identity, _, _, kind in HFACS_NODES
        if kind == "category" and identity not in used_categories
    ]
    node_count = 1 + len(HFACS_NODES) + len(spec["factor_ids"]) + unclassified_group
    edge_count = len(HFACS_NODES) + len(mappings) + len(unmapped) + unclassified_group
    if node_count > MAX_NODES or edge_count > MAX_EDGES:
        raise ValueError("HFACS exceeds the shared node or relationship limit")
    canonical_relationships = object_rows(source.get("relationships"))
    bindings: list[Binding] = []
    edges: list[tuple[str, str, str]] = []
    relationships: list[JsonObject] = []

    def add(
        kind: Literal["problem", "level", "group", "category", "factor", "unclassified_group"],
        label: str,
        canonical_id: str | None = None,
        taxonomy_id: str | None = None,
        parent_id: str | None = None,
    ) -> str:
        identity = f"n{len(bindings)}"
        bindings.append(
            {
                "id": identity,
                "kind": kind,
                "canonical_id": canonical_id,
                "taxonomy_id": taxonomy_id,
                "parent_id": parent_id,
                "display_label": text(label, "HFACS display label"),
            }
        )
        return identity

    def link(
        start: str,
        end: str,
        meaning: str,
        kind: str,
        mapping: Mapping | None = None,
        factor_id: str | None = None,
    ) -> None:
        meaning = text(meaning, "HFACS relationship label")
        edges.append((start, end, meaning))
        relationships.append(
            {
                "from_id": start,
                "to_id": end,
                "meaning": meaning,
                "kind": kind,
                "factor_id": mapping["factor_id"] if mapping is not None else factor_id,
                "category_id": mapping["category_id"] if mapping is not None else None,
                "author_role_id": mapping["author_role_id"] if mapping is not None else None,
                "disposition": mapping["disposition"] if mapping is not None else None,
                "basis_statement_ids": mapping["basis_statement_ids"]
                if mapping is not None
                else [],
            }
        )

    problem = spec["problem_statement_id"]
    root = add(
        "problem",
        factor_display_label(
            "Supplied investigation question", problem, [], indexed, canonical_relationships
        ),
        canonical_id=problem,
    )
    taxonomy_nodes: dict[str, str] = {}
    for identity, label, parent, kind in HFACS_NODES:
        target = root if parent is None else taxonomy_nodes[parent]
        label = f"FAA 2000 taxonomy {kind}: {label}; source label, not a finding"
        if identity in unused_categories:
            label += " | no supplied category mapping; not evidence of absence"
        node = add(kind, label, taxonomy_id=identity, parent_id=target)
        taxonomy_nodes[identity] = node
        link(node, target, "fixed taxonomy containment; no causal inference", "fixed_hierarchy")
    factor_nodes: dict[str, str] = {}
    for identity in spec["factor_ids"]:
        factor_nodes[identity] = add(
            "factor",
            factor_display_label(
                "Canonical factor; canonical review is not HFACS approval",
                identity,
                [],
                indexed,
                canonical_relationships,
            ),
            canonical_id=identity,
        )
    unclassified_node = root
    if unclassified_group:
        unclassified_node = add(
            "unclassified_group",
            "No category assigned by the indicated declaration; "
            "missing mappings and supplied not_classifiable remain distinct",
            parent_id=root,
        )
        link(
            unclassified_node,
            root,
            "unclassified declarations retained; no category inferred",
            "unclassified_scope",
        )
    for row in mappings:
        parts = [
            "Supplied HFACS mapping disposition: "
            + row["disposition"]
            + "; classification only, not cause, violation, responsibility or method approval",
            factor_display_label(
                "Attributed author role",
                row["author_role_id"],
                [],
                indexed,
                canonical_relationships,
            ),
        ]
        if not row["basis_statement_ids"]:
            parts.append("no mapping basis supplied; unsupported declaration")
        for identity in row["basis_statement_ids"]:
            parts.append(
                factor_display_label(
                    "Supplied mapping basis",
                    identity,
                    [],
                    indexed,
                    canonical_relationships,
                )
            )
        if row["uncertainty"] is not None:
            parts.append(
                (
                    "Supplied not_classifiable reason: "
                    if row["disposition"] == "not_classifiable"
                    else "Supplied uncertainty: "
                )
                + row["uncertainty"]
            )
        if row["disposition"] == "ambiguous" and row["uncertainty"] is None:
            parts.append("supplied ambiguity; no explanation supplied")
        target = (
            unclassified_node if row["category_id"] is None else taxonomy_nodes[row["category_id"]]
        )
        link(factor_nodes[row["factor_id"]], target, " | ".join(parts), "mapping", row)
    for identity in unmapped:
        link(
            factor_nodes[identity],
            unclassified_node,
            "no mapping supplied; no attributed not_classifiable declaration",
            "missing_mapping",
            factor_id=identity,
        )
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": supplied_spec,
        "source_profile": {
            "id": HFACS_PROFILE,
            "title": "The Human Factors Analysis and Classification System—HFACS",
            "authors": ["Scott A. Shappell", "Douglas A. Wiegmann"],
            "report_number": "DOT/FAA/AM-00/7",
            "publication_date": "2000-02",
            "publisher": "U.S. Department of Transportation, Federal Aviation Administration",
            "source_url": HFACS_SOURCE_URL,
            "source_figures": [2, 3, 4, 5],
            "retrieved_on": "2026-12-20",
            "rights_scope": (
                "Publicly distributed, unclassified original report; cited category labels only. "
                "No blanket licence for later commercial taxonomies, instruments or branding is inferred."
            ),
        },
        "bindings": bindings,
        "relationships": relationships,
        "unique_factor_count": len(spec["factor_ids"]),
        "mapping_count": len(mappings),
        "placement_count": sum(row["category_id"] is not None for row in mappings),
        "mapped_factor_count": len(mapped),
        "not_classifiable_mapping_count": sum(
            row["disposition"] == "not_classifiable" for row in mappings
        ),
        "ambiguous_mapping_count": sum(row["disposition"] == "ambiguous" for row in mappings),
        "unmapped_factor_ids": unmapped,
        "unclassified_factor_ids": unclassified,
        "not_classifiable_factor_ids": [
            identity for identity in spec["factor_ids"] if identity in abstained
        ],
        "ambiguous_factor_ids": [
            identity for identity in spec["factor_ids"] if identity in ambiguous
        ],
        "unmapped_category_ids": unused_categories,
        "findings_promoted": False,
        "causal_effect_estimated": False,
        "violation_inferred": False,
        "responsibility_inferred": False,
        "diagnosis_inferred": False,
        "method_approval_inferred": False,
        "ambiguity_inferred_from_multiple_mappings": False,
    }
    return make_view(
        method="hfacs",
        profile=HFACS_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied_spec},
        mermaid=flowchart(
            "Original FAA 2000 HFACS supplied factor classifications",
            [(row["id"], row["display_label"]) for row in bindings],
            edges,
        ),
        reading=reading,
        limitations=[
            "This profile is the original February 2000 FAA report: four levels and 17 leaf categories.",
            "The source labels describe an aviation-derived taxonomy, not a diagnosis or established clinical applicability.",
            "Mappings and dispositions are attributed declarations; no observed act is automatically a violation.",
            "A category placement does not prove causation, deliberate conduct, responsibility, employment judgement or sign-off.",
            "Canonical factor acceptance and source review do not approve HFACS, this mapping or its use.",
            "Different authors and supplied abstentions remain separate; there is no vote, consensus or preferred account.",
            "Repeated category mappings share one canonical factor identity and do not multiply independent findings.",
            "Missing mappings are distinct from explicit not_classifiable; neither becomes a negative causal finding.",
            "Multiple mappings alone do not imply ambiguity; only an explicit supplied disposition marks it.",
            "Select only for an unanswered classification question; no duplicate SEIPS or AcciMap analysis is required.",
            "Native Mermaid flowchart projection; browser visual and operational qualification are recorded separately.",
        ],
    )


def verify_hfacs_view(view: object) -> bool:
    """Reconstruct the fixed profile and complete declared mapping from bound inputs."""
    if not is_object(view):
        return False
    try:
        json_object(view, "HFACS view", limit=MAX_VIEW_BYTES)
        if view.get("method") != "hfacs":
            return False
        reading = require_object(view.get("reading"), context="reading")
        expected = project_hfacs(
            reading.get("canonical_record"),
            reading.get("method_spec"),
            expected_fingerprint=text(view.get("record_fingerprint"), "record fingerprint"),
        )
        return canonical_bytes(view) == canonical_bytes(expected)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return False
