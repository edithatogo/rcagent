"""Independent denominator examples for synthetic AcciMap analyst interfaces."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.accimap import graph_fingerprint
from tools.accimap_evaluation import compare_corrections, evaluate_analyst_agreement
from tools.json_shapes import JsonObject, is_array, object_rows, require_object

FIXTURES = Path(__file__).parent / "fixtures/accimap"


def _fixture() -> tuple[JsonObject, JsonObject]:
    graph: object = json.loads((FIXTURES / "graph.json").read_text(encoding="utf-8"))
    record: object = json.loads((FIXTURES / "record.json").read_text(encoding="utf-8"))
    return require_object(graph, context="graph"), require_object(record, context="record")


def _name(value: object) -> str:
    assert isinstance(value, str)
    return value


def _submission(graph: JsonObject, analyst: str = "analyst-a") -> JsonObject:
    return {
        "analyst_id": analyst,
        "analyst_class": "authored-synthetic",
        "graph_fingerprint": graph_fingerprint(graph),
        "status": "completed",
        "nodes": {_name(row["node_id"]): row["level_id"] for row in object_rows(graph["nodes"])},
        "edges": {_name(row["edge_id"]): row["status"] for row in object_rows(graph["edges"])},
    }


def _domain(sheet: JsonObject, name: str) -> JsonObject:
    return require_object(sheet[name], context=name)


def test_full_denominators_include_missing_invalid_and_abstained_responses() -> None:
    graph, record = _fixture()
    first, second = _submission(graph), _submission(graph, "analyst-b")
    nodes, edges = _domain(second, "nodes"), _domain(second, "edges")
    nodes["node-policy"] = "regulators"
    del nodes["node-queue"]
    nodes["node-availability"] = "invented"
    nodes["node-outcome"] = "abstain"
    edges["edge-queue-outcome"] = "hypothesis"
    edges["edge-policy-outcome"] = "abstain"
    del edges["edge-availability-outcome"]
    snapshot = deepcopy([graph, record, first, second])
    result = evaluate_analyst_agreement(
        graph, record, ["analyst-c", "analyst-b", "analyst-a"], [second, first]
    )
    assert result["missing_analyst_ids"] == ["analyst-c"]
    assert result["participant_identity_authenticated"] is False
    node_result, edge_result = _domain(result, "nodes"), _domain(result, "edges")
    assert node_result["expected_responses"] == 15
    assert node_result["response_counts"] == {
        "valid": 7,
        "missing": 6,
        "invalid": 1,
        "abstained": 1,
    }
    assert node_result["pair_denominator"] == 15
    assert node_result["comparable_pairs"] == 2
    assert node_result["agreeing_pairs"] == 1
    assert node_result["agreement_over_all_pairs"] == 1 / 15
    assert node_result["agreement_among_comparable"] == 0.5
    assert node_result["confusion_counts"] == [
        {"left": "management", "right": "regulators", "count": 1},
        {"left": "unassigned", "right": "unassigned", "count": 1},
    ]
    assert edge_result["expected_responses"] == 12
    assert edge_result["response_counts"] == {
        "valid": 6,
        "missing": 5,
        "invalid": 0,
        "abstained": 1,
    }
    assert edge_result["comparable_pairs"] == 2
    assert edge_result["agreeing_pairs"] == 1
    assert [graph, record, first, second] == snapshot
    assert result == evaluate_analyst_agreement(
        graph, record, ["analyst-a", "analyst-b", "analyst-c"], [first, second]
    )


@pytest.mark.parametrize("status", ["invalid", "abstained"])
def test_identical_nonanswers_cannot_manufacture_agreement(status: str) -> None:
    graph, record = _fixture()
    responses = [_submission(graph, name) for name in ("a", "b")]
    for response in responses:
        response["status"] = status
    result = evaluate_analyst_agreement(graph, record, ["a", "b"], responses)
    nodes = _domain(result, "nodes")
    assert _domain(nodes, "response_counts")[status] == 10
    assert nodes["agreeing_pairs"] == nodes["comparable_pairs"] == 0
    assert nodes["agreement_among_comparable"] is None
    missing = evaluate_analyst_agreement(graph, record, ["a", "b"], [])
    assert _domain(missing, "nodes")["agreeing_pairs"] == 0


def test_absent_edges_are_valid_labels_but_empty_domains_have_no_rate() -> None:
    graph, record = _fixture()
    first, second = _submission(graph, "a"), _submission(graph, "b")
    _domain(first, "edges")["edge-policy-queue"] = "absent"
    _domain(second, "edges")["edge-policy-queue"] = "absent"
    result = evaluate_analyst_agreement(graph, record, ["a", "b"], [first, second])
    assert _domain(result, "edges")["agreeing_pairs"] == 4
    graph["edges"] = []
    graph["recommendations"] = []
    result = evaluate_analyst_agreement(graph, record, ["a", "b"], [])
    assert _domain(result, "edges")["pair_denominator"] == 0
    assert _domain(result, "edges")["agreement_over_all_pairs"] is None


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("analyst_class", [], "analyst_class"),
        ("status", {}, "submission status"),
        ("graph_fingerprint", "old", "stale"),
        ("analyst_id", "outsider", "unknown or duplicate"),
        ("nodes", {"unknown": None}, "unknown item"),
        ("edges", [], "string-keyed"),
        ("nodes", {"node-policy": []}, "JSON scalars"),
        ("nodes", {"node-policy": float("nan")}, "finite"),
        ("nodes", {"node-policy": "x" * 4097}, "4096"),
        ("nodes", {"node-policy": "\ud800"}, "encoded"),
    ],
)
def test_response_boundary_rejects_malformed_or_unbound_inputs(
    field: str, value: object, message: str
) -> None:
    graph, record = _fixture()
    submission = _submission(graph)
    submission[field] = value
    with pytest.raises(ValueError, match=message):
        evaluate_analyst_agreement(graph, record, ["analyst-a", "analyst-b"], [submission])


def test_unknown_fields_duplicate_analysts_and_stale_graph_reject() -> None:
    graph, record = _fixture()
    submission = _submission(graph)
    with pytest.raises(ValueError, match="duplicate expected"):
        evaluate_analyst_agreement(graph, record, ["analyst-a", "analyst-a"], [submission])
    with pytest.raises(ValueError, match="unknown or duplicate"):
        evaluate_analyst_agreement(
            graph, record, ["analyst-a", "analyst-b"], [submission, submission]
        )
    submission["unexpected"] = True
    with pytest.raises(ValueError, match="fields"):
        evaluate_analyst_agreement(graph, record, ["analyst-a", "analyst-b"], [submission])
    submission.pop("unexpected")
    graph["question"] = "Changed frozen scenario"
    with pytest.raises(ValueError, match="stale"):
        evaluate_analyst_agreement(graph, record, ["analyst-a", "analyst-b"], [submission])
    graph["record_binding"] = {}
    with pytest.raises(ValueError, match="invalid AcciMap"):
        evaluate_analyst_agreement(graph, record, ["analyst-a", "analyst-b"], [])


@pytest.mark.parametrize("expected", [None, [], ["a"], ["a"] * 33, ["a", ""], ["a", "\ud800"]])
def test_expected_participant_list_is_explicit_and_bounded(expected: object) -> None:
    graph, record = _fixture()
    with pytest.raises(ValueError, match=r"analyst|Unicode"):
        evaluate_analyst_agreement(graph, record, expected, [])


def test_correction_counts_and_declared_time_are_distinct_from_correctness() -> None:
    graph, record = _fixture()
    initial, final = _submission(graph), _submission(graph)
    _domain(initial, "nodes")["node-policy"] = "invented"
    _domain(initial, "nodes").pop("node-context")
    _domain(final, "edges")["edge-policy-queue"] = "abstain"
    result = compare_corrections(graph, record, initial, final, measured_seconds=12.5)
    assert result["caller_declared_measured_seconds"] == 12.5
    assert result["time_verified"] is False
    changes = _domain(result, "annotation_changes")
    assert _domain(changes, "nodes") == {
        "item_denominator": 5,
        "changed_item_ids": ["node-context", "node-policy"],
        "changed_item_count": 2,
        "became_valid": 2,
        "ceased_valid": 0,
    }
    assert _domain(changes, "edges")["ceased_valid"] == 1
    no_time = compare_corrections(graph, record, initial, final)
    assert no_time["caller_declared_measured_seconds"] is None
    _domain(initial, "nodes")["node-policy"] = True
    _domain(final, "nodes")["node-policy"] = 1
    changes = _domain(compare_corrections(graph, record, initial, final), "annotation_changes")
    changed_ids = _domain(changes, "nodes")["changed_item_ids"]
    assert is_array(changed_ids)
    assert "node-policy" in changed_ids
    final["analyst_id"] = "other"
    with pytest.raises(ValueError, match="same analyst"):
        compare_corrections(graph, record, initial, final)


@pytest.mark.parametrize("duration", [True, -1, "1", float("nan"), float("inf"), 10**500])
def test_invalid_measured_time_is_not_an_observation(duration: object) -> None:
    graph, record = _fixture()
    submission = _submission(graph)
    with pytest.raises(ValueError, match="measured_seconds"):
        compare_corrections(graph, record, submission, submission, measured_seconds=duration)
