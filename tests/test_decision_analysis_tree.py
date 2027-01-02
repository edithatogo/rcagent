"""Tests for Track 18 CM04 bounded decision/chance/outcome tree validator."""

from __future__ import annotations

import copy
import math

import pytest

from tools.decision_analysis_tree import MODEL_ID, SCHEMA_VERSION, evaluate_decision_analysis_tree
from tools.json_shapes import is_array


def _rows(payload: dict[str, object], key: str) -> list[object]:
    raw = payload[key]
    assert is_array(raw)
    return raw


def _base_tree() -> dict[str, object]:
    """Return a valid synthetic two-option clinical decision tree."""
    return {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": "tx-choice-v1",
        "model_id": MODEL_ID,
        "probability_sum_mode": "strict_sum_to_one",
        "utility_unit": "qaly",
        "nodes": [
            {
                "node_id": "dec:root",
                "label": "Select initial strategy",
                "kind": "decision",
                "utility": None,
                "utility_unit": None,
                "source_refs": ["src:protocol-1"],
            },
            {
                "node_id": "chn:treat_a",
                "label": "Response to Option A",
                "kind": "chance",
                "utility": None,
                "utility_unit": None,
                "source_refs": ["src:trial-a"],
            },
            {
                "node_id": "out:a_improve",
                "label": "Symptom improvement (A)",
                "kind": "outcome",
                "utility": 0.85,
                "utility_unit": "qaly",
                "source_refs": ["src:trial-a"],
            },
            {
                "node_id": "out:a_adverse",
                "label": "Adverse event (A)",
                "kind": "outcome",
                "utility": 0.4,
                "utility_unit": "qaly",
                "source_refs": ["src:trial-a"],
            },
            {
                "node_id": "out:watchful",
                "label": "Watchful waiting baseline",
                "kind": "outcome",
                "utility": 0.65,
                "utility_unit": "qaly",
                "source_refs": ["src:cohort-b"],
            },
        ],
        "branches": [
            {
                "branch_id": "br:choose_a",
                "label": "Offer Option A",
                "from_node": "dec:root",
                "to_node": "chn:treat_a",
                "probability": None,
                "source_refs": ["src:protocol-1"],
            },
            {
                "branch_id": "br:choose_wait",
                "label": "Watchful waiting",
                "from_node": "dec:root",
                "to_node": "out:watchful",
                "probability": None,
                "source_refs": ["src:protocol-1"],
            },
            {
                "branch_id": "br:a_good",
                "label": "Improves",
                "from_node": "chn:treat_a",
                "to_node": "out:a_improve",
                "probability": 0.7,
                "source_refs": ["src:trial-a"],
            },
            {
                "branch_id": "br:a_bad",
                "label": "Adverse event",
                "from_node": "chn:treat_a",
                "to_node": "out:a_adverse",
                "probability": 0.3,
                "source_refs": ["src:trial-a"],
            },
        ],
        "limitations": ["Synthetic contract fixture; numerical rollback belongs to Track 17."],
    }


def test_valid_strict_decision_tree_summary_mermaid_and_table() -> None:
    result = evaluate_decision_analysis_tree(_base_tree())

    assert result["schema_version"] == SCHEMA_VERSION
    assert result["model_id"] == MODEL_ID
    assert result["root_node_id"] == "dec:root"
    assert result["node_count"] == 5
    assert result["branch_count"] == 4
    assert result["decision_count"] == 1
    assert result["chance_count"] == 1
    assert result["outcome_count"] == 3
    assert result["unknown_probability_count"] == 0
    assert result["unknown_utility_count"] == 0
    assert result["defaulted_to_zero_count"] == 0
    assert result["checked_chance_node_ids"] == ["chn:treat_a"]
    assert result["incomplete_chance_node_ids"] == []
    assert result["new_renderer_added"] is False
    assert result["expected_value_computed"] is False
    assert result["optimal_strategy_selected"] is False
    assert result["clinical_qualification"] == "none"

    mermaid = str(result["mermaid_source"])
    assert mermaid.startswith("flowchart LR\n")
    assert "Select initial strategy" in mermaid
    assert "p=0.7" in mermaid
    assert "p=0.3" in mermaid

    table = str(result["markdown_table"])
    assert "| Node ID | Label | Kind | Utility | Unit | Source refs |" in table
    assert "| Branch ID | Label | From | To | Probability | Source refs |" in table
    assert "dec:root" in table
    assert "out:a_improve" in table


def test_permutation_invariance_and_non_mutation() -> None:
    original = _base_tree()
    snapshot = copy.deepcopy(original)
    reordered = copy.deepcopy(original)
    nodes = reordered["nodes"]
    branches = reordered["branches"]
    assert isinstance(nodes, list)
    assert isinstance(branches, list)
    nodes.reverse()
    branches.reverse()

    res_a = evaluate_decision_analysis_tree(original)
    res_b = evaluate_decision_analysis_tree(reordered)

    assert original == snapshot
    assert res_a["result_fingerprint"] == res_b["result_fingerprint"]
    assert res_a["mermaid_source"] == res_b["mermaid_source"]
    assert res_a["markdown_table"] == res_b["markdown_table"]


def test_incomplete_explicit_preserves_unknown_probability_and_utility() -> None:
    payload = _base_tree()
    payload["probability_sum_mode"] = "incomplete_explicit"
    branches = payload["branches"]
    nodes = payload["nodes"]
    assert isinstance(branches, list)
    assert isinstance(nodes, list)
    branches[2]["probability"] = None
    nodes[3]["utility"] = None

    result = evaluate_decision_analysis_tree(payload)

    assert result["unknown_probability_count"] == 1
    assert result["unknown_utility_count"] == 1
    assert result["defaulted_to_zero_count"] == 0
    assert result["checked_chance_node_ids"] == []
    assert result["incomplete_chance_node_ids"] == ["chn:treat_a"]
    assert "unknown" in str(result["mermaid_source"])
    assert "unknown" in str(result["markdown_table"])


def test_strict_mode_rejects_unknown_chance_probability() -> None:
    payload = _base_tree()
    branches = payload["branches"]
    assert isinstance(branches, list)
    branches[2]["probability"] = None

    with pytest.raises(ValueError, match="strict_sum_to_one"):
        evaluate_decision_analysis_tree(payload)


def test_rejects_chance_probabilities_not_summing_to_one() -> None:
    payload = _base_tree()
    branches = payload["branches"]
    assert isinstance(branches, list)
    branches[2]["probability"] = 0.6

    with pytest.raises(ValueError, match=r"sum to 1\.0"):
        evaluate_decision_analysis_tree(payload)


def test_rejects_probability_on_decision_branch() -> None:
    payload = _base_tree()
    branches = payload["branches"]
    assert isinstance(branches, list)
    branches[0]["probability"] = 0.5

    with pytest.raises(ValueError, match="decision node"):
        evaluate_decision_analysis_tree(payload)


@pytest.mark.parametrize("bad_prob", [True, -0.1, 1.1, math.nan, math.inf, "0.5"])
def test_rejects_invalid_probability_values(bad_prob: object) -> None:
    payload = _base_tree()
    branches = payload["branches"]
    assert isinstance(branches, list)
    branches[2]["probability"] = bad_prob

    with pytest.raises(ValueError, match="probability"):
        evaluate_decision_analysis_tree(payload)


@pytest.mark.parametrize("bad_util", [False, math.nan, math.inf, "0.5"])
def test_rejects_invalid_utility_values(bad_util: object) -> None:
    payload = _base_tree()
    nodes = payload["nodes"]
    assert isinstance(nodes, list)
    nodes[2]["utility"] = bad_util

    with pytest.raises(ValueError, match="utility"):
        evaluate_decision_analysis_tree(payload)


def test_rejects_utility_on_non_outcome_and_mismatched_unit_on_outcome() -> None:
    non_outcome = _base_tree()
    nodes_a = non_outcome["nodes"]
    assert isinstance(nodes_a, list)
    nodes_a[0]["utility"] = 1.0
    with pytest.raises(ValueError, match="non-outcome"):
        evaluate_decision_analysis_tree(non_outcome)

    bad_unit = _base_tree()
    nodes_b = bad_unit["nodes"]
    assert isinstance(nodes_b, list)
    nodes_b[2]["utility_unit"] = "usd"
    with pytest.raises(ValueError, match="utility_unit"):
        evaluate_decision_analysis_tree(bad_unit)


def test_rejects_tree_topology_violations() -> None:
    # Outgoing branch from outcome node
    from_outcome = _base_tree()
    branches_a = _rows(from_outcome, "branches")
    branches_a.append(
        {
            "branch_id": "br:bad_out",
            "label": "Invalid continuation",
            "from_node": "out:watchful",
            "to_node": "out:a_improve",
            "probability": None,
            "source_refs": ["src:protocol-1"],
        }
    )
    with pytest.raises(ValueError, match="outcome node"):
        evaluate_decision_analysis_tree(from_outcome)

    # Disconnected node (two roots)
    two_roots = _base_tree()
    nodes_b = _rows(two_roots, "nodes")
    nodes_b.append(
        {
            "node_id": "out:orphan",
            "label": "Orphan outcome",
            "kind": "outcome",
            "utility": 0.1,
            "utility_unit": "qaly",
            "source_refs": ["src:protocol-1"],
        }
    )
    with pytest.raises(ValueError, match="exactly one root"):
        evaluate_decision_analysis_tree(two_roots)

    # Merge / DAG violation (in-degree 2)
    dag = _base_tree()
    branches_c = _rows(dag, "branches")
    branches_c.append(
        {
            "branch_id": "br:extra_merge",
            "label": "Merge edge",
            "from_node": "dec:root",
            "to_node": "out:a_improve",
            "probability": None,
            "source_refs": ["src:protocol-1"],
        }
    )
    with pytest.raises(ValueError, match="in-degree"):
        evaluate_decision_analysis_tree(dag)

    # Leaf decision node (no outgoing branch)
    leaf_dec = _base_tree()
    nodes_d = _rows(leaf_dec, "nodes")
    branches_d = _rows(leaf_dec, "branches")
    nodes_d.append(
        {
            "node_id": "dec:dead_end",
            "label": "Dead end",
            "kind": "decision",
            "utility": None,
            "utility_unit": None,
            "source_refs": ["src:protocol-1"],
        }
    )
    branches_d.append(
        {
            "branch_id": "br:to_dead_end",
            "label": "To dead end",
            "from_node": "dec:root",
            "to_node": "dec:dead_end",
            "probability": None,
            "source_refs": ["src:protocol-1"],
        }
    )
    with pytest.raises(ValueError, match="must have at least one outgoing"):
        evaluate_decision_analysis_tree(leaf_dec)


def test_rejects_duplicate_and_misprefixed_ids() -> None:
    bad_prefix = _base_tree()
    nodes_a = bad_prefix["nodes"]
    assert isinstance(nodes_a, list)
    nodes_a[0]["node_id"] = "chn:wrong_prefix"
    with pytest.raises(ValueError, match="must match"):
        evaluate_decision_analysis_tree(bad_prefix)

    dup_node = _base_tree()
    nodes_b = _rows(dup_node, "nodes")
    nodes_b.append(copy.deepcopy(nodes_b[0]))
    with pytest.raises(ValueError, match="duplicate node_id"):
        evaluate_decision_analysis_tree(dup_node)

    dup_branch = _base_tree()
    branches_c = _rows(dup_branch, "branches")
    branches_c.append(copy.deepcopy(branches_c[0]))
    with pytest.raises(ValueError, match="duplicate branch_id"):
        evaluate_decision_analysis_tree(dup_branch)


@pytest.mark.parametrize(
    "forbidden_key",
    [
        "optimal_strategy",
        "expected_value",
        "rolled_back_values",
        "sensitivity_analysis",
        "clinical_recommendation",
        "icer",
        "qaly_gain",
    ],
)
def test_rejects_out_of_scope_numerical_and_clinical_keys(forbidden_key: str) -> None:
    payload = _base_tree()
    payload[forbidden_key] = "not-allowed"

    with pytest.raises(ValueError, match="keys mismatch"):
        evaluate_decision_analysis_tree(payload)


def test_rejects_header_id_and_reference_errors() -> None:
    bad_schema = _base_tree()
    bad_schema["schema_version"] = "wrong"
    with pytest.raises(ValueError, match="schema_version"):
        evaluate_decision_analysis_tree(bad_schema)

    bad_fixture = _base_tree()
    bad_fixture["fixture_id"] = "1bad!"
    with pytest.raises(ValueError, match="fixture_id"):
        evaluate_decision_analysis_tree(bad_fixture)

    bad_model = _base_tree()
    bad_model["model_id"] = "wrong"
    with pytest.raises(ValueError, match="model_id"):
        evaluate_decision_analysis_tree(bad_model)

    bad_mode = _base_tree()
    bad_mode["probability_sum_mode"] = "guess"
    with pytest.raises(ValueError, match="probability_sum_mode"):
        evaluate_decision_analysis_tree(bad_mode)

    empty_nodes = _base_tree()
    empty_nodes["nodes"] = []
    with pytest.raises(ValueError, match="non-empty list"):
        evaluate_decision_analysis_tree(empty_nodes)

    non_list_branches = _base_tree()
    non_list_branches["branches"] = "nope"
    with pytest.raises(ValueError, match="branches must be a list"):
        evaluate_decision_analysis_tree(non_list_branches)

    bad_kind = _base_tree()
    nodes_k = bad_kind["nodes"]
    assert isinstance(nodes_k, list)
    nodes_k[0]["kind"] = "unknown_kind"
    with pytest.raises(ValueError, match=r"node\.kind"):
        evaluate_decision_analysis_tree(bad_kind)

    bad_non_out_unit = _base_tree()
    nodes_u = bad_non_out_unit["nodes"]
    assert isinstance(nodes_u, list)
    nodes_u[0]["utility_unit"] = "qaly"
    with pytest.raises(ValueError, match="cannot carry utility_unit"):
        evaluate_decision_analysis_tree(bad_non_out_unit)

    empty_refs = _base_tree()
    nodes_r = empty_refs["nodes"]
    assert isinstance(nodes_r, list)
    nodes_r[0]["source_refs"] = []
    with pytest.raises(ValueError, match="non-empty list"):
        evaluate_decision_analysis_tree(empty_refs)

    blank_text = _base_tree()
    nodes_t = blank_text["nodes"]
    assert isinstance(nodes_t, list)
    nodes_t[0]["label"] = "   "
    with pytest.raises(ValueError, match="non-empty string"):
        evaluate_decision_analysis_tree(blank_text)

    bad_branch_id = _base_tree()
    br_id = bad_branch_id["branches"]
    assert isinstance(br_id, list)
    br_id[0]["branch_id"] = "bad:1"
    with pytest.raises(ValueError, match="br:<slug>"):
        evaluate_decision_analysis_tree(bad_branch_id)

    self_loop = _base_tree()
    br_sl = self_loop["branches"]
    assert isinstance(br_sl, list)
    br_sl[0]["to_node"] = "dec:root"
    with pytest.raises(ValueError, match="self-loop"):
        evaluate_decision_analysis_tree(self_loop)

    unknown_from = _base_tree()
    br_uf = unknown_from["branches"]
    assert isinstance(br_uf, list)
    br_uf[0]["from_node"] = "dec:missing"
    with pytest.raises(ValueError, match="unknown node"):
        evaluate_decision_analysis_tree(unknown_from)

    unknown_to = _base_tree()
    br_ut = unknown_to["branches"]
    assert isinstance(br_ut, list)
    br_ut[0]["to_node"] = "out:missing"
    with pytest.raises(ValueError, match="unknown node"):
        evaluate_decision_analysis_tree(unknown_to)

    disconnected_cycle = _base_tree()
    dc_nodes = _rows(disconnected_cycle, "nodes")
    dc_branches = _rows(disconnected_cycle, "branches")
    dc_nodes.extend(
        [
            {
                "node_id": "dec:cyc_a",
                "label": "Cycle A",
                "kind": "decision",
                "utility": None,
                "utility_unit": None,
                "source_refs": ["src:p"],
            },
            {
                "node_id": "dec:cyc_b",
                "label": "Cycle B",
                "kind": "decision",
                "utility": None,
                "utility_unit": None,
                "source_refs": ["src:p"],
            },
        ]
    )
    dc_branches.extend(
        [
            {
                "branch_id": "br:cyc_ab",
                "label": "A to B",
                "from_node": "dec:cyc_a",
                "to_node": "dec:cyc_b",
                "probability": None,
                "source_refs": ["src:p"],
            },
            {
                "branch_id": "br:cyc_ba",
                "label": "B to A",
                "from_node": "dec:cyc_b",
                "to_node": "dec:cyc_a",
                "probability": None,
                "source_refs": ["src:p"],
            },
        ]
    )
    with pytest.raises(ValueError, match="unreachable nodes"):
        evaluate_decision_analysis_tree(disconnected_cycle)
