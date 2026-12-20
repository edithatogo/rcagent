"""Semantic and source-binding regressions for the Ishikawa factor overlay."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import COLLECTION_IDS, fingerprint
from tools.investigation_factors import project_ishikawa, verify_ishikawa_view
from tools.json_shapes import JsonObject, object_rows, require_object


def record() -> JsonObject:
    path = Path(__file__).parent / "fixtures/accimap/record.json"
    value: object = json.loads(path.read_text(encoding="utf-8"))
    source = require_object(value, context="synthetic fixture")
    object_rows(source["statements"])[2]["withdrawn"] = True
    object_rows(source["evidence"])[3]["custody_state"] = "withdrawn"
    object_rows(source["sources"])[3].update(screening_state="excluded", late=True)
    return source


def specification() -> JsonObject:
    return {
        "schema_version": "ishikawa-1",
        "problem_statement_id": "statement-outcome",
        "factor_ids": ["factor-policy", "factor-queue", "factor-availability", "factor-context"],
        "categories": [
            {"id": "process", "label": "Author process enquiry"},
            {"id": "conditions", "label": "Author conditions enquiry"},
        ],
        "memberships": [
            {"factor_id": "factor-policy", "category_id": "process"},
            {
                "factor_id": "factor-queue",
                "category_id": "process",
                "parent_factor_id": "factor-policy",
                "basis_statement_ids": ["statement-queue"],
            },
            {
                "factor_id": "factor-availability",
                "category_id": "process",
                "parent_factor_id": "factor-queue",
                "basis_statement_ids": ["statement-availability"],
            },
            {
                "factor_id": "factor-availability",
                "category_id": "conditions",
                "basis_statement_ids": ["statement-context"],
            },
            {"factor_id": "factor-policy", "category_id": "conditions"},
        ],
    }


def compact_fixture() -> tuple[JsonObject, JsonObject]:
    """Original short synthetic content, not abbreviated production labels."""
    source = record()
    for collection in COLLECTION_IDS:
        source[collection] = []
    source["relationships"] = []
    source["roles"] = [{"role_id": "r00", "role_type": "facilitator", "authority": "fixture only"}]
    source["sources"] = [
        {
            "source_id": "x00",
            "source_type": "other",
            "title": "Generated synthetic example",
            "fingerprint": fingerprint({"example": "Ishikawa compact synthetic source"}),
            "acquired_at": "2026-12-20T00:00:00Z",
            "authority": "generated synthetic fixture",
        }
    ]
    source["statements"] = [
        {
            "statement_id": identifier,
            "kind": kind,
            "text": label,
            "provenance": {
                "source_id": "x00",
                "author_role_id": "r00",
                "recorded_at": "2026-12-20T00:00:00Z",
                "review_state": "unreviewed",
            },
        }
        for identifier, kind, label in (("p00", "problem", "Delay"), ("s00", "hypothesis", "Queue"))
    ]
    source["factors"] = [
        {"factor_id": "f00", "kind": "contributory", "statement_id": "s00", "status": "candidate"}
    ]
    spec: JsonObject = {
        "schema_version": "ishikawa-1",
        "problem_statement_id": "p00",
        "factor_ids": ["f00"],
        "categories": [{"id": "c", "label": "Methods"}],
        "memberships": [{"factor_id": "f00", "category_id": "c"}],
    }
    return source, spec


def test_branching_multicategory_counts_unclassified_and_source_states() -> None:
    source = record()
    spec = specification()
    before = deepcopy((source, spec))
    view = project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    assert (source, spec) == before
    assert verify_ishikawa_view(view)
    assert view == project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    reading = view["reading"]
    assert reading["canonical_record"] == source
    assert reading["method_spec"] == spec
    assert reading["unique_factor_count"] == 4
    assert reading["placement_count"] == 5
    assert reading["classified_factor_count"] == 3
    assert reading["unclassified_factor_ids"] == ["factor-context"]
    assert reading["findings_promoted"] is False
    assert reading["causal_effect_estimated"] is False
    bindings = object_rows(reading["bindings"])
    assert [row["id"] for row in bindings] == [f"n{index}" for index in range(10)]
    assert [row["depth"] for row in bindings] == [0, 1, 2, 3, 4, 1, 2, 2, 1, 2]
    assert [row["parent_id"] for row in bindings] == [
        None,
        "n0",
        "n1",
        "n2",
        "n3",
        "n0",
        "n5",
        "n5",
        "n0",
        "n8",
    ]
    assert bindings[2]["canonical_id"] == bindings[7]["canonical_id"] == "factor-policy"
    assert bindings[4]["canonical_id"] == bindings[6]["canonical_id"] == "factor-availability"
    assert bindings[8]["kind"] == "unclassified_group"
    assert bindings[8]["category_id"] is None
    for marker in (
        "kind",
        "hypothesis",
        "candidate",
        "accepted",
        "withdrawn",
        "true",
        "contradicts",
        "excluded",
        "late",
        "reviewed",
        "source-conflict",
        "Simulation accounts conflict",
        "supplied placement basis",
        "no supplied category placement",
        "no causal inference",
    ):
        assert marker in view["mermaid"]
    availability = str(bindings[4]["display_label"])
    for marker in (
        "withdrawn: true",
        "custody_state: withdrawn",
        "screening_state: excluded",
        "source late: true",
        "declared contradicts: evidence-conflict -> statement-availability",
    ):
        assert marker in availability
    assert "Native candidate not admitted" in " ".join(view["limitations"])


def test_native_is_explicit_and_routes_share_the_exact_analytical_reading() -> None:
    source, spec = compact_fixture()
    fallback = project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    native = project_ishikawa(
        source, spec, expected_fingerprint=fingerprint(source), presentation="native"
    )
    assert fallback["mermaid"].startswith("flowchart TB\n")
    assert native["mermaid"].startswith("ishikawa-beta\n")
    assert "visual qualification is pending" in " ".join(native["limitations"])
    assert "default while native" in " ".join(fallback["limitations"])
    for key in ("method", "profile", "record_fingerprint", "input_fingerprint", "reading_json"):
        assert fallback[key] == native[key]
    assert fallback["reading"] == native["reading"]
    assert fallback["view_fingerprint"] != native["view_fingerprint"]
    assert verify_ishikawa_view(native)
    assert verify_ishikawa_view(fallback)
    assert [len(line) - len(line.lstrip(" ")) for line in native["mermaid"].splitlines()[1:]] == [
        2,
        2,
        4,
    ]
    assert ":" not in native["mermaid"]
    with pytest.raises(ValueError, match="presentation must be flowchart or native"):
        project_ishikawa(
            source, spec, expected_fingerprint=fingerprint(source), presentation="auto"
        )


@pytest.mark.parametrize(
    ("case", "pattern"),
    [
        ("unknown_problem", "canonical statements reference"),
        ("non_statement_problem", "canonical statements reference"),
        ("unknown_factor", "canonical factors reference"),
        ("non_factor", "canonical factors reference"),
        ("duplicate_factor", "factor_ids contains duplicate"),
        ("duplicate_category", "duplicate category id"),
        ("duplicate_placement", "duplicate factor placement"),
        ("unselected_factor", "unselected factor"),
        ("unknown_category", "unknown category"),
        ("missing_parent", "placement in the same category"),
        ("cross_category_parent", "placement in the same category"),
        ("self_parent", "contains a cycle"),
        ("cycle", "contains a cycle"),
        ("unknown_basis", "canonical statements reference"),
        ("non_statement_basis", "canonical statements reference"),
        ("duplicate_basis", "basis_statement_ids contains duplicate"),
        ("basis_not_array", "basis_statement_ids must be an array"),
        ("blank_parent", "parent_factor_id must be non-empty"),
    ],
)
def test_dangling_duplicate_typed_and_cyclic_placements_fail(case: str, pattern: str) -> None:
    source = record()
    spec = specification()
    rows = object_rows(spec["memberships"])
    if case == "unknown_problem":
        spec["problem_statement_id"] = "absent"
    elif case == "non_statement_problem":
        spec["problem_statement_id"] = "factor-policy"
    elif case == "unknown_factor":
        spec["factor_ids"] = ["absent"]
    elif case == "non_factor":
        spec["factor_ids"] = ["statement-policy"]
    elif case == "duplicate_factor":
        spec["factor_ids"] = ["factor-policy", "factor-policy"]
    elif case == "duplicate_category":
        object_rows(spec["categories"])[1]["id"] = "process"
    elif case == "duplicate_placement":
        spec["memberships"] = [*rows, deepcopy(rows[0])]
    elif case == "unselected_factor":
        rows[0]["factor_id"] = "statement-policy"
    elif case == "unknown_category":
        rows[0]["category_id"] = "absent"
    elif case == "missing_parent":
        rows[0]["parent_factor_id"] = "absent"
    elif case == "cross_category_parent":
        rows[3]["parent_factor_id"] = "factor-queue"
    elif case == "self_parent":
        rows[0]["parent_factor_id"] = "factor-policy"
    elif case == "cycle":
        rows[0]["parent_factor_id"] = "factor-availability"
    elif case == "unknown_basis":
        rows[0]["basis_statement_ids"] = ["absent"]
    elif case == "non_statement_basis":
        rows[0]["basis_statement_ids"] = ["evidence-policy"]
    elif case == "duplicate_basis":
        rows[0]["basis_statement_ids"] = ["statement-policy", "statement-policy"]
    elif case == "basis_not_array":
        rows[0]["basis_statement_ids"] = "statement-policy"
    elif case == "blank_parent":
        rows[0]["parent_factor_id"] = " "
    with pytest.raises(ValueError, match=pattern):
        project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))


@pytest.mark.parametrize(
    ("field", "value", "pattern"),
    [
        ("schema_version", "other", "unsupported Ishikawa"),
        ("extra", True, "specification fields are invalid"),
        ("factor_ids", "f00", "factor_ids must be an array"),
        ("categories", [], "categories must be a nonempty bounded array"),
        ("categories", "c", "categories must be a nonempty bounded array"),
        ("categories", ["c"], "category must be a string-keyed object"),
        ("categories", [{"id": "c", "label": "C", "extra": True}], "category fields are invalid"),
        ("categories", [{"id": "c", "label": " "}], "category label must be non-empty"),
        ("memberships", "f00", "memberships must be a bounded array"),
        ("memberships", ["f00"], "membership must be a string-keyed object"),
        ("memberships", [{"factor_id": "f00"}], "membership fields are invalid"),
        (
            "memberships",
            [{"factor_id": "f00", "category_id": "c", "cause": True}],
            "membership fields are invalid",
        ),
    ],
)
def test_exact_overlay_shapes(field: str, value: object, pattern: str) -> None:
    source, spec = compact_fixture()
    spec[field] = value
    with pytest.raises(ValueError, match=pattern):
        project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))


def test_optional_fields_preserve_supplied_identity_and_namespace_collision_is_safe() -> None:
    source, spec = compact_fixture()
    object_rows(spec["categories"])[0]["id"] = "f00"
    row = object_rows(spec["memberships"])[0]
    row["category_id"] = "f00"
    first = project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    row.update(parent_factor_id=None, basis_statement_ids=[])
    explicit = project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    assert first["mermaid"] == explicit["mermaid"]
    assert first["input_fingerprint"] != explicit["input_fingerprint"]
    bindings = object_rows(explicit["reading"]["bindings"])
    assert bindings[1]["canonical_id"] is None
    assert bindings[1]["category_id"] == bindings[2]["canonical_id"] == "f00"
    assert bindings[1]["id"] != bindings[2]["id"]
    assert explicit["reading"]["method_spec"] == spec
    assert verify_ishikawa_view(explicit)


def test_unclassified_and_empty_category_do_not_imply_an_invented_placement() -> None:
    source, spec = compact_fixture()
    spec["memberships"] = []
    view = project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    assert view["reading"]["placement_count"] == 0
    assert view["reading"]["unclassified_factor_ids"] == ["f00"]
    assert "no author category placement supplied" in view["mermaid"]
    assert "no supplied category placement" in view["mermaid"]
    assert len(object_rows(view["reading"]["bindings"])) == 4
    spec["factor_ids"] = []
    empty = project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    assert empty["reading"]["unique_factor_count"] == 0
    assert empty["reading"]["placement_count"] == 0
    assert len(object_rows(empty["reading"]["bindings"])) == 2
    assert verify_ishikawa_view(empty)


@pytest.mark.parametrize(
    ("case", "pattern"),
    [
        ("three_categories", "more than two author categories"),
        ("empty_category", "exactly one placement"),
        ("two_placements", "exactly one placement"),
        ("nested", "nested placements"),
        ("unclassified", "unclassified factors"),
        ("long_label", "full display label exceeds 160"),
    ],
)
def test_native_candidate_boundaries_fail_explicitly_and_flowchart_retains_input(
    case: str, pattern: str
) -> None:
    source, spec = compact_fixture()
    if case == "three_categories":
        spec["categories"] = [{"id": f"c{index}", "label": "Methods"} for index in range(3)]
        spec["memberships"] = [
            {"factor_id": "f00", "category_id": f"c{index}"} for index in range(3)
        ]
    elif case == "empty_category":
        spec["memberships"] = []
    elif case in {"two_placements", "nested", "unclassified"}:
        source["factors"] = [
            *object_rows(source["factors"]),
            {
                "factor_id": "f02",
                "kind": "contributory",
                "statement_id": "s00",
                "status": "candidate",
            },
        ]
        spec["factor_ids"] = ["f00", "f02"]
        if case != "unclassified":
            second: JsonObject = {"factor_id": "f02", "category_id": "c"}
            if case == "nested":
                second["parent_factor_id"] = "f00"
            spec["memberships"] = [*object_rows(spec["memberships"]), second]
    elif case == "long_label":
        object_rows(source["statements"])[1]["text"] = "A complete longer synthetic hypothesis."
    fallback = project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    assert fallback["reading"]["canonical_record"] == source
    assert fallback["reading"]["method_spec"] == spec
    assert verify_ishikawa_view(fallback)
    with pytest.raises(ValueError, match=pattern):
        project_ishikawa(
            source, spec, expected_fingerprint=fingerprint(source), presentation="native"
        )


def test_exact_unicode_label_candidate_boundary_does_not_truncate() -> None:
    source, spec = compact_fixture()
    view = project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    label = str(object_rows(view["reading"]["bindings"])[2]["display_label"])
    statement = object_rows(source["statements"])[1]
    statement["text"] = "Queue" + "🧪" * (160 - len(label))
    native = project_ishikawa(
        source, spec, expected_fingerprint=fingerprint(source), presentation="native"
    )
    assert len(str(object_rows(native["reading"]["bindings"])[2]["display_label"])) == 160
    statement["text"] = str(statement["text"]) + "🧪"
    with pytest.raises(ValueError, match="full display label exceeds 160"):
        project_ishikawa(
            source, spec, expected_fingerprint=fingerprint(source), presentation="native"
        )


def test_labels_are_literal_and_leading_whitespace_cannot_become_hierarchy() -> None:
    source, spec = compact_fixture()
    object_rows(spec["categories"])[0]["label"] = '  workstyle:plan&review "]\nclick n0'
    native = project_ishikawa(
        source, spec, expected_fingerprint=fingerprint(source), presentation="native"
    )
    assert native["mermaid"].count("\n") == 4
    assert "workstyle#58;plan#38;review #34;#93;#10;click n0" in native["mermaid"]
    assert "\nclick" not in native["mermaid"]
    assert ":" not in native["mermaid"]
    assert "Category c:   workstyle:plan&review" in str(
        object_rows(native["reading"]["bindings"])[1]["display_label"]
    )
    assert verify_ishikawa_view(native)


def test_actual_node_label_and_source_budgets_fail_without_dropping_factors() -> None:
    source, spec = compact_fixture()
    spec["memberships"] = []
    spec["categories"] = [{"id": f"c{index}", "label": "Category"} for index in range(157)]
    boundary = project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    assert len(object_rows(boundary["reading"]["bindings"])) == 160
    spec["categories"] = [*object_rows(spec["categories"]), {"id": "last", "label": "Category"}]
    with pytest.raises(ValueError, match="shared node limit"):
        project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    source, spec = compact_fixture()
    object_rows(spec["categories"])[0]["label"] = "x" * 4096
    with pytest.raises(ValueError, match="display label must be non-empty bounded text"):
        project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    source, spec = compact_fixture()
    object_rows(source["statements"])[1]["text"] = "🧪" * 1000
    spec["categories"] = [{"id": f"c{index}", "label": "Category"} for index in range(40)]
    spec["memberships"] = [{"factor_id": "f00", "category_id": f"c{index}"} for index in range(40)]
    with pytest.raises(ValueError, match="Mermaid source exceeds"):
        project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))


def test_source_revision_admission_and_exact_replay_do_not_trust_rehashed_tampering() -> None:
    source, spec = compact_fixture()
    original = project_ishikawa(source, spec, expected_fingerprint=fingerprint(source))
    for field, value in (
        ("method", "other"),
        ("profile", "changed"),
        ("mermaid", "flowchart TB\n"),
        ("data_class", "clinical"),
        ("schema_version", "other"),
        ("record_fingerprint", "sha256:" + "0" * 64),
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
        assert not verify_ishikawa_view(changed)
    for field, value in (("findings_promoted", 0), ("placement_count", 99)):
        changed = deepcopy(dict(original))
        require_object(changed["reading"], context="reading")[field] = value
        assert not verify_ishikawa_view(changed)
    changed = deepcopy(dict(original))
    reading = require_object(changed["reading"], context="reading")
    object_rows(reading["bindings"])[2]["display_label"] = "A different claim"
    assert not verify_ishikawa_view(changed)
    original_hash = fingerprint(source)
    source["version"] = 2
    with pytest.raises(ValueError, match="record fingerprint mismatch"):
        project_ishikawa(source, spec, expected_fingerprint=original_hash)
    with pytest.raises(ValueError, match="only generated_synthetic"):
        project_ishikawa(
            source, spec, expected_fingerprint=fingerprint(source), data_class="clinical"
        )
    assert verify_ishikawa_view(original)
    assert not verify_ishikawa_view(None)
    assert not verify_ishikawa_view({})
    assert not verify_ishikawa_view({**original, "mermaid": None})


def test_committed_native_and_fallback_fixtures_are_exact_python_projections() -> None:
    directory = (
        Path(__file__).parents[1] / "packages/mermaid-investigation-diagrams/examples/canonical"
    )
    fixtures: list[JsonObject] = []
    for filename in ("ishikawa.json", "ishikawa_flowchart.json", "ishikawa_flowchart_complex.json"):
        value: object = json.loads((directory / filename).read_text(encoding="utf-8"))
        fixture = require_object(value, context="Ishikawa browser fixture")
        assert verify_ishikawa_view(fixture)
        fixtures.append(fixture)
    for key in ("method", "profile", "record_fingerprint", "input_fingerprint", "reading_json"):
        assert fixtures[0][key] == fixtures[1][key]
    reading = require_object(fixtures[2]["reading"], context="complex fixture reading")
    assert reading["unique_factor_count"] == 4
    assert reading["placement_count"] == 5
    assert reading["unclassified_factor_ids"] == ["factor-context"]
    assert any(row["depth"] == 4 for row in object_rows(reading["bindings"]))
