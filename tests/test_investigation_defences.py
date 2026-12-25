"""Declared defence identity, source context and non-probabilistic geometry."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_defences import (
    SWISS_CHEESE_PROFILE,
    project_swiss_cheese,
    verify_swiss_cheese_view,
)
from tools.json_shapes import JsonObject, object_rows, require_object


def fixture() -> tuple[JsonObject, JsonObject]:
    """Original compact synthetic records, shared barriers and explicit trajectories."""
    time = "2026-12-20T00:00:00Z"
    no_rows: list[JsonObject] = []
    source: JsonObject = {
        "schema_version": "1.1",
        "case_id": "case-swiss-synthetic-01",
        "version": 1,
        "state": "investigation",
        "jurisdiction": "synthetic-au",
        "privacy_mode": "fully_local",
        "authority": "generated synthetic defence fixture",
        "system_of_record": {
            "kind": "generated-synthetic",
            "external_case_id": "synthetic-swiss-01",
            "reconciled_at": time,
            "external_version": "1",
        },
        "roles": [
            {"role_id": "aut", "role_type": "synthetic author"},
            {"role_id": "own", "role_type": "synthetic action owner"},
            {"role_id": "alt", "role_type": "synthetic alternative author"},
        ],
        "sources": [],
        "artefacts": [],
        "evidence": [],
        "statements": [],
        "relationships": [],
        "factors": [],
        "events": no_rows,
        "actions": [],
        "reviews": [],
        "outcomes": [],
        "referrals": [],
    }
    descriptions = {
        "src": ("record", "Synthetic defence", "Synthetic check may be absent."),
        "ctr": ("account", "Synthetic contrary account", "Synthetic witness recalls the check."),
        "rec": ("policy", "Synthetic proposal", "Trial the synthetic check."),
        "imp": ("record", "Synthetic implementation", "Synthetic trial completed."),
        "prx": ("record", "Synthetic alternative", "A synthetic alternative was offered."),
    }
    sources: list[JsonObject] = []
    for identity, (kind, title, content) in descriptions.items():
        row: JsonObject = {
            "source_id": identity,
            "source_type": kind,
            "title": title,
            "fingerprint": fingerprint(content),
            "acquired_at": time,
            "authority": "synthetic",
            "screening_state": "included",
        }
        if identity == "ctr":
            row.update(screening_state="excluded", late=True)
        sources.append(row)
    source["sources"] = sources

    def provenance(identity: str, *, author: str = "aut", review: str = "reviewed") -> JsonObject:
        return {
            "source_id": identity,
            "author_role_id": author,
            "recorded_at": time,
            "review_state": review,
        }

    source["statements"] = [
        {
            "statement_id": "stf",
            "kind": "hypothesis",
            "text": descriptions["src"][2],
            "provenance": provenance("src", review="accepted"),
            "uncertainty": "unresolved",
        },
        {
            "statement_id": "stc",
            "kind": "reported_account",
            "text": descriptions["ctr"][2],
            "provenance": provenance("ctr", author="alt", review="withdrawn"),
            "uncertainty": "unverified",
            "withdrawn": True,
        },
        {
            "statement_id": "rcm",
            "kind": "recommendation",
            "text": descriptions["rec"][2],
            "provenance": provenance("rec"),
        },
        {
            "statement_id": "stp",
            "kind": "strength",
            "text": descriptions["prx"][2],
            "provenance": provenance("prx", review="rejected"),
            "withdrawn": True,
        },
    ]
    source["evidence"] = [
        {
            "evidence_id": "evc",
            "source_id": "ctr",
            "content": descriptions["ctr"][2],
            "fingerprint": fingerprint(descriptions["ctr"][2]),
            "custody_state": "withdrawn",
        },
        {
            "evidence_id": "evi",
            "source_id": "imp",
            "content": descriptions["imp"][2],
            "fingerprint": fingerprint(descriptions["imp"][2]),
            "custody_state": "verified",
        },
    ]
    source["factors"] = [
        {"factor_id": "fac", "kind": "barrier", "statement_id": "stf", "status": "accepted"},
        {"factor_id": "fpx", "kind": "protective", "statement_id": "stp", "status": "withdrawn"},
    ]
    source["actions"] = [
        {
            "action_id": "act",
            "recommendation_id": "rcm",
            "owner_role_id": "own",
            "status": "implemented",
            "effectiveness_state": "pending_evidence",
            "implementation_evidence_ids": ["evi"],
            "residual_risk": "unassessed",
        }
    ]
    source["relationships"] = [
        {
            "from_id": "evc",
            "relation": "contradicts",
            "to_id": "fac",
            "rationale": "Synthetic contrary source retained; no causal proof.",
        }
    ]

    def layer(identity: str, barrier: str, order: int, status: str) -> JsonObject:
        return {
            "id": identity,
            "barrier_id": barrier,
            "order": order,
            "status": status,
            "author_role_id": "aut",
            "basis_statement_ids": [],
            "counterevidence_statement_ids": [],
        }

    first = layer("layer-a", "bar-a", 10, "failed")
    first.update(
        gap=0,
        basis_statement_ids=["stf"],
        counterevidence_statement_ids=["stc"],
        uncertainty="Disputed synthetic assessment.",
    )
    repeated = layer("layer-b", "bar-a", 30, "failed")
    repeated["gap"] = 0
    unknown = layer("layer-c", "bar-b", 70, "unknown")
    unassessed = layer("layer-d", "bar-c", 100, "unassessed")
    unassessed.update(gap=None, author_role_id="alt")
    effective = layer("layer-e", "bar-b", 900, "effective")
    effective.update(gap=1, author_role_id="alt", uncertainty="Supplied claim; not verified.")

    def link(identity: str, start: str, end: str, kind: str, status: str) -> JsonObject:
        return {
            "id": identity,
            "from_layer_id": start,
            "to_layer_id": end,
            "kind": kind,
            "status": status,
            "author_role_id": "aut",
            "basis_statement_ids": [],
            "counterevidence_statement_ids": [],
        }

    observed = link("trajectory-a", "layer-a", "layer-b", "trajectory", "observed")
    observed.update(
        basis_statement_ids=["stf"],
        counterevidence_statement_ids=["stc"],
        uncertainty="Supplied observed claim; contrary account retained.",
    )
    possible = link("trajectory-b", "layer-b", "layer-c", "trajectory", "hypothesis")
    possible["author_role_id"] = "alt"
    spec: JsonObject = {
        "schema_version": "swiss-cheese-1",
        "barriers": [
            {
                "barrier_id": "bar-a",
                "label": "Primary check #35; literal",
                "factor_ids": ["fac"],
                "action_ids": [],
            },
            {
                "barrier_id": "bar-b",
                "label": "Follow-up check",
                "factor_ids": [],
                "action_ids": ["act"],
            },
            {
                "barrier_id": "bar-c",
                "label": "Alternative channel",
                "factor_ids": ["fpx"],
                "action_ids": ["act"],
            },
        ],
        # Supplied array order is intentionally different from declared display order.
        "layers": [unknown, repeated, effective, first, unassessed],
        "links": [
            link("sequence-a", "layer-a", "layer-b", "sequence", "observed"),
            link("sequence-b", "layer-b", "layer-c", "sequence", "unknown"),
            link("sequence-c", "layer-c", "layer-d", "sequence", "unknown"),
            link("sequence-d", "layer-d", "layer-e", "sequence", "observed"),
            link("sequence-skip", "layer-a", "layer-e", "sequence", "unknown"),
            observed,
            possible,
            link("trajectory-c", "layer-c", "layer-d", "trajectory", "unassessed"),
        ],
    }
    return source, spec


def _project(
    source: JsonObject, spec: JsonObject, presentation: str = "swisscheese_beta"
) -> JsonObject:
    return dict(
        project_swiss_cheese(
            source,
            spec,
            expected_fingerprint=fingerprint(source),
            presentation=presentation,
        )
    )


def _reading(view: JsonObject) -> JsonObject:
    return require_object(view["reading"], context="reading")


def _layer(spec: JsonObject, identity: str) -> JsonObject:
    return next(row for row in object_rows(spec["layers"]) if row["id"] == identity)


def _link(spec: JsonObject, identity: str) -> JsonObject:
    return next(row for row in object_rows(spec["links"]) if row["id"] == identity)


def _rehash(view: JsonObject) -> JsonObject:
    view["reading_json"] = canonical_bytes(view["reading"]).decode("utf-8")
    view["view_fingerprint"] = fingerprint(
        {key: value for key, value in view.items() if key not in {"reading", "view_fingerprint"}}
    )
    return view


@pytest.mark.parametrize("presentation", ["swisscheese_beta", "flowchart"])
def test_method_binding_identity_is_separate_from_layer_placements(presentation: str) -> None:
    source, spec = fixture()
    view = _project(source, spec, presentation)
    reading = _reading(view)
    assert view["method"] == "swiss_cheese"
    assert view["profile"] == SWISS_CHEESE_PROFILE == "reason-2000-defence-layers-1"
    assert reading["presentation"] == presentation
    assert reading["canonical_record"] == source
    assert reading["method_spec"] == spec
    assert reading["unique_barrier_count"] == 3
    assert reading["placement_count"] == 5
    assert reading["unique_factor_count"] == 2
    assert reading["unique_action_count"] == 1
    assert reading["unique_bound_factor_ids"] == ["fac", "fpx"]
    assert reading["unique_bound_action_ids"] == ["act"]
    assert reading["repeated_barrier_ids"] == ["bar-a", "bar-b"]
    assert reading["shared_canonical_ids"] == ["act"]
    assert reading["sequence_count"] == 5
    assert reading["trajectory_count"] == 3
    bindings = object_rows(reading["bindings"])
    assert len(bindings) == 5
    assert [row["order"] for row in bindings] == [10, 30, 70, 100, 900]
    assert all(row["kind"] == "layer" and row["canonical_id"] is None for row in bindings)
    assert len(object_rows(reading["relationships"])) == 8
    for barrier, binding in zip(
        object_rows(spec["barriers"]), object_rows(reading["barrier_bindings"]), strict=True
    ):
        assert binding == {**barrier, "binding_fingerprint": fingerprint(barrier)}
    labels = "\n".join(str(row["display_label"]) for row in bindings)
    for marker in ("bar-a", "fac", "act", "Repeated barrier identity", "Shared canonical bindings"):
        assert marker in labels
    assert verify_swiss_cheese_view(view)


@pytest.mark.parametrize("presentation", ["swisscheese_beta", "flowchart"])
def test_action_implementation_and_source_states_do_not_determine_layer_effectiveness(
    presentation: str,
) -> None:
    source, spec = fixture()
    reading = _reading(_project(source, spec, presentation))
    labels = "\n".join(str(row["display_label"]) for row in object_rows(reading["bindings"]))
    for marker in (
        "status: implemented",
        "effectiveness_state: pending_evidence",
        "Stored action residual risk: unassessed",
        "Action recommendation",
        "rcm",
        "Action owner role",
        "own",
        "evi",
        "Stored implementation evidence; not effectiveness proof",
        "review_state: accepted",
        "status: withdrawn",
        "review_state: rejected",
        "custody_state: withdrawn",
        "source screening_state: excluded",
        "source late: true",
        "Selected counterevidence",
        "withdrawn: true",
        "declared contradicts",
        "Supplied layer status: unknown",
        "Supplied layer status: effective",
    ):
        assert marker in labels
    for flag in (
        "findings_promoted",
        "causal_effect_estimated",
        "chronology_inferred",
        "trajectory_inferred_from_geometry",
        "probability_estimated",
        "effectiveness_inferred",
        "independent_controls_assumed",
        "action_state_changed",
    ):
        assert reading[flag] is False
    assert reading["canonical_record"] == source


def test_external_extension_and_flowchart_have_identical_complete_bindings() -> None:
    source, spec = fixture()
    native = _project(source, spec)
    fallback = _project(source, spec, "flowchart")
    for key in ("bindings", "relationships", "barrier_bindings", "canonical_record", "method_spec"):
        assert _reading(native)[key] == _reading(fallback)[key]
    assert native["mermaid"] != fallback["mermaid"]
    assert native["input_fingerprint"] != fallback["input_fingerprint"]
    assert r"\u002335;" in str(native["mermaid"])
    assert any(
        "Primary check #35; literal" in str(row["display_label"])
        for row in object_rows(_reading(native)["bindings"])
    )


def test_null_omitted_zero_and_one_gap_positions_are_preserved_without_probability() -> None:
    source, spec = fixture()
    view = _project(source, spec)
    reading = _reading(view)
    bindings = {str(row["layer_id"]): row for row in object_rows(reading["bindings"])}
    assert bindings["layer-a"]["gap"] == 0
    assert bindings["layer-e"]["gap"] == 1
    assert bindings["layer-c"]["gap"] is None
    assert bindings["layer-c"]["gap_present"] is False
    assert bindings["layer-d"]["gap"] is None
    assert bindings["layer-d"]["gap_present"] is True
    assert reading["gap_geometry_unknown_layer_ids"] == ["layer-c", "layer-d"]
    lines = str(view["mermaid"]).splitlines()
    omitted_line = next(
        line for line in lines if line.startswith(f"node {bindings['layer-c']['id']} ")
    )
    null_line = next(
        line for line in lines if line.startswith(f"node {bindings['layer-d']['id']} ")
    )
    assert " gap=" not in omitted_line
    assert null_line.endswith(" gap=null")
    changed = deepcopy(spec)
    _layer(changed, "layer-c")["gap"] = None
    changed_view = _project(source, changed)
    assert changed_view["input_fingerprint"] != view["input_fingerprint"]
    assert (
        _reading(changed_view)["gap_geometry_unknown_layer_ids"]
        == reading["gap_geometry_unknown_layer_ids"]
    )
    assert _reading(changed_view)["probability_estimated"] is False


@pytest.mark.parametrize("presentation", ["swisscheese_beta", "flowchart"])
def test_aligned_gaps_and_failed_layers_do_not_create_a_trajectory(presentation: str) -> None:
    source, spec = fixture()
    spec["links"] = []
    for row in object_rows(spec["layers"]):
        row["gap"] = 0.5
    view = _project(source, spec, presentation)
    reading = _reading(view)
    assert reading["relationships"] == []
    assert reading["trajectory_count"] == 0
    assert reading["sequence_count"] == 0
    assert reading["trajectory_inferred_from_geometry"] is False
    assert reading["effectiveness_inferred"] is False
    assert reading["canonical_record"] == source
    changed = deepcopy(spec)
    _layer(changed, "layer-a")["gap"] = 0.12345
    changed_reading = _reading(_project(source, changed, presentation))
    assert changed_reading["relationships"] == []
    assert [row["status"] for row in object_rows(changed_reading["bindings"])] == [
        row["status"] for row in object_rows(reading["bindings"])
    ]
    assert changed_reading["barrier_bindings"] == reading["barrier_bindings"]


def test_array_order_does_not_replace_declared_order_or_invent_chronology() -> None:
    source, spec = fixture()
    first = _project(source, spec)
    reordered = deepcopy(spec)
    reordered["layers"] = list(reversed(object_rows(reordered["layers"])))
    second = _project(source, reordered)
    assert _reading(first)["bindings"] == _reading(second)["bindings"]
    assert _reading(first)["relationships"] == _reading(second)["relationships"]
    assert first["mermaid"] == second["mermaid"]
    assert first["input_fingerprint"] != second["input_fingerprint"]
    assert _reading(second)["chronology_inferred"] is False
    assert verify_swiss_cheese_view(second)


def test_scoped_assessments_do_not_override_action_state_or_aggregate_a_barrier_verdict() -> None:
    source, spec = fixture()
    reading = _reading(_project(source, spec))
    repeated = [row for row in object_rows(reading["bindings"]) if row["barrier_id"] == "bar-b"]
    assert {row["status"] for row in repeated} == {"unknown", "effective"}
    assert all("status" not in row for row in object_rows(reading["barrier_bindings"]))
    for action_status, effectiveness in (
        ("proposed", "not_due"),
        ("implemented", "ineffective"),
        ("withdrawn", "harm_detected"),
    ):
        changed_source = deepcopy(source)
        action = object_rows(changed_source["actions"])[0]
        action.update(status=action_status, effectiveness_state=effectiveness)
        changed = _reading(_project(changed_source, spec))
        assert [row["status"] for row in object_rows(changed["bindings"])] == [
            row["status"] for row in object_rows(reading["bindings"])
        ]
        labels = "\n".join(str(row["display_label"]) for row in object_rows(changed["bindings"]))
        assert "status: " + action_status in labels
        assert "effectiveness_state: " + effectiveness in labels
        assert changed["effectiveness_inferred"] is False
        assert changed["action_state_changed"] is False
    changed_source = deepcopy(source)
    object_rows(changed_source["actions"])[0].pop("residual_risk")
    labels = "\n".join(
        str(row["display_label"])
        for row in object_rows(_reading(_project(changed_source, spec))["bindings"])
    )
    assert "Stored action residual risk:" not in labels
    assert "residual risk: none" not in labels


def test_shared_canonical_factor_is_not_counted_as_two_independent_controls() -> None:
    source, spec = fixture()
    third = object_rows(spec["barriers"])[2]
    third["factor_ids"] = ["fac"]
    third["action_ids"] = []
    reading = _reading(_project(source, spec))
    assert reading["unique_barrier_count"] == 3
    assert reading["placement_count"] == 5
    assert reading["unique_factor_count"] == 1
    assert reading["unique_action_count"] == 1
    assert reading["shared_canonical_ids"] == ["fac"]
    assert reading["independent_controls_assumed"] is False
    assert reading["canonical_record"] == source


@pytest.mark.parametrize(
    "case",
    [
        "wrong_schema",
        "empty_layers",
        "empty_barriers",
        "duplicate_barrier",
        "unbound_barrier",
        "unused_barrier",
        "wrong_factor_type",
        "wrong_action_type",
        "duplicate_factor_reference",
        "unknown_barrier",
        "duplicate_layer",
        "boolean_order",
        "float_order",
        "duplicate_order",
        "unsafe_order",
        "boolean_gap",
        "outside_gap",
        "unknown_endpoint",
        "duplicate_link",
        "backward_link",
        "skipped_trajectory",
        "effective_trajectory",
        "observed_unknown_trajectory",
        "wrong_author",
        "wrong_basis_type",
        "wrong_counterevidence_type",
        "duplicate_basis",
        "unknown_status",
        "blank_uncertainty",
        "invented_probability",
    ],
)
def test_invalid_binding_numerical_and_trajectory_contracts_fail_in_both_routes(case: str) -> None:
    source, spec = fixture()
    barriers = object_rows(spec["barriers"])
    layers = object_rows(spec["layers"])
    links = object_rows(spec["links"])
    if case == "wrong_schema":
        spec["schema_version"] = "swiss-cheese-unversioned"
    elif case == "empty_layers":
        spec["layers"] = []
    elif case == "empty_barriers":
        spec["barriers"] = []
    elif case == "duplicate_barrier":
        spec["barriers"] = [*barriers, deepcopy(barriers[0])]
    elif case == "unbound_barrier":
        barriers[0]["factor_ids"] = []
    elif case == "unused_barrier":
        extra = deepcopy(barriers[0])
        extra["barrier_id"] = "unplaced"
        spec["barriers"] = [*barriers, extra]
    elif case == "wrong_factor_type":
        barriers[0]["factor_ids"] = ["act"]
    elif case == "wrong_action_type":
        barriers[1]["action_ids"] = ["fac"]
    elif case == "duplicate_factor_reference":
        barriers[0]["factor_ids"] = ["fac", "fac"]
    elif case == "unknown_barrier":
        layers[0]["barrier_id"] = "missing"
    elif case == "duplicate_layer":
        spec["layers"] = [*layers, deepcopy(layers[0])]
    elif case == "boolean_order":
        layers[0]["order"] = True
    elif case == "float_order":
        layers[0]["order"] = 70.0
    elif case == "duplicate_order":
        layers[0]["order"] = layers[1]["order"]
    elif case == "unsafe_order":
        layers[0]["order"] = 2**53
    elif case == "boolean_gap":
        layers[0]["gap"] = False
    elif case == "outside_gap":
        layers[0]["gap"] = 1.01
    elif case == "unknown_endpoint":
        links[0]["to_layer_id"] = "missing"
    elif case == "duplicate_link":
        spec["links"] = [*links, deepcopy(links[0])]
    elif case == "backward_link":
        links[0]["from_layer_id"], links[0]["to_layer_id"] = (
            links[0]["to_layer_id"],
            links[0]["from_layer_id"],
        )
    elif case == "skipped_trajectory":
        _link(spec, "trajectory-a")["to_layer_id"] = "layer-c"
    elif case == "effective_trajectory":
        _layer(spec, "layer-b")["status"] = "effective"
    elif case == "observed_unknown_trajectory":
        _link(spec, "trajectory-b")["status"] = "observed"
    elif case == "wrong_author":
        layers[0]["author_role_id"] = "stf"
    elif case == "wrong_basis_type":
        layers[0]["basis_statement_ids"] = ["evc"]
    elif case == "wrong_counterevidence_type":
        layers[0]["counterevidence_statement_ids"] = ["fac"]
    elif case == "duplicate_basis":
        layers[0]["basis_statement_ids"] = ["stf", "stf"]
    elif case == "unknown_status":
        layers[0]["status"] = "implemented"
    elif case == "blank_uncertainty":
        layers[0]["uncertainty"] = " "
    elif case == "invented_probability":
        layers[0]["failure_probability"] = 0.5
    for presentation in ("swisscheese_beta", "flowchart"):
        with pytest.raises(ValueError):
            _project(source, spec, presentation)


def _small_layers(count: int) -> tuple[JsonObject, JsonObject]:
    source, spec = fixture()
    spec["barriers"] = object_rows(spec["barriers"])[:1]
    template: JsonObject = {
        "id": "layer-only",
        "barrier_id": "bar-a",
        "order": 1,
        "status": "unknown",
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
    }
    spec["layers"] = [
        {**template, "id": f"layer-{index:03d}", "order": index + 1} for index in range(count)
    ]
    spec["links"] = []
    return source, spec


def test_existing_128_layer_256_edge_and_safe_order_boundaries_are_shared() -> None:
    source, spec = _small_layers(128)
    view = _project(source, spec)
    assert len(object_rows(_reading(view)["bindings"])) == 128
    source, spec = _small_layers(129)
    for route in ("swisscheese_beta", "flowchart"):
        with pytest.raises(ValueError, match="bounded array"):
            _project(source, spec, route)
    source, spec = _small_layers(1)
    object_rows(spec["layers"])[0]["order"] = 2**53 - 1
    assert object_rows(_reading(_project(source, spec))["bindings"])[0]["order"] == 2**53 - 1
    source, spec = _small_layers(2)
    template: JsonObject = {
        "id": "link-only",
        "from_layer_id": "layer-000",
        "to_layer_id": "layer-001",
        "kind": "sequence",
        "status": "unknown",
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
    }
    spec["links"] = [{**template, "id": f"link-{index:03d}"} for index in range(256)]
    assert len(object_rows(_reading(_project(source, spec))["relationships"])) == 256
    spec["links"] = [{**template, "id": f"link-{index:03d}"} for index in range(257)]
    for route in ("swisscheese_beta", "flowchart"):
        with pytest.raises(ValueError, match="bounded array"):
            _project(source, spec, route)


def test_native_utf16_limit_fails_without_truncation_and_explicit_flowchart_retains_label() -> None:
    source, spec = _small_layers(1)
    object_rows(spec["barriers"])[0]["label"] = "🧪" * 800
    with pytest.raises(ValueError, match="UTF-16/token"):
        _project(source, spec)
    fallback = _project(source, spec, "flowchart")
    assert "🧪" * 800 in str(object_rows(_reading(fallback)["bindings"])[0]["display_label"])
    assert _reading(fallback)["presentation"] == "flowchart"
    assert verify_swiss_cheese_view(fallback)
    source, spec = _small_layers(128)
    object_rows(spec["barriers"])[0]["label"] = "🧪" * 500
    with pytest.raises(ValueError, match="Mermaid source exceeds"):
        _project(source, spec, "flowchart")
    source, spec = fixture()
    object_rows(spec["layers"])[0]["uncertainty"] = "x" * 4096
    with pytest.raises(ValueError, match="bounded text"):
        _project(source, spec, "flowchart")


def test_complete_action_residual_risk_can_never_be_silently_dropped_to_fit_native() -> None:
    source, spec = fixture()
    object_rows(source["actions"])[0]["residual_risk"] = "Residual uncertainty " + "🧪" * 700
    with pytest.raises(ValueError, match="UTF-16/token"):
        _project(source, spec)
    view = _project(source, spec, "flowchart")
    labels = "\n".join(str(row["display_label"]) for row in object_rows(_reading(view)["bindings"]))
    assert "Stored action residual risk: Residual uncertainty " + "🧪" * 700 in labels
    assert _reading(view)["effectiveness_inferred"] is False


def test_input_detachment_source_changes_and_exact_replay_preserve_the_read_only_boundary() -> None:
    source, spec = fixture()
    original = deepcopy((source, spec))
    expected = fingerprint(source)
    view = _project(source, spec)
    assert (source, spec) == original
    assert view == _project(source, spec)
    source["version"] = 2
    _layer(spec, "layer-c")["status"] = "unassessed"
    assert verify_swiss_cheese_view(view)
    with pytest.raises(ValueError, match="fingerprint mismatch"):
        project_swiss_cheese(source, spec, expected_fingerprint=expected)
    with pytest.raises(ValueError, match="only generated_synthetic"):
        project_swiss_cheese(
            source, spec, expected_fingerprint=fingerprint(source), data_class="clinical"
        )
    for field, value in (
        ("method", "other"),
        ("profile", "unversioned"),
        ("mermaid", "swisscheese-beta\n"),
        ("data_class", "clinical"),
        ("extra", "new"),
    ):
        changed: JsonObject = {**deepcopy(view), field: value}
        assert not verify_swiss_cheese_view(_rehash(changed))
    mutations: JsonObject = {
        "probability_estimated": True,
        "independent_controls_assumed": True,
        "effectiveness_inferred": True,
        "trajectory_inferred_from_geometry": True,
        "action_state_changed": 0,
        "placement_count": 3,
        "gap_geometry_unknown_layer_ids": [],
        "shared_canonical_ids": [],
        "presentation": "flowchart",
    }
    for field, value in mutations.items():
        changed = deepcopy(view)
        _reading(changed)[field] = value
        assert not verify_swiss_cheese_view(_rehash(changed))
    changed = deepcopy(view)
    object_rows(_reading(changed)["bindings"])[0]["display_label"] = (
        "Verified independent 99% protection"
    )
    assert not verify_swiss_cheese_view(_rehash(changed))
    changed = deepcopy(view)
    object_rows(_reading(changed)["relationships"])[0]["meaning"] = "Demonstrated causal path"
    assert not verify_swiss_cheese_view(_rehash(changed))
    changed = deepcopy(view)
    object_rows(_reading(changed)["barrier_bindings"])[0]["binding_fingerprint"] = fingerprint(
        "different"
    )
    assert not verify_swiss_cheese_view(_rehash(changed))
    assert not verify_swiss_cheese_view({})
    assert not verify_swiss_cheese_view(None)


@pytest.mark.parametrize(
    ("name", "presentation"),
    [
        ("swiss_cheese.json", "swisscheese_beta"),
        ("swiss_cheese_flowchart.json", "flowchart"),
    ],
)
def test_required_committed_fixtures_are_actual_python_projections(
    name: str, presentation: str
) -> None:
    path = (
        Path(__file__).parents[1]
        / "packages/mermaid-investigation-diagrams/examples/canonical"
        / name
    )
    view = require_object(json.loads(path.read_text("utf-8")), context="Swiss Cheese fixture")
    source, spec = fixture()
    assert canonical_bytes(view) == canonical_bytes(_project(source, spec, presentation))
    assert verify_swiss_cheese_view(view)
    assert _reading(view)["probability_estimated"] is False
    assert _reading(view)["unique_barrier_count"] == 3
    assert _reading(view)["placement_count"] == 5
    assert _reading(view)["shared_canonical_ids"] == ["act"]


@pytest.mark.parametrize("presentation", ["swisscheese_beta", "flowchart"])
@pytest.mark.parametrize("residual_risk", [None, "", " \t "])
def test_present_empty_residual_risk_remains_distinct_from_absence(
    presentation: str, residual_risk: str | None
) -> None:
    source, spec = fixture()
    action = object_rows(source["actions"])[0]
    if residual_risk is None:
        del action["residual_risk"]
    else:
        action["residual_risk"] = residual_risk
    view = _project(source, spec, presentation)
    reading = _reading(view)
    assert reading["canonical_record"] == source
    marker = "Stored action residual risk: "
    for binding in object_rows(reading["bindings"]):
        if not binding["action_ids"]:
            continue
        label = str(binding["display_label"])
        if residual_risk is None:
            assert marker not in label
        else:
            assert marker + residual_risk + " | " in label
    assert verify_swiss_cheese_view(view)
