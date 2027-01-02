"""Bounded decision/chance/outcome tree validator (Track 18 CM04).

Validates a deterministic decision-analysis tree contract using namespaced
node/branch identifiers (``dec:<slug>``, ``chn:<slug>``, ``out:<slug>``,
``br:<slug>``), rooted-tree topology checks, explicit probability-sum accounting
on chance nodes, and non-defaulted unknown probabilities/utilities.

Expected-value rollback, optimal strategy selection, sensitivity analysis,
ICER/QALY computation, and clinical recommendations are intentionally out of
scope; numerical modelling remains with Track 17.

Emits a deterministic canonical summary, a native Mermaid ``flowchart LR``
representation, an accessible companion Markdown table, and a
permutation-invariant SHA-256 ``result_fingerprint``.

Does not add a new Mermaid renderer and establishes no clinical qualification.
"""

from __future__ import annotations

import math
import re

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

SCHEMA_VERSION = "cm04-decision-analysis-tree-1"
MODEL_ID = "decision-analysis-tree-v1"

VALID_NODE_KINDS: frozenset[str] = frozenset({"decision", "chance", "outcome"})
VALID_PROBABILITY_SUM_MODES: frozenset[str] = frozenset(
    {"strict_sum_to_one", "incomplete_explicit"}
)

_TOP_KEYS: frozenset[str] = frozenset(
    {
        "schema_version",
        "fixture_id",
        "model_id",
        "probability_sum_mode",
        "utility_unit",
        "nodes",
        "branches",
        "limitations",
    }
)
_NODE_KEYS: frozenset[str] = frozenset(
    {"node_id", "label", "kind", "utility", "utility_unit", "source_refs"}
)
_BRANCH_KEYS: frozenset[str] = frozenset(
    {"branch_id", "label", "from_node", "to_node", "probability", "source_refs"}
)

_SAFE_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
_NODE_ID_RES: dict[str, re.Pattern[str]] = {
    "decision": re.compile(r"^dec:[a-z][a-z0-9_]{0,63}$"),
    "chance": re.compile(r"^chn:[a-z][a-z0-9_]{0,63}$"),
    "outcome": re.compile(r"^out:[a-z][a-z0-9_]{0,63}$"),
}
_BRANCH_ID_RE = re.compile(r"^br:[a-z][a-z0-9_]{0,63}$")
_PROB_TOL = 1e-9


def _require_mapping(value: object, label: str, expected_keys: frozenset[str]) -> JsonObject:
    obj = require_object(value, context=label)
    if frozenset(obj.keys()) != expected_keys:
        missing = sorted(expected_keys - set(obj.keys()))
        extra = sorted(set(obj.keys()) - expected_keys)
        raise ValueError(f"{label} keys mismatch (missing={missing}, extra={extra})")
    return obj


def _require_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value.strip()


def _require_text_list(value: object, label: str, *, allow_empty: bool = True) -> list[str]:
    if not is_array(value):
        raise ValueError(f"{label} must be a list of strings")
    items = [_require_text(item, f"{label}[]") for item in value]
    if not allow_empty and not items:
        raise ValueError(f"{label} must be a non-empty list")
    return items


def _require_optional_finite_float(value: object, label: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite number or null")
    num = float(value)
    if not math.isfinite(num):
        raise ValueError(f"{label} must be a finite number or null")
    return num


def _require_optional_probability(value: object, label: str) -> float | None:
    num = _require_optional_finite_float(value, label)
    if num is not None and not (0.0 <= num <= 1.0):
        raise ValueError(f"{label} must be within [0.0, 1.0]")
    return num


def _escape_md(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _escape_mermaid_label(text: str) -> str:
    return text.replace('"', "'").replace("\n", " ")


def _validate_node(raw: object, expected_utility_unit: str) -> JsonObject:
    obj = _require_mapping(raw, "node", _NODE_KEYS)
    node_id = _require_text(obj["node_id"], "node.node_id")
    label = _require_text(obj["label"], "node.label")
    kind = _require_text(obj["kind"], "node.kind")
    if kind not in VALID_NODE_KINDS:
        raise ValueError(f"node.kind must be one of {sorted(VALID_NODE_KINDS)}")
    if not _NODE_ID_RES[kind].match(node_id):
        raise ValueError(f"node.node_id {node_id!r} must match prefix for kind {kind!r}")

    utility = _require_optional_finite_float(obj["utility"], "node.utility")
    raw_unit = obj["utility_unit"]
    if kind != "outcome":
        if utility is not None:
            raise ValueError(f"non-outcome node {node_id!r} cannot carry utility")
        if raw_unit is not None:
            raise ValueError(f"non-outcome node {node_id!r} cannot carry utility_unit")
        utility_unit: str | None = None
    else:
        utility_unit = _require_text(raw_unit, "node.utility_unit")
        if utility_unit != expected_utility_unit:
            raise ValueError(
                f"node.utility_unit {utility_unit!r} must match utility_unit "
                f"{expected_utility_unit!r}"
            )

    source_refs = sorted(
        set(_require_text_list(obj["source_refs"], "node.source_refs", allow_empty=False))
    )
    return {
        "node_id": node_id,
        "label": label,
        "kind": kind,
        "utility": utility,
        "utility_unit": utility_unit,
        "source_refs": source_refs,
    }


def _validate_branch(raw: object, node_kinds: dict[str, str]) -> JsonObject:
    obj = _require_mapping(raw, "branch", _BRANCH_KEYS)
    branch_id = _require_text(obj["branch_id"], "branch.branch_id")
    if not _BRANCH_ID_RE.match(branch_id):
        raise ValueError("branch.branch_id must match 'br:<slug>'")
    label = _require_text(obj["label"], "branch.label")
    from_id = _require_text(obj["from_node"], "branch.from_node")
    to_id = _require_text(obj["to_node"], "branch.to_node")
    if from_id == to_id:
        raise ValueError(f"branch {branch_id!r} cannot be a self-loop on {from_id!r}")
    if from_id not in node_kinds:
        raise ValueError(f"branch.from_node {from_id!r} references unknown node")
    if to_id not in node_kinds:
        raise ValueError(f"branch.to_node {to_id!r} references unknown node")

    from_kind = node_kinds[from_id]
    if from_kind == "outcome":
        raise ValueError(f"branch {branch_id!r} cannot originate from outcome node {from_id!r}")

    probability = _require_optional_probability(obj["probability"], "branch.probability")
    if from_kind == "decision" and probability is not None:
        raise ValueError(f"branch {branch_id!r} leaving decision node cannot carry probability")

    source_refs = sorted(
        set(_require_text_list(obj["source_refs"], "branch.source_refs", allow_empty=False))
    )
    return {
        "branch_id": branch_id,
        "label": label,
        "from_node": from_id,
        "to_node": to_id,
        "probability": probability,
        "source_refs": source_refs,
    }


def _validate_tree_topology(
    node_kinds: dict[str, str],
    branches: list[JsonObject],
) -> tuple[str, dict[str, list[JsonObject]]]:
    in_degree: dict[str, int] = dict.fromkeys(node_kinds, 0)
    outgoing: dict[str, list[JsonObject]] = {nid: [] for nid in node_kinds}
    for branch in branches:
        src = str(branch["from_node"])
        dst = str(branch["to_node"])
        in_degree[dst] += 1
        outgoing[src].append(branch)

    roots = sorted(nid for nid, deg in in_degree.items() if deg == 0)
    if len(roots) != 1:
        raise ValueError(f"decision tree must have exactly one root (found {len(roots)}: {roots})")
    root_id = roots[0]

    for nid in sorted(node_kinds):
        if nid != root_id and in_degree[nid] != 1:
            raise ValueError(
                f"non-root node {nid!r} must have in-degree 1 (found {in_degree[nid]})"
            )
        if node_kinds[nid] != "outcome" and not outgoing[nid]:
            raise ValueError(
                f"{node_kinds[nid]} node {nid!r} must have at least one outgoing branch"
            )

    visited: set[str] = set()
    stack: list[str] = [root_id]
    while stack:
        current = stack.pop()
        if current in visited:
            raise ValueError(f"cycle detected at node {current!r}")
        visited.add(current)
        for branch in outgoing[current]:
            stack.append(str(branch["to_node"]))
    if len(visited) != len(node_kinds):
        unreachable = sorted(set(node_kinds) - visited)
        raise ValueError(f"unreachable nodes detected (possible disconnected cycle): {unreachable}")

    return root_id, outgoing


def _check_chance_probabilities(
    nodes: list[JsonObject],
    outgoing: dict[str, list[JsonObject]],
    probability_sum_mode: str,
) -> tuple[list[str], list[str]]:
    checked: list[str] = []
    incomplete: list[str] = []
    for node in nodes:
        if node["kind"] != "chance":
            continue
        nid = str(node["node_id"])
        probs = [br["probability"] for br in outgoing[nid]]
        if any(p is None for p in probs):
            if probability_sum_mode == "strict_sum_to_one":
                raise ValueError(
                    f"chance node {nid!r} has unknown branch probability under strict_sum_to_one"
                )
            incomplete.append(nid)
            continue
        total = sum(p for p in probs if isinstance(p, float))
        if abs(total - 1.0) > _PROB_TOL:
            raise ValueError(f"chance node {nid!r} branch probabilities must sum to 1.0 ({total})")
        checked.append(nid)
    return checked, incomplete


def _render_mermaid(nodes: list[JsonObject], branches: list[JsonObject]) -> str:
    node_ids: dict[str, str] = {}
    lines = ["flowchart LR"]
    for idx, node in enumerate(nodes):
        nid = str(node["node_id"])
        short_id = f"n{idx}"
        node_ids[nid] = short_id
        label = _escape_mermaid_label(str(node["label"]))
        kind = str(node["kind"])
        if kind == "decision":
            lines.append(f'    {short_id}["{label}"]')
        elif kind == "chance":
            lines.append(f'    {short_id}(("{label}"))')
        else:
            util = node["utility"]
            util_text = "unknown" if util is None else f"{util:g} {node['utility_unit']}"
            lines.append(f'    {short_id}(["{label}: {util_text}"])')
    for branch in branches:
        src = node_ids[str(branch["from_node"])]
        dst = node_ids[str(branch["to_node"])]
        label = _escape_mermaid_label(str(branch["label"]))
        prob = branch["probability"]
        if prob is None and str(branch["from_node"]).startswith("chn:"):
            edge_text = f"{label} (p=unknown)"
        elif prob is None:
            edge_text = label
        else:
            edge_text = f"{label} (p={prob:g})"
        lines.append(f'    {src} -->|"{edge_text}"| {dst}')
    return "\n".join(lines)


def _render_markdown_table(nodes: list[JsonObject], branches: list[JsonObject]) -> str:
    lines = [
        "| Node ID | Label | Kind | Utility | Unit | Source refs |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for node in nodes:
        util = node["utility"]
        util_text = (
            "—" if node["kind"] != "outcome" else ("unknown" if util is None else f"{util:g}")
        )
        unit_text = "—" if node["utility_unit"] is None else _escape_md(str(node["utility_unit"]))
        raw_refs = node["source_refs"]
        refs_text = ", ".join(_escape_md(str(r)) for r in raw_refs) if is_array(raw_refs) else "—"
        lines.append(
            f"| {_escape_md(str(node['node_id']))} "
            f"| {_escape_md(str(node['label']))} "
            f"| {_escape_md(str(node['kind']))} "
            f"| {util_text} "
            f"| {unit_text} "
            f"| {refs_text} |"
        )
    lines.extend(
        [
            "",
            "| Branch ID | Label | From | To | Probability | Source refs |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for branch in branches:
        prob = branch["probability"]
        if prob is None and str(branch["from_node"]).startswith("chn:"):
            prob_text = "unknown"
        elif prob is None:
            prob_text = "—"
        else:
            prob_text = f"{prob:g}"
        raw_refs = branch["source_refs"]
        refs_text = ", ".join(_escape_md(str(r)) for r in raw_refs) if is_array(raw_refs) else "—"
        lines.append(
            f"| {_escape_md(str(branch['branch_id']))} "
            f"| {_escape_md(str(branch['label']))} "
            f"| {_escape_md(str(branch['from_node']))} "
            f"| {_escape_md(str(branch['to_node']))} "
            f"| {prob_text} "
            f"| {refs_text} |"
        )
    return "\n".join(lines)


def evaluate_decision_analysis_tree(payload: object) -> JsonObject:
    """Validate a CM04 decision/chance/outcome tree fixture and return its summary."""
    data = _require_mapping(payload, "payload", _TOP_KEYS)
    if data["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"schema_version must equal {SCHEMA_VERSION!r}")
    fixture_id = _require_text(data["fixture_id"], "fixture_id")
    if not _SAFE_ID_RE.match(fixture_id):
        raise ValueError("fixture_id must match safe identifier pattern")
    if data["model_id"] != MODEL_ID:
        raise ValueError(f"model_id must equal {MODEL_ID!r}")

    probability_sum_mode = _require_text(data["probability_sum_mode"], "probability_sum_mode")
    if probability_sum_mode not in VALID_PROBABILITY_SUM_MODES:
        raise ValueError(
            f"probability_sum_mode must be one of {sorted(VALID_PROBABILITY_SUM_MODES)}"
        )
    utility_unit = _require_text(data["utility_unit"], "utility_unit")

    raw_nodes = data["nodes"]
    if not is_array(raw_nodes) or not raw_nodes:
        raise ValueError("nodes must be a non-empty list")

    nodes: list[JsonObject] = []
    node_kinds: dict[str, str] = {}
    for raw_node in raw_nodes:
        item = _validate_node(raw_node, utility_unit)
        nid = str(item["node_id"])
        if nid in node_kinds:
            raise ValueError(f"duplicate node_id {nid!r}")
        node_kinds[nid] = str(item["kind"])
        nodes.append(item)
    nodes.sort(key=lambda n: str(n["node_id"]))

    raw_branches = data["branches"]
    if not is_array(raw_branches):
        raise ValueError("branches must be a list")

    branches: list[JsonObject] = []
    seen_branches: set[str] = set()
    for raw_branch in raw_branches:
        item = _validate_branch(raw_branch, node_kinds)
        bid = str(item["branch_id"])
        if bid in seen_branches:
            raise ValueError(f"duplicate branch_id {bid!r}")
        seen_branches.add(bid)
        branches.append(item)
    branches.sort(key=lambda b: str(b["branch_id"]))

    root_node_id, outgoing = _validate_tree_topology(node_kinds, branches)
    checked_chance_ids, incomplete_chance_ids = _check_chance_probabilities(
        nodes, outgoing, probability_sum_mode
    )

    limitations = sorted(set(_require_text_list(data["limitations"], "limitations")))

    unknown_probability_count = sum(
        1
        for branch in branches
        if branch["probability"] is None and node_kinds[str(branch["from_node"])] == "chance"
    )
    unknown_utility_count = sum(
        1 for node in nodes if node["kind"] == "outcome" and node["utility"] is None
    )

    result: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": fixture_id,
        "model_id": MODEL_ID,
        "probability_sum_mode": probability_sum_mode,
        "utility_unit": utility_unit,
        "root_node_id": root_node_id,
        "node_count": len(nodes),
        "branch_count": len(branches),
        "decision_count": sum(1 for n in nodes if n["kind"] == "decision"),
        "chance_count": sum(1 for n in nodes if n["kind"] == "chance"),
        "outcome_count": sum(1 for n in nodes if n["kind"] == "outcome"),
        "unknown_probability_count": unknown_probability_count,
        "unknown_utility_count": unknown_utility_count,
        "defaulted_to_zero_count": 0,
        "checked_chance_node_ids": checked_chance_ids,
        "incomplete_chance_node_ids": incomplete_chance_ids,
        "nodes": nodes,
        "branches": branches,
        "mermaid_source": _render_mermaid(nodes, branches),
        "markdown_table": _render_markdown_table(nodes, branches),
        "limitations": limitations,
        "new_renderer_added": False,
        "expected_value_computed": False,
        "optimal_strategy_selected": False,
        "clinical_qualification": "none",
    }
    result["result_fingerprint"] = fingerprint(result)
    return result
