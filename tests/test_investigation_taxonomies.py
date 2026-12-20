"""Original FAA taxonomy, attributed mapping and non-promotion regressions."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_taxonomies import HFACS_PROFILE, project_hfacs, verify_hfacs_view
from tools.json_shapes import JsonObject, is_array, object_rows, require_object

# Independent transcription of the original report's Figures 2-5, not imported
# from the implementation. Later physical/technological-environment leaves differ.
EXPECTED_HIERARCHY: dict[str, tuple[str, str | None, str]] = {
    "unsafe_acts": ("Unsafe Acts", None, "level"),
    "errors": ("Errors", "unsafe_acts", "group"),
    "decision_errors": ("Decision Errors", "errors", "category"),
    "skill_based_errors": ("Skill-Based Errors", "errors", "category"),
    "perceptual_errors": ("Perceptual Errors", "errors", "category"),
    "violations": ("Violations", "unsafe_acts", "group"),
    "routine": ("Routine", "violations", "category"),
    "exceptional": ("Exceptional", "violations", "category"),
    "preconditions_for_unsafe_acts": ("Preconditions for Unsafe Acts", None, "level"),
    "substandard_conditions_of_operators": (
        "Substandard Conditions of Operators",
        "preconditions_for_unsafe_acts",
        "group",
    ),
    "adverse_mental_states": (
        "Adverse Mental States",
        "substandard_conditions_of_operators",
        "category",
    ),
    "adverse_physiological_states": (
        "Adverse Physiological States",
        "substandard_conditions_of_operators",
        "category",
    ),
    "physical_mental_limitations": (
        "Physical/Mental Limitations",
        "substandard_conditions_of_operators",
        "category",
    ),
    "substandard_practices_of_operators": (
        "Substandard Practices of Operators",
        "preconditions_for_unsafe_acts",
        "group",
    ),
    "crew_resource_mismanagement": (
        "Crew Resource Mismanagement",
        "substandard_practices_of_operators",
        "category",
    ),
    "personal_readiness": ("Personal Readiness", "substandard_practices_of_operators", "category"),
    "unsafe_supervision": ("Unsafe Supervision", None, "level"),
    "inadequate_supervision": ("Inadequate Supervision", "unsafe_supervision", "category"),
    "planned_inappropriate_operations": (
        "Planned Inappropriate Operations",
        "unsafe_supervision",
        "category",
    ),
    "failed_to_correct_problem": ("Failed to Correct Problem", "unsafe_supervision", "category"),
    "supervisory_violations": ("Supervisory Violations", "unsafe_supervision", "category"),
    "organizational_influences": ("Organizational Influences", None, "level"),
    "resource_management": ("Resource Management", "organizational_influences", "category"),
    "organizational_climate": ("Organizational Climate", "organizational_influences", "category"),
    "organizational_process": ("Organizational Process", "organizational_influences", "category"),
}


def fixture() -> tuple[JsonObject, JsonObject]:
    """Synthetic multi-level mappings, ambiguity, abstention and an unmapped observed act."""
    source = require_object(
        json.loads((Path(__file__).parent / "fixtures/accimap/record.json").read_text("utf-8")),
        context="original synthetic record",
    )
    object_rows(source["statements"])[2]["withdrawn"] = True
    object_rows(source["evidence"])[3]["custody_state"] = "withdrawn"
    object_rows(source["sources"])[3].update(screening_state="excluded", late=True)
    object_rows(source["factors"])[3]["status"] = "rejected"
    spec: JsonObject = {
        "schema_version": "hfacs-faa-2000-1",
        "problem_statement_id": "statement-outcome",
        "factor_ids": ["factor-availability", "factor-policy", "factor-context", "factor-queue"],
        "mappings": [
            {
                "factor_id": "factor-availability",
                "category_id": "crew_resource_mismanagement",
                "author_role_id": "role-facilitator",
                "disposition": "candidate",
                "basis_statement_ids": ["statement-availability"],
                "uncertainty": "Synthetic field factor: workstyle:plan&review; mapping is tentative.",
            },
            {
                "factor_id": "factor-availability",
                "category_id": "resource_management",
                "author_role_id": "role-facilitator",
                "disposition": "ambiguous",
                "basis_statement_ids": ["statement-context"],
                "uncertainty": "The relevant level remains unresolved in the supplied accounts.",
            },
            {
                "factor_id": "factor-availability",
                "category_id": "resource_management",
                "author_role_id": "role-reviewer",
                "disposition": "candidate",
                "basis_statement_ids": [],
            },
            {
                "factor_id": "factor-policy",
                "category_id": "inadequate_supervision",
                "author_role_id": "role-facilitator",
                "disposition": "candidate",
                "basis_statement_ids": ["statement-policy"],
            },
            {
                "factor_id": "factor-policy",
                "category_id": "organizational_process",
                "author_role_id": "role-reviewer",
                "disposition": "candidate",
                "basis_statement_ids": ["statement-policy"],
            },
            {
                "factor_id": "factor-context",
                "category_id": None,
                "author_role_id": "role-owner",
                "disposition": "not_classifiable",
                "basis_statement_ids": [],
                "uncertainty": "The supplied account does not support a category selection.",
            },
        ],
    }
    return source, spec


def _project(source: JsonObject, spec: JsonObject) -> JsonObject:
    return dict(project_hfacs(source, spec, expected_fingerprint=fingerprint(source)))


def _reading(view: JsonObject) -> JsonObject:
    return require_object(view["reading"], context="reading")


def _mappings(spec: JsonObject) -> list[JsonObject]:
    return object_rows(spec["mappings"])


def _rehash(view: JsonObject) -> JsonObject:
    view["reading_json"] = canonical_bytes(view["reading"]).decode("utf-8")
    view["view_fingerprint"] = fingerprint(
        {key: value for key, value in view.items() if key not in {"reading", "view_fingerprint"}}
    )
    return view


def _bounded_fixture(count: int) -> tuple[JsonObject, JsonObject]:
    source, spec = fixture()
    identifiers = [f"factor-{index:03d}" for index in range(count)]
    source["factors"] = [
        {
            "factor_id": identity,
            "kind": "contributory",
            "statement_id": "statement-queue",
            "status": "candidate",
        }
        for identity in identifiers
    ]
    spec["factor_ids"] = identifiers
    spec["mappings"] = [
        {
            "factor_id": identity,
            "category_id": "decision_errors",
            "author_role_id": "role-facilitator",
            "disposition": "candidate",
            "basis_statement_ids": [],
        }
        for identity in identifiers
    ]
    return source, spec


def test_fixed_2000_tree_has_exact_four_levels_four_groups_and_seventeen_leaves() -> None:
    source, spec = fixture()
    view = _project(source, spec)
    reading = _reading(view)
    assert view["method"] == "hfacs"
    assert view["profile"] == HFACS_PROFILE == "hfacs-faa-2000-taxonomy-1"
    bindings = object_rows(reading["bindings"])
    fixed = [row for row in bindings if row["taxonomy_id"] is not None]
    assert len([row for row in fixed if row["kind"] == "level"]) == 4
    assert len([row for row in fixed if row["kind"] == "group"]) == 4
    assert len([row for row in fixed if row["kind"] == "category"]) == 17
    assert [row["taxonomy_id"] for row in fixed] == list(EXPECTED_HIERARCHY)
    node_ids = {str(row["taxonomy_id"]): row["id"] for row in fixed}
    problem = next(row for row in bindings if row["kind"] == "problem")
    relationships = object_rows(reading["relationships"])
    fixed_edges = [row for row in relationships if row["kind"] == "fixed_hierarchy"]
    assert len(fixed_edges) == 25
    for node in fixed:
        identity = str(node["taxonomy_id"])
        label, parent, kind = EXPECTED_HIERARCHY[identity]
        assert node["kind"] == kind
        assert "taxonomy " + kind + ": " + label + "; source label, not a finding" in str(
            node["display_label"]
        )
        target = problem["id"] if parent is None else node_ids[parent]
        assert node["parent_id"] == target
        assert any(
            edge["from_id"] == node["id"] and edge["to_id"] == target for edge in fixed_edges
        )
    profile = require_object(reading["source_profile"], context="source profile")
    assert profile["report_number"] == "DOT/FAA/AM-00/7"
    assert profile["publication_date"] == "2000-02"
    assert profile["source_figures"] == [2, 3, 4, 5]
    assert "later commercial" in str(profile["rights_scope"])
    assert verify_hfacs_view(view)


def test_many_mappings_keep_one_factor_and_separate_attributed_ambiguity_and_missingness() -> None:
    source, spec = fixture()
    original = deepcopy((source, spec))
    view = _project(source, spec)
    assert (source, spec) == original
    assert view == _project(source, spec)
    reading = _reading(view)
    assert reading["canonical_record"] == source
    assert reading["method_spec"] == spec
    assert reading["unique_factor_count"] == 4
    assert reading["mapping_count"] == 6
    assert reading["placement_count"] == 5
    assert reading["mapped_factor_count"] == 2
    assert reading["not_classifiable_mapping_count"] == 1
    assert reading["ambiguous_mapping_count"] == 1
    assert reading["unmapped_factor_ids"] == ["factor-queue"]
    assert reading["unclassified_factor_ids"] == ["factor-context", "factor-queue"]
    assert reading["not_classifiable_factor_ids"] == ["factor-context"]
    assert reading["ambiguous_factor_ids"] == ["factor-availability"]
    assert reading["ambiguity_inferred_from_multiple_mappings"] is False
    unused = reading["unmapped_category_ids"]
    assert is_array(unused)
    assert len(unused) == 13
    bindings = object_rows(reading["bindings"])
    factors = [row for row in bindings if row["kind"] == "factor"]
    assert len(factors) == 4
    assert len({row["canonical_id"] for row in factors}) == 4
    assert len(bindings) == 31
    relationships = object_rows(reading["relationships"])
    assert len(relationships) == 33
    factor_node = next(row for row in factors if row["canonical_id"] == "factor-availability")
    outgoing = [row for row in relationships if row["from_id"] == factor_node["id"]]
    assert len(outgoing) == 3
    repeated_category = [row for row in outgoing if row["category_id"] == "resource_management"]
    assert len(repeated_category) == 2
    assert {row["author_role_id"] for row in repeated_category} == {
        "role-facilitator",
        "role-reviewer",
    }
    assert {row["disposition"] for row in repeated_category} == {"candidate", "ambiguous"}
    assert repeated_category[0]["to_id"] == repeated_category[1]["to_id"]
    assert "factor-policy" not in str(reading["ambiguous_factor_ids"])
    meanings = "\n".join(str(row["meaning"]) for row in relationships)
    for marker in (
        "unsupported declaration",
        "Supplied not_classifiable reason:",
        "no mapping supplied; no attributed not_classifiable declaration",
        "role-facilitator",
        "role-reviewer",
        "Supplied uncertainty:",
        "The relevant level remains unresolved",
    ):
        assert marker in meanings


def test_source_states_are_complete_and_an_observed_act_never_creates_a_violation_mapping() -> None:
    source, spec = fixture()
    view = _project(source, spec)
    reading = _reading(view)
    bindings = object_rows(reading["bindings"])
    labels = "\n".join(str(row["display_label"]) for row in bindings)
    meanings = "\n".join(str(row["meaning"]) for row in object_rows(reading["relationships"]))
    for marker in (
        "kind: hypothesis",
        "withdrawn: true",
        "custody_state: withdrawn",
        "source screening_state: excluded",
        "source late: true",
        "declared contradicts",
        "review_state: reviewed",
        "status: rejected",
        "status: accepted",
        "canonical review is not HFACS approval",
    ):
        assert marker in labels
    assert "Supplied mapping basis" in meanings
    factors = {row["canonical_id"]: row["id"] for row in bindings if row["kind"] == "factor"}
    outgoing = [
        row
        for row in object_rows(reading["relationships"])
        if row["from_id"] == factors["factor-queue"]
    ]
    assert len(outgoing) == 1
    assert outgoing[0]["kind"] == "missing_mapping"
    assert outgoing[0]["category_id"] is None
    assert not any(
        row["category_id"] in {"routine", "exceptional", "supervisory_violations"}
        for row in object_rows(reading["relationships"])
        if row["kind"] == "mapping"
    )
    assert (
        next(
            row
            for row in object_rows(source["statements"])
            if row["statement_id"] == "statement-queue"
        )["kind"]
        == "observed_fact"
    )
    for key in (
        "findings_promoted",
        "causal_effect_estimated",
        "violation_inferred",
        "responsibility_inferred",
        "diagnosis_inferred",
        "method_approval_inferred",
    ):
        assert reading[key] is False


def test_supplied_violation_category_stays_a_candidate_and_abstention_can_coexist() -> None:
    source, spec = fixture()
    spec["mappings"] = [
        {
            "factor_id": "factor-queue",
            "category_id": "routine",
            "author_role_id": "role-facilitator",
            "disposition": "candidate",
            "basis_statement_ids": ["statement-queue"],
            "uncertainty": "Deliberate conduct has not been established.",
        },
        {
            "factor_id": "factor-queue",
            "category_id": None,
            "author_role_id": "role-reviewer",
            "disposition": "not_classifiable",
            "basis_statement_ids": [],
            "uncertainty": "An observed act alone does not support a violation classification.",
        },
    ]
    view = _project(source, spec)
    reading = _reading(view)
    assert reading["mapped_factor_count"] == 1
    assert reading["not_classifiable_factor_ids"] == ["factor-queue"]
    assert "factor-queue" not in str(reading["unclassified_factor_ids"])
    assert "factor-queue" not in str(reading["ambiguous_factor_ids"])
    mappings = [row for row in object_rows(reading["relationships"]) if row["kind"] == "mapping"]
    assert len(mappings) == 2
    assert mappings[0]["from_id"] == mappings[1]["from_id"]
    assert "classification only, not cause, violation, responsibility or method approval" in str(
        mappings[0]["meaning"]
    )
    assert reading["violation_inferred"] is False
    assert reading["method_approval_inferred"] is False


def test_no_selection_retains_whole_taxonomy_and_explicit_ambiguity_needs_no_inferred_alternative() -> (
    None
):
    source, spec = fixture()
    spec["factor_ids"] = []
    spec["mappings"] = []
    empty = _project(source, spec)
    assert len(object_rows(_reading(empty)["bindings"])) == 26
    assert len(object_rows(_reading(empty)["relationships"])) == 25
    assert _reading(empty)["unique_factor_count"] == 0
    unused = _reading(empty)["unmapped_category_ids"]
    assert is_array(unused)
    assert len(unused) == 17
    source, spec = fixture()
    spec["mappings"] = [
        {
            "factor_id": "factor-policy",
            "category_id": "organizational_process",
            "author_role_id": "role-reviewer",
            "disposition": "ambiguous",
            "basis_statement_ids": [],
        }
    ]
    view = _project(source, spec)
    assert _reading(view)["ambiguous_factor_ids"] == ["factor-policy"]
    assert any(
        "supplied ambiguity; no explanation supplied" in str(row["meaning"])
        for row in object_rows(_reading(view)["relationships"])
    )


@pytest.mark.parametrize(
    "case",
    [
        "wrong_schema",
        "unknown_problem",
        "wrong_problem_type",
        "unknown_factor",
        "wrong_factor_type",
        "duplicate_factor",
        "unselected_factor",
        "later_physical",
        "later_technological",
        "level_as_category",
        "group_as_category",
        "duplicate_mapping",
        "wrong_author",
        "unknown_author",
        "wrong_basis",
        "unknown_basis",
        "duplicate_basis",
        "false_disposition",
        "unknown_disposition",
        "candidate_null",
        "ambiguous_null",
        "abstention_category",
        "abstention_no_reason",
        "blank_uncertainty",
        "null_uncertainty",
        "missing_fields",
    ],
)
def test_invalid_profile_typed_references_and_mapping_states_fail(case: str) -> None:
    source, spec = fixture()
    mappings = _mappings(spec)
    if case == "wrong_schema":
        spec["schema_version"] = "hfacs-19-current"
    elif case == "unknown_problem":
        spec["problem_statement_id"] = "missing"
    elif case == "wrong_problem_type":
        spec["problem_statement_id"] = "factor-policy"
    elif case == "unknown_factor":
        spec["factor_ids"] = ["missing"]
    elif case == "wrong_factor_type":
        spec["factor_ids"] = ["statement-policy"]
    elif case == "duplicate_factor":
        spec["factor_ids"] = ["factor-policy", "factor-policy"]
    elif case == "unselected_factor":
        spec["factor_ids"] = ["factor-policy"]
    elif case == "later_physical":
        mappings[0]["category_id"] = "physical_environment"
    elif case == "later_technological":
        mappings[0]["category_id"] = "technological_environment"
    elif case == "level_as_category":
        mappings[0]["category_id"] = "unsafe_acts"
    elif case == "group_as_category":
        mappings[0]["category_id"] = "violations"
    elif case == "duplicate_mapping":
        spec["mappings"] = [*mappings, deepcopy(mappings[0])]
    elif case == "wrong_author":
        mappings[0]["author_role_id"] = "statement-policy"
    elif case == "unknown_author":
        mappings[0]["author_role_id"] = "missing"
    elif case == "wrong_basis":
        mappings[0]["basis_statement_ids"] = ["evidence-policy"]
    elif case == "unknown_basis":
        mappings[0]["basis_statement_ids"] = ["missing"]
    elif case == "duplicate_basis":
        mappings[0]["basis_statement_ids"] = ["statement-policy", "statement-policy"]
    elif case == "false_disposition":
        mappings[0]["disposition"] = False
    elif case == "unknown_disposition":
        mappings[0]["disposition"] = "confirmed"
    elif case == "candidate_null":
        mappings[0]["category_id"] = None
    elif case == "ambiguous_null":
        mappings[1]["category_id"] = None
    elif case == "abstention_category":
        mappings[-1]["category_id"] = "personal_readiness"
    elif case == "abstention_no_reason":
        mappings[-1].pop("uncertainty")
    elif case == "blank_uncertainty":
        mappings[0]["uncertainty"] = " "
    elif case == "null_uncertainty":
        mappings[0]["uncertainty"] = None
    elif case == "missing_fields":
        mappings[0].pop("author_role_id")
    with pytest.raises(ValueError):
        _project(source, spec)


@pytest.mark.parametrize(
    "field",
    [
        "taxonomy",
        "profile",
        "categories",
        "edges",
        "culpability",
        "diagnosis",
        "automatic_violation",
        "responsible_actor",
        "method_approved",
        "sign_off",
    ],
)
def test_no_custom_taxonomy_or_automatic_judgement_fields_are_admitted(field: str) -> None:
    source, spec = fixture()
    spec[field] = True
    with pytest.raises(ValueError, match="specification fields"):
        _project(source, spec)
    source, spec = fixture()
    _mappings(spec)[0][field] = True
    with pytest.raises(ValueError, match="mapping fields"):
        _project(source, spec)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("factor_ids", "factor-policy"),
        ("mappings", "not an array"),
        ("mappings", ["not an object"]),
        ("mappings", [{"factor_id": "factor-policy"}]),
    ],
)
def test_malformed_mapping_shapes_fail(field: str, value: object) -> None:
    source, spec = fixture()
    spec[field] = value
    with pytest.raises(ValueError):
        _project(source, spec)


def test_all_displayed_node_edge_and_complete_label_budgets_are_enforced() -> None:
    source, spec = _bounded_fixture(134)
    maximum = _project(source, spec)
    assert len(object_rows(_reading(maximum)["bindings"])) == 160
    source, spec = _bounded_fixture(135)
    with pytest.raises(ValueError, match="shared node or relationship"):
        _project(source, spec)
    source, spec = _bounded_fixture(133)
    spec["mappings"] = []
    maximum = _project(source, spec)
    assert len(object_rows(_reading(maximum)["bindings"])) == 160
    source, spec = _bounded_fixture(134)
    spec["mappings"] = []
    with pytest.raises(ValueError, match="shared node or relationship"):
        _project(source, spec)
    source, spec = _bounded_fixture(14)
    leaves = [
        identity for identity, (_, _, kind) in EXPECTED_HIERARCHY.items() if kind == "category"
    ]
    all_mappings: list[JsonObject] = [
        {
            "factor_id": factor["factor_id"],
            "category_id": category,
            "author_role_id": "role-facilitator",
            "disposition": "candidate",
            "basis_statement_ids": [],
        }
        for factor in object_rows(source["factors"])
        for category in leaves
    ]
    spec["mappings"] = all_mappings[:231]
    maximum = _project(source, spec)
    assert len(object_rows(_reading(maximum)["relationships"])) == 256
    spec["mappings"] = all_mappings[:232]
    with pytest.raises(ValueError, match="shared node or relationship"):
        _project(source, spec)
    spec["mappings"] = [*all_mappings, *all_mappings]
    with pytest.raises(ValueError, match="bounded array"):
        _project(source, spec)
    source, spec = fixture()
    _mappings(spec)[0]["uncertainty"] = "x" * 4096
    with pytest.raises(ValueError, match="HFACS relationship label"):
        _project(source, spec)
    source, spec = _bounded_fixture(16)
    next(
        row for row in object_rows(source["statements"]) if row["statement_id"] == "statement-queue"
    )["text"] = "🧪" * 3000
    with pytest.raises(ValueError, match="Mermaid source exceeds"):
        _project(source, spec)


def test_literal_attribution_and_source_revision_use_shared_guards_without_input_mutation() -> None:
    source, spec = fixture()
    expected_hash = fingerprint(source)
    view = _project(source, spec)
    assert "workstyle#58;plan#38;review" in str(view["mermaid"])
    assert any(
        "Synthetic field factor: workstyle:plan&review" in str(row["meaning"])
        for row in object_rows(_reading(view)["relationships"])
    )
    source["version"] = 2
    _mappings(spec)[0]["disposition"] = "ambiguous"
    assert verify_hfacs_view(view)
    with pytest.raises(ValueError, match="fingerprint mismatch"):
        project_hfacs(source, spec, expected_fingerprint=expected_hash)
    with pytest.raises(ValueError, match="only generated_synthetic"):
        project_hfacs(source, spec, expected_fingerprint=fingerprint(source), data_class="clinical")
    source["privacy_mode"] = "approved_cloud"
    with pytest.raises(ValueError, match="fully_local"):
        project_hfacs(source, spec, expected_fingerprint=fingerprint(source))


def test_exact_replay_rejects_consistently_rehashed_semantic_changes() -> None:
    source, spec = fixture()
    original = _project(source, spec)
    assert verify_hfacs_view(original)
    for field, value in (
        ("method", "other"),
        ("profile", "hfacs-19-current"),
        ("data_class", "clinical"),
        ("mermaid", "flowchart TB\n"),
        ("schema_version", "other"),
        ("extra", "new"),
    ):
        changed: JsonObject = {**deepcopy(original), field: value}
        assert not verify_hfacs_view(_rehash(changed))
    reading_changes: JsonObject = {
        "violation_inferred": 0,
        "unique_factor_count": 9,
        "ambiguous_factor_ids": [],
        "not_classifiable_factor_ids": [],
        "method_approval_inferred": True,
    }
    for field, value in reading_changes.items():
        changed = deepcopy(original)
        _reading(changed)[field] = value
        assert not verify_hfacs_view(_rehash(changed))
    changed = deepcopy(original)
    require_object(_reading(changed)["source_profile"], context="source profile")[
        "publication_date"
    ] = "2003"
    assert not verify_hfacs_view(_rehash(changed))
    changed = deepcopy(original)
    object_rows(_reading(changed)["bindings"])[1]["display_label"] = "Confirmed culpability"
    assert not verify_hfacs_view(_rehash(changed))
    changed = deepcopy(original)
    object_rows(_reading(changed)["relationships"])[-1]["meaning"] = "Deliberate violation"
    assert not verify_hfacs_view(_rehash(changed))
    changed = deepcopy(original)
    object_rows(_reading(changed)["relationships"])[-1]["to_id"] = "n1"
    assert not verify_hfacs_view(_rehash(changed))
    assert not verify_hfacs_view({})
    assert not verify_hfacs_view(None)


def test_required_committed_browser_fixture_is_the_actual_python_projection() -> None:
    path = (
        Path(__file__).parents[1]
        / "packages/mermaid-investigation-diagrams/examples/canonical/hfacs_2000.json"
    )
    value = require_object(json.loads(path.read_text("utf-8")), context="HFACS browser fixture")
    source, spec = fixture()
    assert canonical_bytes(value) == canonical_bytes(_project(source, spec))
    assert verify_hfacs_view(value)
    reading = _reading(value)
    assert reading["placement_count"] == 5
    assert reading["mapped_factor_count"] == 2
    assert reading["unmapped_factor_ids"] == ["factor-queue"]
    assert reading["not_classifiable_factor_ids"] == ["factor-context"]
    assert reading["ambiguous_factor_ids"] == ["factor-availability"]
    bindings = object_rows(reading["bindings"])
    assert len([row for row in bindings if row["kind"] == "category"]) == 17
    assert len([row for row in bindings if row["kind"] == "factor"]) == 4
