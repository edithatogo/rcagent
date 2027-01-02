"""Bounded compartment/stock-flow profile validator (Track 18 CM11).

Validates a deterministic native-profile compartment/stock-flow model using
namespaced identifiers (``comp:<slug>``, ``flow:<slug>``), explicit units,
conservation assumptions, and non-defaulted unknown quantities/rates.

ODE integration, simulation outputs, parameter fitting, and clinical
recommendations are intentionally out of scope.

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

SCHEMA_VERSION = "cm11-compartment-flow-1"
MODEL_ID = "compartment-flow-v1"

VALID_COMPARTMENT_KINDS: frozenset[str] = frozenset({"stock", "source", "sink"})
VALID_CONSERVATION_ASSUMPTIONS: frozenset[str] = frozenset(
    {"closed_conserved", "open_with_sources_sinks", "non_conservative"}
)

_TOP_KEYS: frozenset[str] = frozenset(
    {
        "schema_version",
        "fixture_id",
        "model_id",
        "time_unit",
        "quantity_unit",
        "conservation_assumption",
        "compartments",
        "flows",
        "limitations",
    }
)
_COMPARTMENT_KEYS: frozenset[str] = frozenset(
    {"compartment_id", "label", "kind", "quantity", "unit", "source_refs"}
)
_FLOW_KEYS: frozenset[str] = frozenset(
    {
        "flow_id",
        "label",
        "from_compartment",
        "to_compartment",
        "rate",
        "rate_unit",
        "source_refs",
    }
)

_SAFE_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
_COMP_ID_RE = re.compile(r"^comp:[a-z][a-z0-9_]{0,63}$")
_FLOW_ID_RE = re.compile(r"^flow:[a-z][a-z0-9_]{0,63}$")
_CONSERVATION_TOL = 1e-9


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


def _require_optional_nonneg_float(value: object, label: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite non-negative number or null")
    num = float(value)
    if not math.isfinite(num):
        raise ValueError(f"{label} must be a finite non-negative number or null")
    if num < 0.0:
        raise ValueError(f"{label} must be non-negative")
    return num


def _escape_md(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _escape_mermaid_label(text: str) -> str:
    return text.replace('"', "'").replace("\n", " ")


def _validate_compartment(raw: object, quantity_unit: str) -> JsonObject:
    obj = _require_mapping(raw, "compartment", _COMPARTMENT_KEYS)
    comp_id = _require_text(obj["compartment_id"], "compartment.compartment_id")
    if not _COMP_ID_RE.match(comp_id):
        raise ValueError("compartment.compartment_id must match 'comp:<slug>'")
    label = _require_text(obj["label"], "compartment.label")
    kind = _require_text(obj["kind"], "compartment.kind")
    if kind not in VALID_COMPARTMENT_KINDS:
        raise ValueError(f"compartment.kind must be one of {sorted(VALID_COMPARTMENT_KINDS)}")
    quantity = _require_optional_nonneg_float(obj["quantity"], "compartment.quantity")
    unit = _require_text(obj["unit"], "compartment.unit")
    if unit != quantity_unit:
        raise ValueError(f"compartment.unit {unit!r} must match quantity_unit {quantity_unit!r}")
    source_refs = sorted(
        set(_require_text_list(obj["source_refs"], "compartment.source_refs", allow_empty=False))
    )
    return {
        "compartment_id": comp_id,
        "label": label,
        "kind": kind,
        "quantity": quantity,
        "unit": unit,
        "source_refs": source_refs,
    }


def _validate_flow(
    raw: object,
    comp_kinds: dict[str, str],
    expected_rate_unit: str,
) -> JsonObject:
    obj = _require_mapping(raw, "flow", _FLOW_KEYS)
    flow_id = _require_text(obj["flow_id"], "flow.flow_id")
    if not _FLOW_ID_RE.match(flow_id):
        raise ValueError("flow.flow_id must match 'flow:<slug>'")
    label = _require_text(obj["label"], "flow.label")
    from_id = _require_text(obj["from_compartment"], "flow.from_compartment")
    to_id = _require_text(obj["to_compartment"], "flow.to_compartment")
    if from_id == to_id:
        raise ValueError(f"flow {flow_id!r} cannot be a self-loop on {from_id!r}")
    if from_id not in comp_kinds:
        raise ValueError(f"flow.from_compartment {from_id!r} references unknown compartment")
    if to_id not in comp_kinds:
        raise ValueError(f"flow.to_compartment {to_id!r} references unknown compartment")
    if comp_kinds[from_id] == "sink":
        raise ValueError(f"flow {flow_id!r} cannot originate from sink compartment {from_id!r}")
    if comp_kinds[to_id] == "source":
        raise ValueError(f"flow {flow_id!r} cannot terminate at source compartment {to_id!r}")
    rate = _require_optional_nonneg_float(obj["rate"], "flow.rate")
    rate_unit = _require_text(obj["rate_unit"], "flow.rate_unit")
    if rate_unit != expected_rate_unit:
        raise ValueError(
            f"flow.rate_unit {rate_unit!r} must match expected rate_unit {expected_rate_unit!r}"
        )
    source_refs = sorted(
        set(_require_text_list(obj["source_refs"], "flow.source_refs", allow_empty=False))
    )
    return {
        "flow_id": flow_id,
        "label": label,
        "from_compartment": from_id,
        "to_compartment": to_id,
        "rate": rate,
        "rate_unit": rate_unit,
        "source_refs": source_refs,
    }


def _compute_net_rates(
    compartments: list[JsonObject],
    flows: list[JsonObject],
) -> dict[str, float | None]:
    totals: dict[str, float] = {str(c["compartment_id"]): 0.0 for c in compartments}
    has_unknown: dict[str, bool] = {str(c["compartment_id"]): False for c in compartments}
    for flow in flows:
        from_id = str(flow["from_compartment"])
        to_id = str(flow["to_compartment"])
        rate = flow["rate"]
        if rate is None:
            has_unknown[from_id] = True
            has_unknown[to_id] = True
        elif isinstance(rate, float):
            totals[from_id] -= rate
            totals[to_id] += rate
    return {cid: (None if has_unknown[cid] else totals[cid]) for cid in sorted(totals.keys())}


def _render_mermaid(compartments: list[JsonObject], flows: list[JsonObject]) -> str:
    node_ids: dict[str, str] = {}
    lines = ["flowchart LR"]
    for idx, comp in enumerate(compartments):
        cid = str(comp["compartment_id"])
        nid = f"c{idx}"
        node_ids[cid] = nid
        label = _escape_mermaid_label(str(comp["label"]))
        qty = comp["quantity"]
        qty_text = "unknown" if qty is None else f"{qty:g} {comp['unit']}"
        kind = str(comp["kind"])
        if kind == "source":
            lines.append(f'    {nid}(["{label}: {qty_text}"])')
        elif kind == "sink":
            lines.append(f'    {nid}[["{label}: {qty_text}"]]')
        else:
            lines.append(f'    {nid}["{label}: {qty_text}"]')
    for flow in flows:
        src = node_ids[str(flow["from_compartment"])]
        dst = node_ids[str(flow["to_compartment"])]
        label = _escape_mermaid_label(str(flow["label"]))
        rate = flow["rate"]
        rate_text = "unknown" if rate is None else f"{rate:g} {flow['rate_unit']}"
        lines.append(f'    {src} -->|"{label} ({rate_text})"| {dst}')
    return "\n".join(lines)


def _render_markdown_table(
    compartments: list[JsonObject],
    flows: list[JsonObject],
    net_rates: dict[str, float | None],
) -> str:
    lines = [
        "| Compartment ID | Label | Kind | Quantity | Unit | Net rate | Source refs |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for comp in compartments:
        cid = str(comp["compartment_id"])
        qty = comp["quantity"]
        qty_text = "unknown" if qty is None else f"{qty:g}"
        net = net_rates[cid]
        net_text = "unknown" if net is None else f"{net:g}"
        raw_refs = comp["source_refs"]
        refs_text = ", ".join(_escape_md(str(r)) for r in raw_refs) if is_array(raw_refs) else "—"
        lines.append(
            f"| {_escape_md(cid)} "
            f"| {_escape_md(str(comp['label']))} "
            f"| {_escape_md(str(comp['kind']))} "
            f"| {qty_text} "
            f"| {_escape_md(str(comp['unit']))} "
            f"| {net_text} "
            f"| {refs_text} |"
        )
    lines.extend(
        [
            "",
            "| Flow ID | Label | From | To | Rate | Rate unit | Source refs |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for flow in flows:
        rate = flow["rate"]
        rate_text = "unknown" if rate is None else f"{rate:g}"
        raw_refs = flow["source_refs"]
        refs_text = ", ".join(_escape_md(str(r)) for r in raw_refs) if is_array(raw_refs) else "—"
        lines.append(
            f"| {_escape_md(str(flow['flow_id']))} "
            f"| {_escape_md(str(flow['label']))} "
            f"| {_escape_md(str(flow['from_compartment']))} "
            f"| {_escape_md(str(flow['to_compartment']))} "
            f"| {rate_text} "
            f"| {_escape_md(str(flow['rate_unit']))} "
            f"| {refs_text} |"
        )
    return "\n".join(lines)


def evaluate_compartment_flow(payload: object) -> JsonObject:
    """Validate a CM11 compartment/stock-flow fixture and return its summary."""
    data = _require_mapping(payload, "payload", _TOP_KEYS)
    if data["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"schema_version must equal {SCHEMA_VERSION!r}")
    fixture_id = _require_text(data["fixture_id"], "fixture_id")
    if not _SAFE_ID_RE.match(fixture_id):
        raise ValueError("fixture_id must match safe identifier pattern")
    if data["model_id"] != MODEL_ID:
        raise ValueError(f"model_id must equal {MODEL_ID!r}")

    time_unit = _require_text(data["time_unit"], "time_unit")
    quantity_unit = _require_text(data["quantity_unit"], "quantity_unit")
    expected_rate_unit = f"{quantity_unit}/{time_unit}"
    conservation_assumption = _require_text(
        data["conservation_assumption"], "conservation_assumption"
    )
    if conservation_assumption not in VALID_CONSERVATION_ASSUMPTIONS:
        raise ValueError(
            f"conservation_assumption must be one of {sorted(VALID_CONSERVATION_ASSUMPTIONS)}"
        )

    raw_compartments = data["compartments"]
    if not is_array(raw_compartments) or not raw_compartments:
        raise ValueError("compartments must be a non-empty list")

    compartments: list[JsonObject] = []
    comp_kinds: dict[str, str] = {}
    for raw_comp in raw_compartments:
        item = _validate_compartment(raw_comp, quantity_unit)
        cid = str(item["compartment_id"])
        if cid in comp_kinds:
            raise ValueError(f"duplicate compartment_id {cid!r}")
        kind = str(item["kind"])
        if conservation_assumption == "closed_conserved" and kind in {"source", "sink"}:
            raise ValueError(f"closed_conserved system cannot contain {kind} compartment {cid!r}")
        comp_kinds[cid] = kind
        compartments.append(item)
    compartments.sort(key=lambda c: str(c["compartment_id"]))

    raw_flows = data["flows"]
    if not is_array(raw_flows):
        raise ValueError("flows must be a list")

    flows: list[JsonObject] = []
    seen_flows: set[str] = set()
    for raw_flow in raw_flows:
        item = _validate_flow(raw_flow, comp_kinds, expected_rate_unit)
        fid = str(item["flow_id"])
        if fid in seen_flows:
            raise ValueError(f"duplicate flow_id {fid!r}")
        seen_flows.add(fid)
        flows.append(item)
    flows.sort(key=lambda f: str(f["flow_id"]))

    limitations = sorted(set(_require_text_list(data["limitations"], "limitations")))

    stock_quantities = [c["quantity"] for c in compartments if c["kind"] == "stock"]
    unknown_quantity_count = sum(1 for c in compartments if c["quantity"] is None)
    unknown_rate_count = sum(1 for f in flows if f["rate"] is None)

    total_stock_quantity: float | None = None
    if stock_quantities and all(isinstance(q, float) for q in stock_quantities):
        total_stock_quantity = sum(q for q in stock_quantities if isinstance(q, float))

    net_rates = _compute_net_rates(compartments, flows)

    conservation_checked = False
    conservation_residual: float | None = None
    if conservation_assumption == "closed_conserved" and unknown_rate_count == 0:
        stock_net_values = [
            net_rates[str(c["compartment_id"])] for c in compartments if c["kind"] == "stock"
        ]
        if all(isinstance(v, float) for v in stock_net_values):
            residual = sum(v for v in stock_net_values if isinstance(v, float))
            conservation_checked = True
            conservation_residual = 0.0 if abs(residual) <= _CONSERVATION_TOL else residual

    result: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": fixture_id,
        "model_id": MODEL_ID,
        "time_unit": time_unit,
        "quantity_unit": quantity_unit,
        "expected_rate_unit": expected_rate_unit,
        "conservation_assumption": conservation_assumption,
        "compartment_count": len(compartments),
        "flow_count": len(flows),
        "total_stock_quantity": total_stock_quantity,
        "unknown_quantity_count": unknown_quantity_count,
        "unknown_rate_count": unknown_rate_count,
        "defaulted_to_zero_count": 0,
        "conservation_checked": conservation_checked,
        "conservation_residual": conservation_residual,
        "net_rates": dict(net_rates),
        "compartments": compartments,
        "flows": flows,
        "mermaid_source": _render_mermaid(compartments, flows),
        "markdown_table": _render_markdown_table(compartments, flows, net_rates),
        "limitations": limitations,
        "new_renderer_added": False,
        "simulation_executed": False,
        "clinical_qualification": "none",
    }
    result["result_fingerprint"] = fingerprint(result)
    return result
