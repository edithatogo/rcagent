"""Semantic regressions for variable-depth exploratory Five Whys."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import COLLECTION_IDS, fingerprint
from tools.investigation_five_whys import project_five_whys, verify_five_whys_view
from tools.investigation_representations import mermaid_label
from tools.json_shapes import JsonObject, object_rows, require_object


def record() -> JsonObject:
    path = Path(__file__).parent / "fixtures/accimap/record.json"
    value: object = json.loads(path.read_text(encoding="utf-8"))
    return require_object(value, context="synthetic fixture")


def specification() -> JsonObject:
    questions: list[JsonObject] = [
        {
            "id": f"q{index}",
            "question": f"Why investigate synthetic condition {index}?",
            "statement_ids": ["statement-policy"] if index < 6 else [],
            "children": [f"q{index + 1}"] if index < 6 else [],
            "stop_reason": None if index < 6 else "Insufficient evidence for another why.",
        }
        for index in range(7)
    ]
    questions[0]["statement_ids"] = ["statement-availability", "statement-queue"]
    questions[0]["children"] = ["q1", "short"]
    questions[4]["statement_ids"] = ["statement-availability"]
    questions.append(
        {
            "id": "short",
            "question": "Why prefer the alternative account?",
            "statement_ids": ["statement-context"],
            "children": [],
            "stop_reason": "Competing account remains unresolved.",
        }
    )
    return {"schema_version": "five-whys-1", "roots": ["q0"], "questions": questions}


def test_seven_questions_shorter_branch_and_no_finding_promotion() -> None:
    source = record()
    object_rows(source["statements"])[2]["withdrawn"] = True
    spec = specification()
    before = deepcopy((source, spec))
    view = project_five_whys(source, spec, expected_fingerprint=fingerprint(source))
    assert (source, spec) == before
    assert view == project_five_whys(source, spec, expected_fingerprint=fingerprint(source))
    assert verify_five_whys_view(view)
    assert view["method"] == "five_whys"
    assert view["reading"]["method_spec"] == spec
    assert view["reading"]["canonical_record"] == source
    assert view["reading"]["findings_promoted"] is False
    assert view["reading"]["causal_effect_estimated"] is False
    for index in range(6):
        assert f'n{index} -. "further why question" .-> n{index + 1}' in view["mermaid"]
    assert 'n0 -. "further why question" .-> n7' in view["mermaid"]
    for marker in (
        "kind: hypothesis",
        "withdrawn: true",
        "review_state: reviewed",
        "declared contradicts",
        "provenance source_id",
        "Insufficient evidence for another why.",
        "Competing account remains unresolved.",
        "no supplied statement",
    ):
        assert mermaid_label(marker) in view["mermaid"]
    assert view["mermaid"].count("statement-policy #124; statements") == 1
    assert view["mermaid"].count('n0 -. "supplied statement"') == 2


@pytest.mark.parametrize(
    ("case", "pattern"),
    [
        ("duplicate_question", "duplicate question id"),
        ("duplicate_child", "children contains duplicate"),
        ("duplicate_statement", "statement_ids contains duplicate"),
        ("duplicate_root", "roots contains duplicate"),
        ("dangling_child", "children references an unknown"),
        ("dangling_root", "roots references an unknown"),
        ("cycle", "contains a cycle"),
        ("disconnected", "disconnected or internal roots"),
        ("internal_root", "disconnected or internal roots"),
        ("non_statement", "unknown or non-statement canonical ID"),
        ("unknown_statement", "unknown or non-statement canonical ID"),
        ("empty_roots", "at least one declared root"),
        ("leaf_without_stop", "leaf question must declare"),
        ("blank_stop", "stop_reason must be non-empty"),
        ("stop_with_children", "stopped question cannot have children"),
    ],
)
def test_invalid_question_topology_and_references_fail(case: str, pattern: str) -> None:
    source = record()
    spec = specification()
    questions = object_rows(spec["questions"])
    if case == "duplicate_question":
        questions[1]["id"] = "q0"
    elif case == "duplicate_child":
        questions[0]["children"] = ["q1", "q1"]
    elif case == "duplicate_statement":
        questions[0]["statement_ids"] = ["statement-policy", "statement-policy"]
    elif case == "duplicate_root":
        spec["roots"] = ["q0", "q0"]
    elif case == "dangling_child":
        questions[0]["children"] = ["missing"]
    elif case == "dangling_root":
        spec["roots"] = ["missing"]
    elif case == "cycle":
        questions[6].update(children=["q0"], stop_reason=None)
    elif case == "disconnected":
        spec["questions"] = [
            *questions,
            {
                "id": "orphan",
                "question": "Why is this unattached?",
                "statement_ids": [],
                "children": [],
                "stop_reason": "Unresolved.",
            },
        ]
    elif case == "internal_root":
        spec["roots"] = ["q1"]
    elif case == "non_statement":
        questions[0]["statement_ids"] = ["evidence-policy"]
    elif case == "unknown_statement":
        questions[0]["statement_ids"] = ["statement-missing"]
    elif case == "empty_roots":
        spec["roots"] = []
    elif case == "leaf_without_stop":
        questions[6]["stop_reason"] = None
    elif case == "blank_stop":
        questions[6]["stop_reason"] = " "
    elif case == "stop_with_children":
        questions[0]["stop_reason"] = "Stopped."
    with pytest.raises(ValueError, match=pattern):
        project_five_whys(source, spec, expected_fingerprint=fingerprint(source))


@pytest.mark.parametrize(
    ("field", "value", "pattern"),
    [
        ("schema_version", "five-whys-2", "unsupported Five Whys"),
        ("extra", True, "specification fields are invalid"),
        ("questions", [], "questions must be a nonempty"),
        ("questions", "q0", "questions must be a nonempty"),
        ("questions", ["q0"], "question must be a string-keyed object"),
        ("roots", "q0", "roots must be an array"),
    ],
)
def test_specification_shape_is_exact(field: str, value: object, pattern: str) -> None:
    source = record()
    spec = {**specification(), field: value}
    with pytest.raises(ValueError, match=pattern):
        project_five_whys(source, spec, expected_fingerprint=fingerprint(source))


def test_question_fields_and_statement_array_are_validated() -> None:
    source = record()
    spec = specification()
    object_rows(spec["questions"])[0]["approved_finding"] = True
    with pytest.raises(ValueError, match="question fields are invalid"):
        project_five_whys(source, spec, expected_fingerprint=fingerprint(source))
    spec = specification()
    object_rows(spec["questions"])[0]["statement_ids"] = "statement-policy"
    with pytest.raises(ValueError, match="statement_ids must be an array"):
        project_five_whys(source, spec, expected_fingerprint=fingerprint(source))


def test_multiple_roots_and_shared_followup_do_not_duplicate_statements() -> None:
    source = record()
    spec = specification()
    questions = object_rows(spec["questions"])
    questions[0]["children"] = ["q1"]
    questions[-1].update(children=["q1"], stop_reason=None)
    spec["roots"] = ["q0", "short"]
    view = project_five_whys(source, spec, expected_fingerprint=fingerprint(source))
    assert 'n0 -. "further why question" .-> n1' in view["mermaid"]
    assert 'n7 -. "further why question" .-> n1' in view["mermaid"]
    assert view["mermaid"].count("statement-policy #124; statements") == 1
    assert verify_five_whys_view(view)


def test_question_and_canonical_identity_namespaces_do_not_collide() -> None:
    source = record()
    spec: JsonObject = {
        "schema_version": "five-whys-1",
        "roots": ["statement-policy"],
        "questions": [
            {
                "id": "statement-policy",
                "question": "Why ask about this statement?",
                "statement_ids": ["statement-policy"],
                "children": [],
                "stop_reason": "Requires further evidence.",
            }
        ],
    }
    view = project_five_whys(source, spec, expected_fingerprint=fingerprint(source))
    assert "statement-policy #124; why question" in view["mermaid"]
    assert view["mermaid"].count("statement-policy #124; statements") == 1
    assert verify_five_whys_view(view)


def test_no_evidence_can_stop_explicitly_without_inventing_a_statement() -> None:
    source = record()
    for collection in COLLECTION_IDS:
        source[collection] = []
    source["relationships"] = []
    spec: JsonObject = {
        "schema_version": "five-whys-1",
        "roots": ["q0"],
        "questions": [
            {
                "id": "q0",
                "question": "Why did the synthetic event occur?",
                "statement_ids": [],
                "children": [],
                "stop_reason": "insufficient_evidence",
            }
        ],
    }
    view = project_five_whys(source, spec, expected_fingerprint=fingerprint(source))
    assert "no supplied statement" in view["mermaid"]
    assert mermaid_label("declared stop: insufficient_evidence") in view["mermaid"]
    assert 'n1["' not in view["mermaid"]
    assert verify_five_whys_view(view)
    object_rows(spec["questions"])[0]["stop_reason"] = "Investigation complete."
    with pytest.raises(ValueError, match="empty canonical context requires insufficient_evidence"):
        project_five_whys(source, spec, expected_fingerprint=fingerprint(source))


def test_question_nodes_share_the_existing_total_graph_budget() -> None:
    source = record()
    spec = specification()
    spec["questions"] = [
        {
            "id": f"q{index}",
            "question": "Why is the evidence incomplete?",
            "statement_ids": [],
            "children": [],
            "stop_reason": "Insufficient evidence.",
        }
        for index in range(160)
    ]
    spec["roots"] = [f"q{index}" for index in range(160)]
    with pytest.raises(ValueError, match="shared node limit"):
        project_five_whys(source, spec, expected_fingerprint=fingerprint(source))


def test_source_revision_and_data_admission_are_reused() -> None:
    source = record()
    expected = fingerprint(source)
    source["version"] = 2
    with pytest.raises(ValueError, match="record fingerprint mismatch"):
        project_five_whys(source, specification(), expected_fingerprint=expected)
    with pytest.raises(ValueError, match="only generated_synthetic"):
        project_five_whys(
            source,
            specification(),
            expected_fingerprint=fingerprint(source),
            data_class="clinical",
        )


def test_replay_rejects_changed_method_source_and_json_types() -> None:
    source = record()
    original = project_five_whys(source, specification(), expected_fingerprint=fingerprint(source))
    for field, value in (
        ("method", "action_traceability"),
        ("profile", "changed"),
        ("mermaid", "changed"),
        ("data_class", "clinical"),
        ("schema_version", "other"),
        ("extra", "unsupported"),
    ):
        changed: JsonObject = {**original, field: value}
        changed["view_fingerprint"] = fingerprint(
            {
                key: item
                for key, item in changed.items()
                if key not in {"reading", "view_fingerprint"}
            }
        )
        assert not verify_five_whys_view(changed)
    changed = deepcopy(dict(original))
    require_object(changed["reading"], context="reading")["findings_promoted"] = 0
    assert not verify_five_whys_view(changed)
    changed = deepcopy(dict(original))
    reading = require_object(changed["reading"], context="reading")
    spec = require_object(reading["method_spec"], context="method_spec")
    object_rows(spec["questions"])[0]["question"] = "A different question?"
    assert not verify_five_whys_view(changed)
    assert not verify_five_whys_view(None)
    assert not verify_five_whys_view({})


def test_committed_browser_fixture_replays_with_long_question_and_terminal_branches() -> None:
    path = (
        Path(__file__).parents[1]
        / "packages/mermaid-investigation-diagrams/examples/canonical/five_whys.json"
    )
    value: object = json.loads(path.read_text(encoding="utf-8"))
    view = require_object(value, context="browser fixture")
    assert verify_five_whys_view(view)
    reading = require_object(view["reading"], context="reading")
    spec = require_object(reading["method_spec"], context="method specification")
    questions = object_rows(spec["questions"])
    assert len(str(questions[0]["question"])) > 250
    assert len(questions) == 8
    assert [row["id"] for row in questions if row["stop_reason"] is not None] == ["q6", "short"]
