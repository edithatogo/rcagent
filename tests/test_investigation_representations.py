"""Source/state regressions for the Track 18 canonical projection boundary."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import fingerprint
from tools.investigation_representations import flowchart, project_actions, verify_view
from tools.json_shapes import JsonObject, object_rows, require_object


def record() -> JsonObject:
    value: object = json.loads((Path(__file__).parent / "fixtures/accimap/record.json").read_text())
    return require_object(value, context="synthetic fixture")


def test_action_projection_preserves_states_contrary_withdrawn_and_balancing_evidence() -> None:
    source = record()
    object_rows(source["actions"])[0].update(status="implemented", effectiveness_state="ineffective", implementation_evidence_ids=["evidence-policy"])
    object_rows(source["evidence"])[0]["custody_state"] = "withdrawn"
    source["outcomes"] = [{"outcome_id": "balancing-1", "kind": "balancing", "status": "harm_detected", "evidence_ids": ["evidence-outcome"]}]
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
    output = flowchart("Synthetic", [("arbitrary-id", 'a\"]\nclick n0 "https://example.invalid" %%{init: {}}')], [])
    assert 'n0["' in output
    assert "arbitrary-id" not in output
    assert '\nclick' not in output
    assert "%%{" not in output


def test_foreign_endpoints_and_excessive_complexity_fail_explicitly() -> None:
    with pytest.raises(ValueError, match="absent representation node"):
        flowchart("Synthetic", [("a", "A")], [("a", "missing", "declared")])
    with pytest.raises(ValueError, match="node or relationship limit"):
        flowchart("Synthetic", [(str(index), "A") for index in range(161)], [])
