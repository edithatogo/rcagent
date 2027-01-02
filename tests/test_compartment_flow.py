"""Tests for the bounded CM11 compartment/stock-flow profile validator."""

from __future__ import annotations

import copy
import math

import pytest

from tools.compartment_flow import (
    MODEL_ID,
    SCHEMA_VERSION,
    evaluate_compartment_flow,
)
from tools.json_shapes import is_array, is_object


def _rows(payload: dict[str, object], key: str) -> list[object]:
    raw = payload[key]
    assert isinstance(raw, list)
    return raw


def _entry(payload: dict[str, object], key: str, index: int) -> dict[str, object]:
    item = _rows(payload, key)[index]
    assert is_object(item)
    return item


def _closed_sir_fixture() -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": "synthetic-sir-01",
        "model_id": MODEL_ID,
        "time_unit": "day",
        "quantity_unit": "persons",
        "conservation_assumption": "closed_conserved",
        "compartments": [
            {
                "compartment_id": "comp:susceptible",
                "label": "Susceptible",
                "kind": "stock",
                "quantity": 990,
                "unit": "persons",
                "source_refs": ["src:synth-1"],
            },
            {
                "compartment_id": "comp:infected",
                "label": "Infected",
                "kind": "stock",
                "quantity": 10,
                "unit": "persons",
                "source_refs": ["src:synth-1"],
            },
            {
                "compartment_id": "comp:recovered",
                "label": "Recovered",
                "kind": "stock",
                "quantity": 0,
                "unit": "persons",
                "source_refs": ["src:synth-1"],
            },
        ],
        "flows": [
            {
                "flow_id": "flow:infection",
                "label": "Infection",
                "from_compartment": "comp:susceptible",
                "to_compartment": "comp:infected",
                "rate": 2.5,
                "rate_unit": "persons/day",
                "source_refs": ["src:synth-2"],
            },
            {
                "flow_id": "flow:recovery",
                "label": "Recovery",
                "from_compartment": "comp:infected",
                "to_compartment": "comp:recovered",
                "rate": 1.0,
                "rate_unit": "persons/day",
                "source_refs": ["src:synth-2"],
            },
        ],
        "limitations": ["Synthetic stock-flow fixture; no ODE simulation executed."],
    }


def test_valid_closed_conserved_summary_and_mermaid() -> None:
    payload = _closed_sir_fixture()
    original = copy.deepcopy(payload)

    result = evaluate_compartment_flow(payload)

    assert payload == original
    assert result["schema_version"] == SCHEMA_VERSION
    assert result["model_id"] == MODEL_ID
    assert result["fixture_id"] == "synthetic-sir-01"
    assert result["conservation_assumption"] == "closed_conserved"
    assert result["compartment_count"] == 3
    assert result["flow_count"] == 2
    assert result["total_stock_quantity"] == pytest.approx(1000.0)
    assert result["unknown_quantity_count"] == 0
    assert result["unknown_rate_count"] == 0
    assert result["defaulted_to_zero_count"] == 0
    assert result["conservation_checked"] is True
    assert result["conservation_residual"] == pytest.approx(0.0)
    assert result["net_rates"] == {
        "comp:infected": pytest.approx(1.5),
        "comp:recovered": pytest.approx(1.0),
        "comp:susceptible": pytest.approx(-2.5),
    }
    assert result["new_renderer_added"] is False
    assert result["simulation_executed"] is False
    assert result["clinical_qualification"] == "none"
    mermaid = str(result["mermaid_source"])
    assert mermaid.startswith("flowchart LR\n")
    assert "Infection (2.5 persons/day)" in mermaid
    assert "Recovered" in mermaid
    markdown = str(result["markdown_table"])
    assert (
        "| Compartment ID | Label | Kind | Quantity | Unit | Net rate | Source refs |" in markdown
    )
    assert "| Flow ID | Label | From | To | Rate | Rate unit | Source refs |" in markdown
    assert str(result["result_fingerprint"]).startswith("sha256:")


def test_permutation_invariance_and_deduped_limitations() -> None:
    a = _closed_sir_fixture()
    b = _closed_sir_fixture()
    b["compartments"] = list(reversed(_rows(a, "compartments")))
    b["flows"] = list(reversed(_rows(a, "flows")))
    b["limitations"] = [
        "Second note.",
        "Synthetic stock-flow fixture; no ODE simulation executed.",
        "Second note.",
    ]
    a["limitations"] = [
        "Synthetic stock-flow fixture; no ODE simulation executed.",
        "Second note.",
    ]

    ra = evaluate_compartment_flow(a)
    rb = evaluate_compartment_flow(b)
    assert ra["result_fingerprint"] == rb["result_fingerprint"]
    assert ra["mermaid_source"] == rb["mermaid_source"]
    assert ra["markdown_table"] == rb["markdown_table"]


def test_open_system_with_source_sink_and_unknowns_not_defaulted() -> None:
    payload: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": "synthetic-open-pk",
        "model_id": MODEL_ID,
        "time_unit": "hour",
        "quantity_unit": "mg",
        "conservation_assumption": "open_with_sources_sinks",
        "compartments": [
            {
                "compartment_id": "comp:dose_source",
                "label": "Infusion",
                "kind": "source",
                "quantity": None,
                "unit": "mg",
                "source_refs": ["src:pk-1"],
            },
            {
                "compartment_id": "comp:central",
                "label": "Central",
                "kind": "stock",
                "quantity": None,
                "unit": "mg",
                "source_refs": ["src:pk-1"],
            },
            {
                "compartment_id": "comp:clearance",
                "label": "Clearance",
                "kind": "sink",
                "quantity": None,
                "unit": "mg",
                "source_refs": ["src:pk-1"],
            },
        ],
        "flows": [
            {
                "flow_id": "flow:infuse",
                "label": "Infuse",
                "from_compartment": "comp:dose_source",
                "to_compartment": "comp:central",
                "rate": 50,
                "rate_unit": "mg/hour",
                "source_refs": ["src:pk-2"],
            },
            {
                "flow_id": "flow:elim",
                "label": "Eliminate",
                "from_compartment": "comp:central",
                "to_compartment": "comp:clearance",
                "rate": None,
                "rate_unit": "mg/hour",
                "source_refs": ["src:pk-2"],
            },
        ],
        "limitations": ["Missing initial central amount and elimination rate."],
    }

    result = evaluate_compartment_flow(payload)
    assert result["total_stock_quantity"] is None
    assert result["unknown_quantity_count"] == 3
    assert result["unknown_rate_count"] == 1
    assert result["defaulted_to_zero_count"] == 0
    assert result["conservation_checked"] is False
    assert result["conservation_residual"] is None
    assert result["net_rates"] == {
        "comp:central": None,
        "comp:clearance": None,
        "comp:dose_source": pytest.approx(-50.0),
    }
    assert "unknown" in str(result["mermaid_source"])


def test_closed_conserved_rejects_source_and_sink() -> None:
    payload = _closed_sir_fixture()
    raw_comps = payload["compartments"]
    assert is_array(raw_comps)
    compartments: list[object] = list(raw_comps)
    compartments.append(
        {
            "compartment_id": "comp:external_in",
            "label": "External",
            "kind": "source",
            "quantity": None,
            "unit": "persons",
            "source_refs": ["src:synth-3"],
        }
    )
    payload["compartments"] = compartments
    with pytest.raises(ValueError, match="closed_conserved"):
        evaluate_compartment_flow(payload)


def test_rejects_unit_mismatches_and_bad_numbers() -> None:
    bad_comp_unit = _closed_sir_fixture()
    _entry(bad_comp_unit, "compartments", 0)["unit"] = "kg"
    with pytest.raises(ValueError, match="quantity_unit"):
        evaluate_compartment_flow(bad_comp_unit)

    bad_flow_unit = _closed_sir_fixture()
    _entry(bad_flow_unit, "flows", 0)["rate_unit"] = "persons/hour"
    with pytest.raises(ValueError, match="rate_unit"):
        evaluate_compartment_flow(bad_flow_unit)

    neg_qty = _closed_sir_fixture()
    _entry(neg_qty, "compartments", 0)["quantity"] = -1
    with pytest.raises(ValueError, match="non-negative"):
        evaluate_compartment_flow(neg_qty)

    bool_qty = _closed_sir_fixture()
    _entry(bool_qty, "compartments", 0)["quantity"] = True
    with pytest.raises(ValueError, match="finite"):
        evaluate_compartment_flow(bool_qty)

    nan_rate = _closed_sir_fixture()
    _entry(nan_rate, "flows", 0)["rate"] = math.nan
    with pytest.raises(ValueError, match="finite"):
        evaluate_compartment_flow(nan_rate)


def test_rejects_invalid_topology_and_duplicates() -> None:
    self_loop = _closed_sir_fixture()
    _entry(self_loop, "flows", 0)["to_compartment"] = "comp:susceptible"
    with pytest.raises(ValueError, match="self-loop"):
        evaluate_compartment_flow(self_loop)

    missing_endpoint = _closed_sir_fixture()
    _entry(missing_endpoint, "flows", 0)["to_compartment"] = "comp:unknown"
    with pytest.raises(ValueError, match="unknown"):
        evaluate_compartment_flow(missing_endpoint)

    dup_comp = _closed_sir_fixture()
    dup_comps = _rows(dup_comp, "compartments")
    dup_comps.append(copy.deepcopy(dup_comps[0]))
    with pytest.raises(ValueError, match="duplicate compartment_id"):
        evaluate_compartment_flow(dup_comp)

    dup_flow = _closed_sir_fixture()
    dup_flows = _rows(dup_flow, "flows")
    dup_flows.append(copy.deepcopy(dup_flows[0]))
    with pytest.raises(ValueError, match="duplicate flow_id"):
        evaluate_compartment_flow(dup_flow)

    bad_source_to: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": "bad-source",
        "model_id": MODEL_ID,
        "time_unit": "hour",
        "quantity_unit": "mL",
        "conservation_assumption": "open_with_sources_sinks",
        "compartments": [
            {
                "compartment_id": "comp:a",
                "label": "A",
                "kind": "stock",
                "quantity": 10,
                "unit": "mL",
                "source_refs": ["s1"],
            },
            {
                "compartment_id": "comp:src",
                "label": "Source",
                "kind": "source",
                "quantity": None,
                "unit": "mL",
                "source_refs": ["s1"],
            },
        ],
        "flows": [
            {
                "flow_id": "flow:bad",
                "label": "Bad",
                "from_compartment": "comp:a",
                "to_compartment": "comp:src",
                "rate": 1,
                "rate_unit": "mL/hour",
                "source_refs": ["s1"],
            }
        ],
        "limitations": [],
    }
    with pytest.raises(ValueError, match="source"):
        evaluate_compartment_flow(bad_source_to)

    bad_sink_from = copy.deepcopy(bad_source_to)
    _entry(bad_sink_from, "compartments", 1)["kind"] = "sink"
    _entry(bad_sink_from, "flows", 0)["from_compartment"] = "comp:src"
    _entry(bad_sink_from, "flows", 0)["to_compartment"] = "comp:a"
    with pytest.raises(ValueError, match="sink"):
        evaluate_compartment_flow(bad_sink_from)


@pytest.mark.parametrize(
    "bad_key",
    [
        "ode_solution",
        "simulation_output",
        "calibrated_fit",
        "parameter_inference",
        "clinical_recommendation",
    ],
)
def test_rejects_out_of_scope_keys(bad_key: str) -> None:
    payload = _closed_sir_fixture()
    payload[bad_key] = "forbidden"
    with pytest.raises(ValueError, match="keys"):
        evaluate_compartment_flow(payload)


def test_rejects_header_and_identifier_errors() -> None:
    bad_schema = _closed_sir_fixture()
    bad_schema["schema_version"] = "wrong"
    with pytest.raises(ValueError, match="schema_version"):
        evaluate_compartment_flow(bad_schema)

    bad_model = _closed_sir_fixture()
    bad_model["model_id"] = "wrong"
    with pytest.raises(ValueError, match="model_id"):
        evaluate_compartment_flow(bad_model)

    bad_fixture = _closed_sir_fixture()
    bad_fixture["fixture_id"] = "bad id!"
    with pytest.raises(ValueError, match="fixture_id"):
        evaluate_compartment_flow(bad_fixture)

    bad_comp_id = _closed_sir_fixture()
    _entry(bad_comp_id, "compartments", 0)["compartment_id"] = "susceptible"
    with pytest.raises(ValueError, match="comp:"):
        evaluate_compartment_flow(bad_comp_id)

    bad_flow_id = _closed_sir_fixture()
    _entry(bad_flow_id, "flows", 0)["flow_id"] = "infection"
    with pytest.raises(ValueError, match="flow:"):
        evaluate_compartment_flow(bad_flow_id)

    bad_assumption = _closed_sir_fixture()
    bad_assumption["conservation_assumption"] = "magic"
    with pytest.raises(ValueError, match="conservation_assumption"):
        evaluate_compartment_flow(bad_assumption)

    empty_comps = _closed_sir_fixture()
    empty_comps["compartments"] = []
    with pytest.raises(ValueError, match="non-empty"):
        evaluate_compartment_flow(empty_comps)

    bad_flows_type = _closed_sir_fixture()
    bad_flows_type["flows"] = "not-a-list"
    with pytest.raises(ValueError, match="list"):
        evaluate_compartment_flow(bad_flows_type)

    empty_refs = _closed_sir_fixture()
    _entry(empty_refs, "compartments", 0)["source_refs"] = []
    with pytest.raises(ValueError, match="source_refs"):
        evaluate_compartment_flow(empty_refs)
