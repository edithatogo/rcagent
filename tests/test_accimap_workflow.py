"""Exact source-link and Track 18 projection acceptance; synthetic inputs only."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.accimap import (
    connect_admitted_outputs,
    graph_fingerprint,
    main,
    render_investigation_mermaid,
    render_mermaid,
    validate_accimap,
)
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, object_rows, require_object

ROOT = Path(__file__).parents[1]
FIXTURES = ROOT / "evaluation/accimap/workflow-20261220"


def fixture() -> JsonObject:
    value: object = json.loads((FIXTURES / "fixtures.json").read_text())
    return require_object(value, context="fixture")


def connector() -> JsonObject:
    return require_object(fixture()["connector"], context="connector")


def connect(value: JsonObject) -> JsonObject:
    return connect_admitted_outputs(
        value["graph"],
        value["record"],
        value["links"],
        extraction_case=value.get("extraction_case"),
        extraction=value.get("extraction"),
        timeline_case=value.get("timeline_case"),
        timeline=value.get("timeline"),
    )


def rebind(value: JsonObject) -> None:
    record = require_object(value["record"], context="record")
    graph = require_object(value["graph"], context="graph")
    graph["record_binding"] = {
        "case_id": record["case_id"],
        "version": record["version"],
        "fingerprint": fingerprint(record),
    }


def rendering(name: str = "healthcare") -> tuple[JsonObject, JsonObject]:
    pair = require_object(
        require_object(fixture()["rendering"], context="rendering")[name], context="pair"
    )
    return require_object(pair["graph"], context="graph"), require_object(
        pair["record"], context="record"
    )


def test_connected_packet_preserves_views_actions_and_unknowns_without_new_edges() -> None:
    value = connector()
    original = deepcopy(value)
    result = connect(value)
    expected: object = json.loads((FIXTURES / "connected-packet.json").read_text())
    assert result == expected
    assert result["admitted_outputs"] == {
        "extraction": value["extraction"],
        "chronology": value["timeline"],
    }
    assert result["graph"] == value["graph"]
    assert result["record"] == value["record"]
    assert result["view"] == "retrospective-synthetic-not-a-D3-recipient-view"
    assert result["unlinked_node_ids"] == ["node-availability", "node-policy", "node-queue"]
    timeline = require_object(value["timeline"], context="timeline")
    assert {row["kind"] for row in object_rows(timeline["edges"])} == {"asserted", "interval"}
    assert timeline["display_order_is_temporal_evidence"] is False
    event = next(row for row in object_rows(timeline["events"]) if row["id"] == "notification")
    availability = object_rows(event["availability"])
    assert require_object(availability[0]["clock"], context="availability")["disagreement"] is True
    assert require_object(availability[1]["clock"], context="availability")["windows"] is None
    assert value == original
    require_object(result["graph"], context="graph")["edges"] = []
    object_rows(result["action_register"])[0]["status"] = "withdrawn"
    assert value == original


def test_source_binding_preserves_raw_and_canonical_hash_conventions() -> None:
    value = connector()
    packet = connect(value)
    link = object_rows(packet["links"])[0]
    binding = require_object(link["source_binding"], context="binding")
    source = object_rows(require_object(value["extraction_case"], context="case")["sources"])[0]
    assert binding["source_version"] == 2
    assert binding["source_sha256"] == source["fingerprint"]
    assert binding["source_sha256"] != fingerprint(source["content"])
    assert link["relationship"] == "caller_declared_context_not_semantic_support"
    assert packet["graph_fingerprint"] == graph_fingerprint(value["graph"])


@pytest.mark.parametrize("key", ["extraction", "timeline"])
def test_stale_admitted_output_rejects(key: str) -> None:
    value = connector()
    require_object(value[key], context=key)["case_id"] = "different-case"
    with pytest.raises(ValueError, match="fails deterministic admission replay"):
        connect(value)


@pytest.mark.parametrize("key", ["extraction", "extraction_case", "timeline", "timeline_case"])
def test_incomplete_input_pairs_reject(key: str) -> None:
    value = connector()
    value.pop(key)
    with pytest.raises(ValueError, match="supplied together"):
        connect(value)


def test_no_outputs_is_not_admission() -> None:
    value = connector()
    with pytest.raises(ValueError, match="at least one admitted"):
        connect_admitted_outputs(value["graph"], value["record"], [])


@pytest.mark.parametrize("key", ["extraction_case", "timeline_case"])
def test_different_case_rejects_before_reference_resolution(key: str) -> None:
    value = connector()
    require_object(value[key], context=key)["case_id"] = "different-case"
    with pytest.raises(ValueError, match="canonical case identity mismatch"):
        connect(value)


@pytest.mark.parametrize("field", ["node_id", "evidence_id", "output_kind", "item_id"])
def test_unknown_typed_link_is_not_silently_dropped(field: str) -> None:
    value = connector()
    object_rows(value["links"])[0][field] = "unknown"
    with pytest.raises(ValueError, match="unknown node, evidence or admitted item"):
        connect(value)


@pytest.mark.parametrize("mutation", ["duplicate", "extra", "empty", "not-array", "limit"])
def test_link_shape_and_duplicate_rejections(mutation: str) -> None:
    value = connector()
    links = object_rows(value["links"])
    if mutation == "duplicate":
        value["links"] = [*links, links[0]]
        message = "duplicate source link"
    elif mutation == "extra":
        links[0]["extra"] = "not allowed"
        message = "exact nonempty text fields"
    elif mutation == "empty":
        links[0]["rationale"] = " "
        message = "exact nonempty text fields"
    elif mutation == "not-array":
        value["links"] = {}
        message = "must be an array"
    else:
        value["links"] = [links[0]] * 257
        message = "at most 256"
    with pytest.raises(ValueError, match=message):
        connect(value)


@pytest.mark.parametrize(
    "mutation", ["source-hash", "evidence-hash", "span-text", "wrong-source", "unverified"]
)
def test_canonical_binding_cannot_be_forged_by_rebinding_graph(mutation: str) -> None:
    value = connector()
    record = require_object(value["record"], context="record")
    source = next(
        row for row in object_rows(record["sources"]) if row["source_id"] == "source-clock"
    )
    entry = next(
        row for row in object_rows(record["evidence"]) if row["evidence_id"] == "evidence-quantity"
    )
    message = "canonical text/raw-byte/span binding mismatch"
    if mutation == "source-hash":
        source["fingerprint"] = fingerprint("other")
    elif mutation == "evidence-hash":
        entry["fingerprint"] = fingerprint("other")
    elif mutation == "span-text":
        entry["content"] = "another source fragment"
        entry["fingerprint"] = fingerprint(entry["content"])
    elif mutation == "wrong-source":
        entry["source_id"] = "source-queue"
        message = "included source and untransformed verified evidence"
    else:
        entry["custody_state"] = "acquired"
        message = "included source and untransformed verified evidence"
    rebind(value)
    with pytest.raises(ValueError, match=message):
        connect(value)


@pytest.mark.parametrize(
    "restriction",
    ["redacted", "transformed", "withdrawn", "redaction", "transformation", "original_fingerprint"],
)
def test_unlinked_restrictions_are_not_bypassed_by_complete_retrospective_view(
    restriction: str,
) -> None:
    value = connector()
    entry = object_rows(require_object(value["record"], context="record")["evidence"])[-1]
    if restriction in {"redacted", "transformed", "withdrawn"}:
        entry["custody_state"] = restriction
    else:
        entry[restriction] = (
            {}
            if restriction == "redaction"
            else fingerprint("old")
            if restriction == "original_fingerprint"
            else "changed"
        )
    value["links"] = []
    rebind(value)
    with pytest.raises(ValueError, match="retrospective view would bypass"):
        connect(value)


def test_action_implementation_and_effectiveness_remain_separate() -> None:
    value = connector()
    action = object_rows(require_object(value["record"], context="record")["actions"])[0]
    action.update(
        status="implemented",
        effectiveness_state="ineffective",
        residual_risk="Synthetic residual delay.",
    )
    rebind(value)
    projected = object_rows(connect(value)["action_register"])[0]
    assert projected == action
    assert projected["status"] == "implemented"
    assert projected["effectiveness_state"] == "ineffective"


@pytest.mark.parametrize("name", ["healthcare", "original"])
def test_named_profile_projection_is_exact_deterministic_and_source_linked(name: str) -> None:
    graph, record = rendering(name)
    before = deepcopy((graph, record))
    source = render_investigation_mermaid(graph, record)
    assert source == (FIXTURES / f"{name}.mmd").read_text()
    assert source == render_investigation_mermaid(graph, record)
    assert (graph, record) == before
    assert 'status="contested"' in source
    assert 'counterevidence=["evidence-conflict"]' in source
    assert "effectiveness" in source
    assert "action-fallback" in source
    assert "canonicalId=" in source
    assert "statement" in source
    assert graph_fingerprint(graph) in source
    assert fingerprint(record) in source


def test_unassigned_placement_has_explicit_complete_native_fallback() -> None:
    value = connector()
    with pytest.raises(ValueError, match="requires explicit placement"):
        render_investigation_mermaid(value["graph"], value["record"])
    assert "Unassigned" in render_mermaid(value["graph"], value["record"])


@pytest.mark.parametrize(
    "text", ["x" * 2001, "🧪" * 1001, "control\u0001", "\ufffe", "delete\u007f"]
)
def test_track18_limit_rejection_never_truncates_or_relabels(text: str) -> None:
    graph, record = rendering()
    graph["question"] = text
    with pytest.raises(ValueError, match="text limit/XML boundary"):
        render_investigation_mermaid(graph, record)
    assert "flowchart TB" in render_mermaid(graph, record)


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_link_order_does_not_change_packet(order: tuple[int, int]) -> None:
    value = connector()
    expected = connect(value)
    links = object_rows(value["links"])
    value["links"] = [links[index] for index in order]
    assert connect(value) == expected


def test_cli_outputs_extension_or_structured_error_without_partial_source(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    graph, record = rendering()
    graph_path, record_path = tmp_path / "graph.json", tmp_path / "record.json"
    graph_path.write_text(json.dumps(graph))
    record_path.write_text(json.dumps(record))
    assert main(["render-investigation", str(graph_path), "--record", str(record_path)]) == 0
    output = capsys.readouterr()
    assert output.out == render_investigation_mermaid(graph, record)
    assert not output.err
    object_rows(graph["nodes"])[0]["level_id"] = None
    graph_path.write_text(json.dumps(graph))
    assert main(["render-investigation", str(graph_path), "--record", str(record_path)]) == 2
    output = capsys.readouterr()
    assert not output.out
    assert "requires explicit placement" in output.err
    assert "accimap-beta" not in output.err


def test_all_four_scenarios_are_valid_but_not_independent_human_observations() -> None:
    value = fixture()
    assert value["scenario_count"] == 4
    assert value["case_family_count"] == 1
    assert value["independent_human_observations"] == 0
    for scenario in object_rows(value["scenarios"]):
        assert validate_accimap(scenario["graph"], scenario["record"]) == []
    assert is_array(value["scenarios"])


@pytest.mark.parametrize(
    "text", ["Literal %% { marker", "Literal %%\ufeff{ marker", "Literal\u2028---\u2029marker"]
)
def test_projection_matches_existing_standalone_source_policy(text: str) -> None:
    graph, record = rendering()
    graph["question"] = text
    with pytest.raises(ValueError, match="standalone source policy boundary"):
        render_investigation_mermaid(graph, record)


def test_projection_respects_existing_mermaid_text_limit() -> None:
    graph, record = rendering()
    statement = next(
        row
        for row in object_rows(record["statements"])
        if row["statement_id"] == "statement-policy"
    )
    statement["text"] = "Synthetic long but valid policy statement. " * 20
    nodes = object_rows(graph["nodes"])
    policy = next(row for row in nodes if row["node_id"] == "node-policy")
    graph["nodes"] = [
        *nodes,
        *[{**policy, "node_id": f"node-extra-{index}"} for index in range(123)],
    ]
    graph["record_binding"] = {
        "case_id": record["case_id"],
        "version": record["version"],
        "fingerprint": fingerprint(record),
    }
    assert validate_accimap(graph, record) == []
    with pytest.raises(ValueError, match="Track 18 source limit"):
        render_investigation_mermaid(graph, record)


def test_chronology_context_does_not_rewrite_original_outcome_evidence() -> None:
    original: object = json.loads((ROOT / "tests/fixtures/accimap/record.json").read_text())
    record = require_object(connector()["record"], context="record")
    base = require_object(original, context="baseline")
    for collection, key, identity in [
        ("sources", "source_id", "source-outcome"),
        ("evidence", "evidence_id", "evidence-outcome"),
        ("statements", "statement_id", "statement-outcome"),
    ]:
        assert next(row for row in object_rows(record[collection]) if row[key] == identity) == next(
            row for row in object_rows(base[collection]) if row[key] == identity
        )


def test_projection_rejects_ecmascript_whitespace_only_edge_label() -> None:
    graph, record = rendering()
    object_rows(graph["edges"])[0]["rationale"] = "\ufeff"
    assert validate_accimap(graph, record) == []
    with pytest.raises(ValueError, match="label whitespace boundary"):
        render_investigation_mermaid(graph, record)
