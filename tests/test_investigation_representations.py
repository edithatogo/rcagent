"""Source/state regressions for the Track 18 canonical projection boundary."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import fingerprint
from tools.investigation_representations import (
    flowchart,
    mermaid_label,
    project_actions,
    verify_view,
)
from tools.json_shapes import JsonObject, object_rows, require_object


def record() -> JsonObject:
    value: object = json.loads((Path(__file__).parent / "fixtures/accimap/record.json").read_text())
    return require_object(value, context="synthetic fixture")


def test_action_projection_preserves_states_contrary_withdrawn_and_balancing_evidence() -> None:
    source = record()
    object_rows(source["actions"])[0].update(
        status="implemented",
        effectiveness_state="ineffective",
        implementation_evidence_ids=["evidence-policy"],
    )
    object_rows(source["evidence"])[0]["custody_state"] = "withdrawn"
    source["outcomes"] = [
        {
            "outcome_id": "balancing-1",
            "kind": "balancing",
            "status": "harm_detected",
            "evidence_ids": ["evidence-outcome"],
        }
    ]
    before = deepcopy(source)
    view = project_actions(source, expected_fingerprint=fingerprint(source))
    assert source == before
    assert view == project_actions(source, expected_fingerprint=fingerprint(source))
    assert verify_view(view)
    assert view["reading"]["canonical_record"] == source
    for expected in ("implemented", "ineffective", "withdrawn", "contradicts", "harm_detected"):
        assert expected in view["mermaid"]
    assert view["reading"]["causal_effect_estimated"] is False
    assert view["reading"]["effectiveness_inferred_from_completion"] is False


@pytest.mark.parametrize("field", ["mermaid", "reading_json", "profile", "record_fingerprint"])
def test_modifying_a_bound_view_invalidates_its_fingerprint(field: str) -> None:
    source = record()
    view: JsonObject = dict(project_actions(source, expected_fingerprint=fingerprint(source)))
    view[field] = "changed"
    assert not verify_view(view)


def test_wrong_record_revision_fails_before_projection() -> None:
    source = record()
    expected = fingerprint(source)
    source["version"] = 2
    with pytest.raises(ValueError, match="record fingerprint mismatch"):
        project_actions(source, expected_fingerprint=expected)


def test_wrong_typed_reference_is_not_accepted_by_schema_shape() -> None:
    source = record()
    object_rows(source["actions"])[0]["recommendation_id"] = "statement-outcome"
    with pytest.raises(ValueError, match="invalid canonical record"):
        project_actions(source, expected_fingerprint=fingerprint(source))


def test_private_input_is_not_admitted_by_a_rendering_request() -> None:
    source = record()
    with pytest.raises(ValueError, match="only generated_synthetic"):
        project_actions(source, expected_fingerprint=fingerprint(source), data_class="clinical")
    source["system_of_record"] = {"kind": "incident-system"}
    with pytest.raises(ValueError, match="generated-synthetic system"):
        project_actions(source, expected_fingerprint=fingerprint(source))


def test_nonfinite_values_and_unknown_fields_fail() -> None:
    source = record()
    source["extra"] = float("nan")
    with pytest.raises(ValueError, match="finite UTF-8 JSON"):
        project_actions(source, expected_fingerprint="sha256:" + "a" * 64)
    source["extra"] = "unsupported"
    with pytest.raises(ValueError, match="invalid canonical record"):
        project_actions(source, expected_fingerprint=fingerprint(source))


def test_label_payload_remains_literal_and_ids_are_generated() -> None:
    output = flowchart(
        "Synthetic", [("arbitrary-id", 'a"]\nclick n0 "https://example.invalid" %%{init: {}}')], []
    )
    assert 'n0["' in output
    assert "arbitrary-id" not in output
    assert "\nclick" not in output
    assert "%%{" not in output


def test_foreign_endpoints_and_excessive_complexity_fail_explicitly() -> None:
    with pytest.raises(ValueError, match="absent representation node"):
        flowchart("Synthetic", [("a", "A")], [("a", "missing", "declared")])
    with pytest.raises(ValueError, match="node or relationship limit"):
        flowchart("Synthetic", [(str(index), "A") for index in range(161)], [])


def test_withdrawn_recommendation_and_reviewed_provenance_are_both_visible() -> None:
    source = record()
    recommendation = object_rows(source["statements"])[-1]
    recommendation["withdrawn"] = True
    view = project_actions(source, expected_fingerprint=fingerprint(source))
    assert mermaid_label("withdrawn: true") in view["mermaid"]
    assert mermaid_label("review_state: reviewed") in view["mermaid"]
    assert "statement-recommendation" in view["mermaid"]
    assert verify_view(view)


def test_replay_rejects_rehashed_envelope_with_wrong_contract_or_source() -> None:
    source = record()
    original = project_actions(source, expected_fingerprint=fingerprint(source))
    for field, value in (
        ("schema_version", "other"),
        ("data_class", "clinical"),
        ("record_fingerprint", "sha256:" + "0" * 64),
        ("extra", "unrecognised"),
    ):
        changed: JsonObject = {**original, field: value}
        changed["view_fingerprint"] = fingerprint(
            {
                key: value
                for key, value in changed.items()
                if key not in {"reading", "view_fingerprint"}
            }
        )
        assert not verify_view(changed)


@pytest.mark.parametrize("value", [9007199254740992, -0.0, float("inf")])
def test_noninteroperable_numbers_are_rejected(value: float) -> None:
    source = record()
    source["version"] = value
    with pytest.raises(ValueError, match=r"finite|interoperable"):
        project_actions(source, expected_fingerprint=fingerprint(source))


def test_large_reading_round_trip_and_exact_edge_boundary() -> None:
    source = record()
    object_rows(source["evidence"])[0]["content"] = "synthetic " * 65_000
    view = project_actions(source, expected_fingerprint=fingerprint(source))
    assert verify_view(view)
    nodes = [("a", "A"), ("b", "B")]
    assert flowchart("Boundary", nodes, [("a", "b", "declared")] * 256)
    with pytest.raises(ValueError, match="relationship limit"):
        flowchart("Boundary", nodes, [("a", "b", "declared")] * 257)
    with pytest.raises(ValueError, match="Mermaid source"):
        flowchart("Boundary", [("a", "A" * 262_144)], [])


def test_stored_supersession_and_review_roles_remain_connected() -> None:
    source = record()
    object_rows(source["statements"])[1]["supersedes"] = ["statement-context"]
    source["reviews"] = [
        {
            "review_id": "review-synthetic",
            "review_type": "other",
            "reviewer_role_ids": ["role-reviewer"],
            "statement_ids": ["statement-queue"],
            "status": "planned",
        }
    ]
    view = project_actions(source, expected_fingerprint=fingerprint(source))
    relationships = object_rows(view["reading"]["relationships"])
    assert {
        "from_id": "statement-queue",
        "to_id": "statement-context",
        "meaning": "field supersedes",
    } in relationships
    assert {
        "from_id": "review-synthetic",
        "to_id": "statement-queue",
        "meaning": "field statement_ids",
    } in relationships
    assert {
        "from_id": "review-synthetic",
        "to_id": "role-reviewer",
        "meaning": "field reviewer_role_ids",
    } in relationships
    assert "provenance author_role_id" in view["mermaid"]


def test_committed_browser_fixture_is_an_exact_python_projection() -> None:
    path = (
        Path(__file__).parents[1]
        / "packages/mermaid-investigation-diagrams/examples/canonical/action_traceability.json"
    )
    value: object = json.loads(path.read_text(encoding="utf-8"))
    assert verify_view(value)


def test_replay_rejects_boolean_number_type_drift() -> None:
    source = record()
    view = project_actions(source, expected_fingerprint=fingerprint(source))
    view["reading"]["effectiveness_inferred_from_completion"] = 0
    assert not verify_view(view)


def test_empty_projection_and_container_limits_match_consumer() -> None:
    with pytest.raises(ValueError, match="at least one declared entity"):
        flowchart("Empty", [], [])
    source = record()
    object_rows(source["evidence"])[0]["redaction"] = {"synthetic_values": [None] * 32_768}
    assert verify_view(project_actions(source, expected_fingerprint=fingerprint(source)))
    object_rows(source["evidence"])[0]["redaction"] = {"synthetic_values": [None] * 32_769}
    with pytest.raises(ValueError, match="container exceeds element limit"):
        project_actions(source, expected_fingerprint=fingerprint(source))


def test_literal_colons_preserve_ampersands_through_mermaid_preprocessing() -> None:
    # Observed with both pinned native parsers; raw style-adjacent colons altered entities.
    assert (
        mermaid_label("factor: workstyle:plan&review") == "factor#58; workstyle#58;plan#38;review"
    )
