"""Bounded CONSORT/PRISMA/cohort-selection flow profiles (Track 18 CM02).

Deterministic contract validator that renders a declared study-design flow as a
native Mermaid ``flowchart TD`` plus an accessible companion Markdown table.

Enforces distinct population units (participants, encounters, specimens, records,
reports, studies), rejects mixed-unit edges and exclusions, reconciles counts
only when branches or exclusion reasons are explicitly disjoint and exhaustive,
and reports discrepancies without silently modifying supplied values.

Does not add a new Mermaid renderer and establishes no clinical qualification.
"""

from __future__ import annotations

import graphlib
import re
from dataclasses import dataclass
from typing import Literal

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, object_rows

SCHEMA_VERSION = "cm02-cohort-flow-1"

StudyDesignProfile = Literal["consort-2025", "prisma-2020", "cohort-selection"]
PopulationUnit = Literal["participants", "encounters", "specimens", "records", "reports", "studies"]
FlowStageKind = Literal[
    "identification",
    "screening",
    "eligibility",
    "allocation",
    "inclusion",
    "analysis",
    "exclusion",
]

VALID_DESIGN_PROFILES: frozenset[str] = frozenset(
    {"consort-2025", "prisma-2020", "cohort-selection"}
)
VALID_POPULATION_UNITS: frozenset[str] = frozenset(
    {"participants", "encounters", "specimens", "records", "reports", "studies"}
)
VALID_FLOW_STAGES: frozenset[str] = frozenset(
    {
        "identification",
        "screening",
        "eligibility",
        "allocation",
        "inclusion",
        "analysis",
        "exclusion",
    }
)
_SAFE_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")


@dataclass(frozen=True, slots=True)
class ExclusionReason:
    """Single exclusion reason attached to a flow node."""

    reason_id: str
    label: str
    count: int
    unit: PopulationUnit
    source_refs: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class FlowNode:
    """Single cohort/PRISMA/CONSORT stage node with declared unit and count."""

    node_id: str
    label: str
    stage: FlowStageKind
    count: int
    unit: PopulationUnit
    denominator: int | None = None
    exclusions: tuple[ExclusionReason, ...] = ()
    exclusions_disjoint_exhaustive: bool = False
    source_refs: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class FlowEdge:
    """Directed flow edge connecting two same-unit nodes."""

    edge_id: str
    source_id: str
    target_id: str
    unit: PopulationUnit
    count: int | None = None
    disjoint_group: str | None = None


@dataclass(frozen=True, slots=True)
class CohortFlowSpec:
    """Versioned study-design flow specification."""

    flow_id: str
    title: str
    design_profile: StudyDesignProfile
    profile_version: str
    primary_unit: PopulationUnit
    nodes: tuple[FlowNode, ...]
    edges: tuple[FlowEdge, ...]
    source_basis: tuple[str, ...] = ()


def _require_non_empty(value: str, label: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{label} must be a non-empty string")
    return stripped


def _require_safe_id(value: str, label: str) -> str:
    stripped = _require_non_empty(value, label)
    if not _SAFE_ID_RE.fullmatch(stripped):
        raise ValueError(f"{label} must match ^[A-Za-z][A-Za-z0-9_-]{{0,63}}$: {value!r}")
    return stripped


def _require_non_negative_int(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a non-negative integer")
    return value


def _escape_mermaid_label(text: str) -> str:
    replacements = (
        ("\r\n", " "),
        ("\n", " "),
        ("\r", " "),
        ('"', "'"),
        ("[", "("),
        ("]", ")"),
        ("{", "("),
        ("}", ")"),
        ("<", "&lt;"),
        (">", "&gt;"),
        (";", ","),
        ("|", "/"),
    )
    cleaned = text
    for old, new in replacements:
        cleaned = cleaned.replace(old, new)
    return cleaned.strip()


def _escape_markdown_cell(text: str) -> str:
    return text.replace("\r\n", " ").replace("\n", " ").replace("\r", " ").replace("|", "\\|")


def _validate_and_index(
    spec: CohortFlowSpec,
) -> tuple[dict[str, FlowNode], tuple[str, ...]]:
    _require_non_empty(spec.flow_id, "flow_id")
    _require_non_empty(spec.title, "title")
    _require_non_empty(spec.profile_version, "profile_version")

    if spec.design_profile not in VALID_DESIGN_PROFILES:
        raise ValueError(f"unsupported design_profile: {spec.design_profile!r}")
    if spec.primary_unit not in VALID_POPULATION_UNITS:
        raise ValueError(f"unsupported primary_unit: {spec.primary_unit!r}")
    if not spec.nodes:
        raise ValueError("cohort flow must declare at least one node")

    nodes_by_id: dict[str, FlowNode] = {}
    for node in spec.nodes:
        node_id = _require_safe_id(node.node_id, "node_id")
        if node_id in nodes_by_id:
            raise ValueError(f"duplicate node_id: {node_id!r}")
        _require_non_empty(node.label, f"node {node_id} label")
        if node.stage not in VALID_FLOW_STAGES:
            raise ValueError(f"unsupported stage for node {node_id!r}: {node.stage!r}")
        if node.unit not in VALID_POPULATION_UNITS:
            raise ValueError(f"unsupported unit for node {node_id!r}: {node.unit!r}")
        count = _require_non_negative_int(node.count, f"node {node_id} count")
        if node.denominator is not None:
            denom = _require_non_negative_int(node.denominator, f"node {node_id} denominator")
            if denom < count:
                raise ValueError(
                    f"node {node_id!r} denominator ({denom}) must be >= count ({count})"
                )

        seen_reasons: set[str] = set()
        for reason in node.exclusions:
            reason_id = _require_safe_id(reason.reason_id, f"node {node_id} reason_id")
            if reason_id in seen_reasons:
                raise ValueError(f"duplicate reason_id {reason_id!r} on node {node_id!r}")
            seen_reasons.add(reason_id)
            _require_non_empty(reason.label, f"exclusion {reason_id} label")
            _require_non_negative_int(reason.count, f"exclusion {reason_id} count")
            if reason.unit != node.unit:
                raise ValueError(
                    f"mixed-unit exclusion rejected on node {node_id!r}: "
                    f"reason {reason_id!r} has unit {reason.unit!r} != {node.unit!r}"
                )
        nodes_by_id[node_id] = node

    seen_edges: set[str] = set()
    predecessors: dict[str, set[str]] = {nid: set() for nid in nodes_by_id}
    for edge in spec.edges:
        edge_id = _require_safe_id(edge.edge_id, "edge_id")
        if edge_id in seen_edges:
            raise ValueError(f"duplicate edge_id: {edge_id!r}")
        seen_edges.add(edge_id)
        if edge.source_id not in nodes_by_id:
            raise ValueError(f"edge {edge_id!r} references unknown source_id {edge.source_id!r}")
        if edge.target_id not in nodes_by_id:
            raise ValueError(f"edge {edge_id!r} references unknown target_id {edge.target_id!r}")
        if edge.source_id == edge.target_id:
            raise ValueError(f"edge {edge_id!r} forms a directed cycle (self-loop)")
        if edge.unit not in VALID_POPULATION_UNITS:
            raise ValueError(f"unsupported unit on edge {edge_id!r}: {edge.unit!r}")
        if edge.count is not None:
            _require_non_negative_int(edge.count, f"edge {edge_id} count")

        src = nodes_by_id[edge.source_id]
        dst = nodes_by_id[edge.target_id]
        if src.unit != dst.unit or edge.unit != src.unit:
            raise ValueError(
                f"mixed-unit edge rejected ({edge_id!r}): "
                f"{src.node_id}({src.unit}) -> {dst.node_id}({dst.unit}) with edge unit {edge.unit}"
            )
        predecessors[edge.target_id].add(edge.source_id)

    try:
        ordered = tuple(graphlib.TopologicalSorter(predecessors).static_order())
    except graphlib.CycleError as exc:
        raise ValueError(f"directed cycle detected in cohort flow graph: {exc}") from exc

    return nodes_by_id, ordered


def _evaluate_nodes(
    spec: CohortFlowSpec,
    discrepancies: list[JsonObject],
) -> list[JsonObject]:
    node_records: list[JsonObject] = []
    for node in spec.nodes:
        excl_sum: int | None = None
        if not node.exclusions:
            recon_status = "no_exclusions"
        elif not node.exclusions_disjoint_exhaustive:
            recon_status = "not_reconciled_overlapping"
        else:
            excl_sum = sum(r.count for r in node.exclusions)
            if node.denominator is None:
                recon_status = "not_reconciled_missing_denominator"
            else:
                expected_excl = node.denominator - node.count
                if excl_sum == expected_excl:
                    recon_status = "reconciled"
                else:
                    recon_status = "discrepancy"
                    discrepancies.append(
                        {
                            "kind": "exclusion_count_mismatch",
                            "node_id": node.node_id,
                            "unit": node.unit,
                            "denominator": node.denominator,
                            "count": node.count,
                            "expected_exclusion_total": expected_excl,
                            "supplied_exclusion_total": excl_sum,
                        }
                    )

        exclusions_json: list[JsonObject] = [
            {
                "reason_id": r.reason_id,
                "label": r.label,
                "count": r.count,
                "unit": r.unit,
                "source_refs": list(r.source_refs),
            }
            for r in node.exclusions
        ]
        node_records.append(
            {
                "node_id": node.node_id,
                "label": node.label,
                "stage": node.stage,
                "unit": node.unit,
                "count": node.count,
                "denominator": node.denominator,
                "exclusions_disjoint_exhaustive": node.exclusions_disjoint_exhaustive,
                "exclusion_sum": excl_sum,
                "reconciliation_status": recon_status,
                "exclusions": exclusions_json,
                "source_refs": list(node.source_refs),
            }
        )
    return node_records


def _evaluate_disjoint_edge_groups(
    spec: CohortFlowSpec,
    nodes_by_id: dict[str, FlowNode],
    discrepancies: list[JsonObject],
) -> None:
    groups: dict[tuple[str, str], list[FlowEdge]] = {}
    for edge in spec.edges:
        if edge.disjoint_group is None:
            continue
        group_name = _require_non_empty(edge.disjoint_group, f"edge {edge.edge_id} disjoint_group")
        key = (edge.source_id, group_name)
        groups.setdefault(key, []).append(edge)

    for (source_id, group_name), group_edges in sorted(groups.items()):
        if any(e.count is None for e in group_edges):
            continue
        src = nodes_by_id[source_id]
        branch_total = sum(e.count for e in group_edges if e.count is not None)
        if branch_total != src.count:
            discrepancies.append(
                {
                    "kind": "disjoint_branch_mismatch",
                    "source_id": source_id,
                    "disjoint_group": group_name,
                    "unit": src.unit,
                    "source_count": src.count,
                    "branch_total": branch_total,
                    "edge_ids": [e.edge_id for e in group_edges],
                }
            )


def _mermaid_node_ids(nodes: tuple[FlowNode, ...]) -> dict[str, str]:
    """Map node IDs to collision-free, hyphen-free Mermaid flowchart identifiers."""
    used: set[str] = set()
    mapping: dict[str, str] = {}
    for node in nodes:
        candidate = node.node_id.replace("-", "_")
        resolved = candidate
        suffix = 2
        while resolved in used:
            resolved = f"{candidate}_{suffix}"
            suffix += 1
        used.add(resolved)
        mapping[node.node_id] = resolved
    return mapping


def _render_mermaid(spec: CohortFlowSpec) -> str:
    mermaid_ids = _mermaid_node_ids(spec.nodes)
    lines: list[str] = ["flowchart TD"]
    for node in spec.nodes:
        safe_label = _escape_mermaid_label(node.label)
        node_text = f"{safe_label} (n={node.count} {node.unit})"
        lines.append(f'    {mermaid_ids[node.node_id]}["{node_text}"]')
    for edge in spec.edges:
        source_id = mermaid_ids[edge.source_id]
        target_id = mermaid_ids[edge.target_id]
        if edge.count is not None:
            lines.append(f'    {source_id} -->|"{edge.count} {edge.unit}"| {target_id}')
        else:
            lines.append(f"    {source_id} --> {target_id}")
    return "\n".join(lines) + "\n"


def _render_companion_table(node_records: list[JsonObject]) -> str:
    lines: list[str] = [
        "| Node ID | Stage | Label | Unit | Count | Denominator | Exclusions | Reconciliation | Sources |",
        "| --- | --- | --- | --- | ---: | ---: | --- | --- | --- |",
    ]
    for raw in node_records:
        denom_str = "—" if raw["denominator"] is None else str(raw["denominator"])
        exclusions = object_rows(raw["exclusions"])
        if exclusions:
            excl_parts = [f"{e['label']}: {e['count']}" for e in exclusions]
            excl_str = "; ".join(excl_parts)
        else:
            excl_str = "—"
        sources = raw["source_refs"]
        src_str = ", ".join(str(s) for s in sources) if is_array(sources) and sources else "—"
        lines.append(
            f"| {raw['node_id']} | {raw['stage']} | {_escape_markdown_cell(str(raw['label']))} "
            f"| {raw['unit']} | {raw['count']} | {denom_str} "
            f"| {_escape_markdown_cell(excl_str)} | {raw['reconciliation_status']} "
            f"| {_escape_markdown_cell(src_str)} |"
        )
    return "\n".join(lines) + "\n"


def evaluate_cohort_flow(spec: CohortFlowSpec) -> JsonObject:
    """Validate a cohort-flow specification and return Mermaid + companion table + digest."""
    nodes_by_id, topological_order = _validate_and_index(spec)
    discrepancies: list[JsonObject] = []
    node_records = _evaluate_nodes(spec, discrepancies)
    _evaluate_disjoint_edge_groups(spec, nodes_by_id, discrepancies)

    mermaid = _render_mermaid(spec)
    companion_table = _render_companion_table(node_records)
    edges_json: list[JsonObject] = [
        {
            "edge_id": e.edge_id,
            "source_id": e.source_id,
            "target_id": e.target_id,
            "unit": e.unit,
            "count": e.count,
            "disjoint_group": e.disjoint_group,
        }
        for e in spec.edges
    ]

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "flow_id": spec.flow_id,
        "title": spec.title,
        "design_profile": spec.design_profile,
        "profile_version": spec.profile_version,
        "primary_unit": spec.primary_unit,
        "source_basis": list(spec.source_basis),
        "topological_order": list(topological_order),
        "nodes": node_records,
        "edges": edges_json,
        "discrepancies": discrepancies,
        "mermaid": mermaid,
        "companion_table_markdown": companion_table,
        "renderer_kind": "native_mermaid_flowchart_profile",
        "new_renderer_added": False,
        "clinical_qualification": "not_established",
    }
    payload["report_sha256"] = fingerprint(payload)
    return payload
