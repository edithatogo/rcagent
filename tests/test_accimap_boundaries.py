"""Public entry-point and referential boundary regressions for synthetic AcciMap."""

from __future__ import annotations

import json
import re
from html import unescape
from pathlib import Path

import pytest

from tools.accimap import (
    graph_fingerprint,
    inspect_accimap,
    main,
    render_mermaid,
    validate_accimap,
)
from tools.evidence_core import fingerprint, validate_record
from tools.json_shapes import JsonObject, object_rows, require_object

FIXTURES = Path(__file__).parent / "fixtures/accimap"


def _fixture() -> tuple[JsonObject, JsonObject]:
    graph: object = json.loads((FIXTURES / "graph.json").read_text(encoding="utf-8"))
    record: object = json.loads((FIXTURES / "record.json").read_text(encoding="utf-8"))
    return require_object(graph, context="graph fixture"), require_object(
        record, context="record fixture"
    )


def _rebind(graph: JsonObject, record: JsonObject) -> None:
    graph["record_binding"] = {
        "case_id": record["case_id"],
        "version": record["version"],
        "fingerprint": fingerprint(record),
    }


def _display(rendered: str) -> str:
    return unescape(re.sub(r"#([0-9]+);", lambda match: chr(int(match.group(1))), rendered))


@pytest.mark.parametrize("command", ["validate", "render"])
def test_entry_point_emits_the_public_api_result(
    command: str, capsys: pytest.CaptureFixture[str]
) -> None:
    graph, record = _fixture()
    result = main(
        [command, str(FIXTURES / "graph.json"), "--record", str(FIXTURES / "record.json")]
    )
    captured = capsys.readouterr()
    assert result == 0
    assert captured.err == ""
    if command == "render":
        assert captured.out == render_mermaid(graph, record)
    else:
        actual: object = json.loads(captured.out)
        assert actual == inspect_accimap(graph, record)


@pytest.mark.parametrize("command", ["validate", "render"])
@pytest.mark.parametrize(
    ("payload", "diagnostic"),
    [
        (b'{"question":"first","question":"second"}', "duplicate JSON key: 'question'"),
        (b'{"review":NaN}', "non-finite JSON number: NaN"),
        (b"{", "Expecting property name"),
        (b" " * (2 * 1024 * 1024 + 1), "input file exceeds 2 MiB"),
        (b'{"question":"\\ud800"}', "input: invalid Unicode scalar value"),
        (b"\xff", "utf-8"),
        (b"[" * 65 + b"0" + b"]" * 65, "input: JSON nesting exceeds 64 levels"),
    ],
    ids=["duplicate-key", "nonfinite", "syntax", "oversize", "surrogate", "utf8", "depth"],
)
def test_entry_point_reports_input_failure_without_a_partial_diagram(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    command: str,
    payload: bytes,
    diagnostic: str,
) -> None:
    path = tmp_path / "invalid-graph.json"
    path.write_bytes(payload)
    assert main([command, str(path), "--record", str(FIXTURES / "record.json")]) == 2
    captured = capsys.readouterr()
    output = captured.err if command == "render" else captured.out
    assert (captured.out if command == "render" else captured.err) == ""
    actual: object = json.loads(output)
    inspection = require_object(actual, context="entry-point diagnostic")
    assert inspection["structurally_valid"] is False
    assert inspection["outcome_paths"] == {}
    assert inspection["review_state"] == "unreviewed"
    assert diagnostic in str(inspection["errors"])
    assert "flowchart" not in output
    assert "Traceback" not in output


@pytest.mark.parametrize("command", ["validate", "render"])
@pytest.mark.parametrize("unreadable_input", ["missing-graph", "directory-graph", "invalid-record"])
def test_entry_point_rejects_unreadable_graph_or_record(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    command: str,
    unreadable_input: str,
) -> None:
    graph_path = FIXTURES / "graph.json"
    record_path = FIXTURES / "record.json"
    if unreadable_input == "invalid-record":
        record_path = tmp_path / "invalid-record.json"
        record_path.write_text("{", encoding="utf-8")
        diagnostic = "Expecting property name"
    else:
        graph_path = tmp_path if unreadable_input == "directory-graph" else tmp_path / "missing"
        diagnostic = "input must be a readable regular file"
    assert main([command, str(graph_path), "--record", str(record_path)]) == 2
    captured = capsys.readouterr()
    assert (captured.out if command == "render" else captured.err) == ""
    actual: object = json.loads(captured.err if command == "render" else captured.out)
    inspection = require_object(actual, context="entry-point diagnostic")
    assert inspection["structurally_valid"] is False
    assert diagnostic in str(inspection["errors"])


@pytest.mark.parametrize("command", ["validate", "render"])
def test_entry_point_reports_semantic_rejection_without_rendering(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    graph, _record = _fixture()
    graph["profile_id"] = "unrecognised-profile"
    path = tmp_path / "invalid-graph.json"
    path.write_text(json.dumps(graph), encoding="utf-8")
    assert main([command, str(path), "--record", str(FIXTURES / "record.json")]) == 2
    captured = capsys.readouterr()
    assert (captured.out if command == "render" else captured.err) == ""
    actual: object = json.loads(captured.err if command == "render" else captured.out)
    inspection = require_object(actual, context="entry-point diagnostic")
    assert inspection["structurally_valid"] is False
    assert "profile_id" in str(inspection["errors"])
    assert inspection["outcome_paths"] == {}


@pytest.mark.parametrize(
    ("value", "diagnostic"),
    [
        ({"\ud800": "synthetic"}, "invalid Unicode scalar value"),
        ({"question": float("nan")}, "non-finite number"),
        (["synthetic"], "graph must be a string-keyed object"),
    ],
)
def test_fingerprint_rejects_values_that_cannot_identify_a_graph(
    value: object, diagnostic: str
) -> None:
    with pytest.raises(ValueError, match=diagnostic):
        graph_fingerprint(value)


@pytest.mark.parametrize("boundary", ["foreign-profile-level", "recommendation-as-outcome"])
def test_node_roles_and_profile_vocabularies_are_not_interchangeable(boundary: str) -> None:
    graph, record = _fixture()
    nodes = object_rows(graph["nodes"])
    if boundary == "foreign-profile-level":
        nodes[0]["level_id"] = "company_management"
        diagnostic = "nodes.node-policy: unknown level_id for selected profile"
    else:
        nodes[-1]["statement_id"] = "statement-recommendation"
        diagnostic = "nodes.node-outcome: outcome requires an incident-outcome statement kind"
    assert diagnostic in validate_accimap(graph, record)
    with pytest.raises(ValueError, match=re.escape(diagnostic)):
        render_mermaid(graph, record)


@pytest.mark.parametrize("boundary", ["unknown", "withdrawn"])
def test_recommendations_require_an_active_resolved_statement(boundary: str) -> None:
    graph, record = _fixture()
    if boundary == "unknown":
        object_rows(graph["recommendations"])[0]["statement_id"] = "statement-absent"
        diagnostic = "recommendations.0: unknown recommendation statement"
    else:
        object_rows(record["statements"])[-1]["withdrawn"] = True
        _rebind(graph, record)
        assert validate_record(record) == []
        diagnostic = "recommendations.0: recommendation is rejected or withdrawn"
    assert diagnostic in validate_accimap(graph, record)
    with pytest.raises(ValueError, match=re.escape(diagnostic)):
        render_mermaid(graph, record)


def test_unlinked_actions_remain_a_visible_planning_gap() -> None:
    graph, record = _fixture()
    object_rows(graph["recommendations"])[0]["action_ids"] = []
    object_rows(record["statements"])[-1].pop("uncertainty")
    for node in object_rows(graph["nodes"]):
        if node["level_id"] is None:
            node["level_id"] = "staff"
    _rebind(graph, record)
    inspection = inspect_accimap(graph, record)
    assert inspection["structurally_valid"] is True
    assert "Recommendation statement-recommendation: no implementation action is linked." in str(
        inspection["review_findings"]
    )
    rendered = _display(render_mermaid(graph, record))
    assert "actions: none linked" in rendered
    assert "action completion does not establish effectiveness" in rendered
    assert "Unassigned level" not in rendered
