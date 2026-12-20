"""Canonical identity, assessment and replay regressions for the Yorkshire checklist."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_yorkshire import GROUPS, project_yorkshire, verify_yorkshire_view
from tools.json_shapes import JsonObject, is_array, object_rows, require_object


def fixture() -> tuple[JsonObject, JsonObject]:
    """Original synthetic mapping with disagreement, missingness and one unclassified factor."""
    path = Path(__file__).parent / "fixtures/accimap/record.json"
    value: object = json.loads(path.read_text(encoding="utf-8"))
    source = require_object(value, context="synthetic fixture")
    object_rows(source["statements"])[2]["withdrawn"] = True
    object_rows(source["evidence"])[3]["custody_state"] = "withdrawn"
    object_rows(source["sources"])[3].update(screening_state="excluded", late=True)
    object_rows(source["factors"])[3]["status"] = "rejected"
    spec: JsonObject = {
        "schema_version": "yorkshire-checklist-1",
        "problem_statement_id": "statement-outcome",
        "factor_ids": ["factor-availability", "factor-context"],
        "memberships": [
            {
                "factor_id": "factor-availability",
                "category_id": "team_factors",
                "basis_statement_ids": ["statement-availability"],
            },
            {
                "factor_id": "factor-availability",
                "category_id": "verbal_written_communication",
                "basis_statement_ids": ["statement-availability", "statement-context"],
            },
        ],
        "assessments": [
            {
                "category_id": "team_factors",
                "author_role_id": "role-facilitator",
                "state": "yes",
                "basis_statement_ids": ["statement-queue"],
                "uncertainty": "Supplied interpretation; causal contribution has not been demonstrated.",
            },
            {
                "category_id": "team_factors",
                "author_role_id": "role-reviewer",
                "state": "no",
                "basis_statement_ids": ["statement-context"],
                "uncertainty": "An alternative account remains unresolved.",
            },
            {
                "category_id": "task_characteristics",
                "author_role_id": "role-owner",
                "state": "maybe",
                "basis_statement_ids": ["statement-availability"],
            },
            {
                "category_id": "patient_factors",
                "author_role_id": "role-owner",
                "state": "unassessed",
                "basis_statement_ids": [],
            },
            {
                "category_id": "physical_environment",
                "author_role_id": "role-facilitator",
                "state": "no",
                "basis_statement_ids": [],
            },
        ],
    }
    return source, spec


def bounded_fixture(count: int) -> tuple[JsonObject, JsonObject]:
    source, _ = fixture()
    identifiers = [f"factor-{index:03d}" for index in range(count)]
    source["factors"] = [
        {
            "factor_id": identifier,
            "kind": "contributory",
            "statement_id": "statement-queue",
            "status": "candidate",
        }
        for identifier in identifiers
    ]
    spec: JsonObject = {
        "schema_version": "yorkshire-checklist-1",
        "problem_statement_id": "statement-outcome",
        "factor_ids": identifiers,
        "memberships": [
            {"factor_id": identifier, "category_id": "team_factors"} for identifier in identifiers
        ],
    }
    return source, spec


def rehash(view: JsonObject) -> JsonObject:
    """Make altered transport checksums consistent; semantic replay must still reject it."""
    view["reading_json"] = canonical_bytes(view["reading"]).decode("utf-8")
    view["view_fingerprint"] = fingerprint(
        {key: value for key, value in view.items() if key not in {"reading", "view_fingerprint"}}
    )
    return view


def test_fixed_profile_single_factor_identity_repeated_mappings_and_unclassified() -> None:
    source, spec = fixture()
    before = deepcopy((source, spec))
    view = project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    assert (source, spec) == before
    assert view == project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    assert verify_yorkshire_view(view)
    reading = view["reading"]
    assert reading["canonical_record"] == source
    assert reading["method_spec"] == spec
    assert reading["unique_factor_count"] == 2
    assert reading["placement_count"] == 2
    assert reading["classified_factor_count"] == 1
    assert reading["unclassified_factor_ids"] == ["factor-context"]
    assert reading["findings_promoted"] is False
    assert reading["causal_effect_estimated"] is False
    bindings = object_rows(reading["bindings"])
    assert [binding["id"] for binding in bindings] == [f"n{index}" for index in range(24)]
    groups = [binding for binding in bindings if binding["kind"] == "group"]
    categories = [binding for binding in bindings if binding["kind"] == "category"]
    factors = [binding for binding in bindings if binding["kind"] == "factor"]
    assert len(groups) == 5
    assert len(categories) == 15
    assert [binding["category_id"] for binding in categories] == [
        category_id for _, _, category_rows in GROUPS for category_id, _ in category_rows
    ]
    assert [binding["canonical_id"] for binding in factors] == [
        "factor-availability",
        "factor-context",
    ]
    links = object_rows(reading["relationships"])
    outgoing = [row for row in links if row["from_id"] == factors[0]["id"]]
    assert len(outgoing) == 2
    targets = {binding["id"]: binding["category_id"] for binding in categories}
    assert {targets[row["to_id"]] for row in outgoing} == {
        "team_factors",
        "verbal_written_communication",
    }
    assert outgoing[0]["basis_statement_ids"] == ["statement-availability"]
    assert outgoing[1]["basis_statement_ids"] == ["statement-availability", "statement-context"]
    label = str(factors[0]["display_label"])
    assert label.count("supplied placement basis: statement-availability") == 1
    for marker in (
        "kind: hypothesis",
        "withdrawn: true",
        "custody_state: withdrawn",
        "source screening_state: excluded",
        "source late: true",
        "declared contradicts",
        "review_state: reviewed",
        "Simulation accounts conflict",
    ):
        assert marker in label
    assert "status: rejected" in str(factors[1]["display_label"])
    assert view["mermaid"].count(str(factors[0]["id"]) + '["') == 1
    assert "no supplied category mapping" in view["mermaid"]
    profile = require_object(reading["source_profile"], context="source profile")
    assert profile["publisher_version"] is None
    assert profile["publication_date"] is None
    assert profile["snapshot_date"] == "2026-12-20"
    assert "licence variant" in str(profile["rights_notice"])


def test_attributed_assessments_do_not_collapse_conflict_or_turn_missing_into_no() -> None:
    source, spec = fixture()
    view = project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    reading = view["reading"]
    categories = {
        str(row["category_id"]): str(row["display_label"])
        for row in object_rows(reading["bindings"])
        if row["kind"] == "category"
    }
    assert reading["assessment_count"] == 5
    assert reading["differing_assessment_category_ids"] == ["team_factors"]
    team = categories["team_factors"]
    assert "Supplied assessment yes; attributed to | role-facilitator" in team
    assert "Supplied assessment no; attributed to | role-reviewer" in team
    assert "different supplied assessments; no combined judgement" in team
    assert "An alternative account remains unresolved." in team
    assert "Supplied assessment basis | statement-context" in team
    assert "Supplied assessment maybe" in categories["task_characteristics"]
    assert "withdrawn: true" in categories["task_characteristics"]
    assert (
        "Supplied assessment unassessed; attributed to | role-owner"
        in categories["patient_factors"]
    )
    assert "no assessment basis supplied" in categories["patient_factors"]
    assert (
        "Supplied assessment no; attributed to | role-facilitator"
        in categories["physical_environment"]
    )
    assert "no assessment basis supplied" in categories["physical_environment"]
    assert "unassessed: no assessment supplied" in categories["verbal_written_communication"]
    assert "Supplied assessment yes" not in categories["verbal_written_communication"]
    missing = reading["missing_assessment_category_ids"]
    assert is_array(missing)
    assert len(missing) == 11
    assert "verbal_written_communication" in missing
    assert "physical_environment" not in missing
    assert "patient_factors" not in missing


def test_multiple_mappings_count_one_factor_and_identical_responses_remain_attributed() -> None:
    source, spec = fixture()
    spec["factor_ids"] = ["factor-availability"]
    assessments = object_rows(spec["assessments"])
    assessments[1]["state"] = "yes"
    view = project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    assert view["reading"]["unique_factor_count"] == 1
    assert view["reading"]["placement_count"] == 2
    assert view["reading"]["unclassified_factor_ids"] == []
    assert view["reading"]["differing_assessment_category_ids"] == []
    category = next(
        row
        for row in object_rows(view["reading"]["bindings"])
        if row["category_id"] == "team_factors"
    )
    assert str(category["display_label"]).count("Supplied assessment yes; attributed to") == 2


@pytest.mark.parametrize(
    ("case", "pattern"),
    [
        ("unknown_problem", "canonical statements reference"),
        ("wrong_problem_type", "canonical statements reference"),
        ("unknown_factor", "canonical factors reference"),
        ("wrong_factor_type", "canonical factors reference"),
        ("duplicate_factor", "factor_ids contains duplicate"),
        ("unselected_factor", "unselected factor"),
        ("foreign_category", "unknown category"),
        ("group_as_category", "unknown category"),
        ("duplicate_membership", "duplicate factor-to-category"),
        ("membership_wrong_basis", "canonical statements reference"),
        ("assessment_wrong_basis", "canonical statements reference"),
        ("duplicate_basis", "basis_statement_ids contains duplicate"),
        ("wrong_author_type", "canonical roles reference"),
        ("unknown_author", "canonical roles reference"),
        ("duplicate_assessment", "same category and author"),
        ("blank_uncertainty", "assessment uncertainty must be non-empty"),
        ("invented_parent", "membership fields are invalid"),
    ],
)
def test_unknown_wrong_type_duplicate_and_arbitrary_graph_inputs_fail(
    case: str, pattern: str
) -> None:
    source, spec = fixture()
    memberships = object_rows(spec["memberships"])
    assessments = object_rows(spec["assessments"])
    if case == "unknown_problem":
        spec["problem_statement_id"] = "missing"
    elif case == "wrong_problem_type":
        spec["problem_statement_id"] = "factor-availability"
    elif case == "unknown_factor":
        spec["factor_ids"] = ["missing"]
    elif case == "wrong_factor_type":
        spec["factor_ids"] = ["statement-availability"]
    elif case == "duplicate_factor":
        spec["factor_ids"] = ["factor-availability", "factor-availability"]
    elif case == "unselected_factor":
        memberships[0]["factor_id"] = "factor-policy"
    elif case == "foreign_category":
        memberships[0]["category_id"] = "active_failures"
    elif case == "group_as_category":
        memberships[0]["category_id"] = "situational"
    elif case == "duplicate_membership":
        spec["memberships"] = [*memberships, deepcopy(memberships[0])]
    elif case == "membership_wrong_basis":
        memberships[0]["basis_statement_ids"] = ["evidence-availability"]
    elif case == "assessment_wrong_basis":
        assessments[0]["basis_statement_ids"] = ["evidence-policy"]
    elif case == "duplicate_basis":
        memberships[0]["basis_statement_ids"] = ["statement-queue", "statement-queue"]
    elif case == "wrong_author_type":
        assessments[0]["author_role_id"] = "statement-policy"
    elif case == "unknown_author":
        assessments[0]["author_role_id"] = "missing"
    elif case == "duplicate_assessment":
        assessments[1]["author_role_id"] = "role-facilitator"
    elif case == "blank_uncertainty":
        assessments[0]["uncertainty"] = " "
    elif case == "invented_parent":
        memberships[0]["parent_factor_id"] = "factor-availability"
    with pytest.raises(ValueError, match=pattern):
        project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))


@pytest.mark.parametrize(
    ("field", "value", "pattern"),
    [
        ("schema_version", "research-2012", "unsupported Yorkshire"),
        ("categories", [], "specification fields are invalid"),
        ("edges", [{"from_id": "x", "to_id": "x"}], "specification fields are invalid"),
        ("factor_ids", "factor-availability", "factor_ids must be an array"),
        ("memberships", "not an array", "memberships must be a bounded array"),
        ("memberships", ["factor-availability"], "membership must be a string-keyed object"),
        ("memberships", [{"factor_id": "factor-availability"}], "membership fields are invalid"),
        ("assessments", "not an array", "assessments must be a bounded array"),
        ("assessments", ["team_factors"], "assessment must be a string-keyed object"),
    ],
)
def test_exact_specification_shapes(field: str, value: object, pattern: str) -> None:
    source, spec = fixture()
    spec[field] = value
    with pytest.raises(ValueError, match=pattern):
        project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))


@pytest.mark.parametrize("field", ["category_id", "author_role_id", "state", "basis_statement_ids"])
def test_incomplete_attributed_assessment_fails(field: str) -> None:
    source, spec = fixture()
    object_rows(spec["assessments"])[0].pop(field)
    with pytest.raises(ValueError, match="assessment fields are invalid or incomplete"):
        project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))


@pytest.mark.parametrize("state", [None, False, 0, "Yes", "unknown"])
def test_absence_boolean_and_unrecognised_response_are_not_treated_as_no(state: object) -> None:
    source, spec = fixture()
    object_rows(spec["assessments"])[0]["state"] = state
    with pytest.raises(ValueError, match="assessment state must be yes, maybe, no or unassessed"):
        project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))


def test_empty_selection_preserves_every_category_and_optional_input_identity() -> None:
    source, spec = fixture()
    spec["factor_ids"] = []
    spec["memberships"] = []
    spec.pop("assessments")
    view = project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    assert view["reading"]["unique_factor_count"] == 0
    assert view["reading"]["placement_count"] == 0
    assert len(object_rows(view["reading"]["bindings"])) == 21
    missing = view["reading"]["missing_assessment_category_ids"]
    assert is_array(missing)
    assert len(missing) == 15
    assert view["reading"]["assessment_count"] == 0
    spec["assessments"] = []
    explicit = project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    assert view["mermaid"] == explicit["mermaid"]
    assert view["input_fingerprint"] != explicit["input_fingerprint"]
    assert verify_yorkshire_view(explicit)


def test_node_and_relationship_limits_are_measured_on_the_actual_display_graph() -> None:
    source, spec = bounded_fixture(139)
    maximum = project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    assert len(object_rows(maximum["reading"]["bindings"])) == 160
    source, spec = bounded_fixture(140)
    with pytest.raises(ValueError, match="shared node or relationship limit"):
        project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    source, spec = bounded_fixture(16)
    category_ids = [category_id for _, _, categories in GROUPS for category_id, _ in categories]
    all_mappings: list[JsonObject] = [
        {"factor_id": row["factor_id"], "category_id": category_id}
        for row in object_rows(source["factors"])
        for category_id in category_ids
    ]
    spec["memberships"] = all_mappings[:236]
    maximum = project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    assert len(object_rows(maximum["reading"]["relationships"])) == 256
    spec["memberships"] = all_mappings[:237]
    with pytest.raises(ValueError, match="shared node or relationship limit"):
        project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))


def test_literal_labels_full_text_and_bounded_source_reuse_shared_guards() -> None:
    source, spec = fixture()
    payload = 'workstyle:plan&review "]\nclick n0; %%{init: {}}'
    object_rows(spec["assessments"])[0]["uncertainty"] = payload
    view = project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    assert "workstyle#58;plan#38;review" in view["mermaid"]
    assert "\nclick" not in view["mermaid"]
    assert "%%{" not in view["mermaid"]
    assert payload in str(
        next(
            row["display_label"]
            for row in object_rows(view["reading"]["bindings"])
            if row["category_id"] == "team_factors"
        )
    )
    object_rows(spec["assessments"])[0]["uncertainty"] = "x" * 4096
    with pytest.raises(ValueError, match="display label must be non-empty bounded text"):
        project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    source, spec = bounded_fixture(16)
    object_rows(source["statements"])[1]["text"] = "🧪" * 3000
    with pytest.raises(ValueError, match="Mermaid source exceeds"):
        project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))


def test_replay_rejects_rehashed_states_labels_profile_and_graph_tampering() -> None:
    source, spec = fixture()
    original = project_yorkshire(source, spec, expected_fingerprint=fingerprint(source))
    for field, value in (
        ("method", "other"),
        ("profile", "research-2012"),
        ("schema_version", "other"),
        ("data_class", "clinical"),
        ("mermaid", "flowchart TB\n"),
        ("extra", "unsupported"),
    ):
        changed: JsonObject = {**original, field: value}
        assert not verify_yorkshire_view(rehash(changed))
    reading_changes: JsonObject = {
        "causal_effect_estimated": 0,
        "unique_factor_count": 99,
        "differing_assessment_category_ids": [],
    }
    for field, value in reading_changes.items():
        changed = deepcopy(dict(original))
        require_object(changed["reading"], context="reading")[field] = value
        assert not verify_yorkshire_view(rehash(changed))
    changed = deepcopy(dict(original))
    reading = require_object(changed["reading"], context="reading")
    require_object(reading["source_profile"], context="source profile")["publisher_version"] = (
        "2022"
    )
    assert not verify_yorkshire_view(rehash(changed))
    changed = deepcopy(dict(original))
    reading = require_object(changed["reading"], context="reading")
    object_rows(reading["bindings"])[2]["display_label"] = "All reviewers said yes"
    assert not verify_yorkshire_view(rehash(changed))
    changed = deepcopy(dict(original))
    reading = require_object(changed["reading"], context="reading")
    object_rows(reading["relationships"])[-1]["meaning"] = "demonstrated cause"
    assert not verify_yorkshire_view(rehash(changed))
    assert not verify_yorkshire_view(None)
    assert not verify_yorkshire_view({})


def test_source_revision_and_data_admission_remain_shared_and_input_is_detached() -> None:
    source, spec = fixture()
    expected_hash = fingerprint(source)
    view = project_yorkshire(source, spec, expected_fingerprint=expected_hash)
    source["version"] = 2
    object_rows(spec["assessments"])[0]["state"] = "no"
    assert verify_yorkshire_view(view)
    with pytest.raises(ValueError, match="record fingerprint mismatch"):
        project_yorkshire(source, spec, expected_fingerprint=expected_hash)
    with pytest.raises(ValueError, match="only generated_synthetic"):
        project_yorkshire(
            source, spec, expected_fingerprint=fingerprint(source), data_class="clinical"
        )


def test_committed_browser_fixture_is_an_exact_python_projection_with_required_negative_controls() -> (
    None
):
    path = (
        Path(__file__).parents[1]
        / "packages/mermaid-investigation-diagrams/examples/canonical/yorkshire.json"
    )
    value: object = json.loads(path.read_text(encoding="utf-8"))
    view = require_object(value, context="Yorkshire browser fixture")
    assert verify_yorkshire_view(view)
    reading = require_object(view["reading"], context="reading")
    assert reading["unique_factor_count"] == 2
    assert reading["placement_count"] == 2
    assert reading["classified_factor_count"] == 1
    assert reading["unclassified_factor_ids"] == ["factor-context"]
    assert reading["differing_assessment_category_ids"] == ["team_factors"]
    assert reading["missing_assessment_category_ids"]
    assert len([row for row in object_rows(reading["bindings"]) if row["kind"] == "category"]) == 15
