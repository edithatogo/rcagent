"""Tests for bounded CONSORT/PRISMA/cohort-selection flow profiles (Track 18 CM02)."""

from __future__ import annotations

import pytest

from tools.cohort_flow import (
    CohortFlowSpec,
    ExclusionReason,
    FlowEdge,
    FlowNode,
    evaluate_cohort_flow,
)
from tools.json_shapes import is_array, is_object, object_rows


def _consort_spec() -> CohortFlowSpec:
    return CohortFlowSpec(
        flow_id="consort-synth-01",
        title="Synthetic CONSORT 2025 Flow",
        design_profile="consort-2025",
        profile_version="1.0",
        primary_unit="participants",
        source_basis=("consort-2025",),
        nodes=(
            FlowNode(
                node_id="assessed",
                label="Assessed for eligibility",
                stage="eligibility",
                count=100,
                unit="participants",
                source_refs=("consort-2025",),
            ),
            FlowNode(
                node_id="randomized",
                label="Randomized",
                stage="allocation",
                count=70,
                unit="participants",
                denominator=100,
                exclusions=(
                    ExclusionReason("declined", "Declined", 20, "participants", ("consort-2025",)),
                    ExclusionReason(
                        "ineligible", "Ineligible", 10, "participants", ("consort-2025",)
                    ),
                ),
                exclusions_disjoint_exhaustive=True,
                source_refs=("consort-2025",),
            ),
            FlowNode(
                node_id="arm_a",
                label="Allocated to Arm A",
                stage="allocation",
                count=35,
                unit="participants",
            ),
            FlowNode(
                node_id="arm_b",
                label="Allocated to Arm B",
                stage="allocation",
                count=35,
                unit="participants",
            ),
        ),
        edges=(
            FlowEdge("e1", "assessed", "randomized", "participants", count=70),
            FlowEdge("e2", "randomized", "arm_a", "participants", count=35, disjoint_group="arms"),
            FlowEdge("e3", "randomized", "arm_b", "participants", count=35, disjoint_group="arms"),
        ),
    )


def test_consort_disjoint_flow_reconciles_and_renders() -> None:
    result = evaluate_cohort_flow(_consort_spec())

    assert result["schema_version"] == "cm02-cohort-flow-1"
    assert result["design_profile"] == "consort-2025"
    assert result["clinical_qualification"] == "not_established"
    assert result["new_renderer_added"] is False
    assert result["discrepancies"] == []

    mermaid = result["mermaid"]
    assert isinstance(mermaid, str)
    assert mermaid.startswith("flowchart TD\n")
    assert "Assessed for eligibility" in mermaid
    assert "n=100 participants" in mermaid
    assert "n=70 participants" in mermaid

    table = result["companion_table_markdown"]
    assert isinstance(table, str)
    assert "| Node ID | Stage | Label | Unit | Count | Denominator |" in table
    assert "| randomized | allocation | Randomized | participants | 70 | 100 |" in table
    assert "reconciled" in table

    digest = result["report_sha256"]
    assert isinstance(digest, str)
    assert digest.startswith("sha256:")
    assert evaluate_cohort_flow(_consort_spec())["report_sha256"] == digest


def test_mixed_unit_edge_and_exclusion_rejected() -> None:
    bad_edge = CohortFlowSpec(
        flow_id="mixed-edge",
        title="Mixed Edge",
        design_profile="prisma-2020",
        profile_version="1.0",
        primary_unit="participants",
        nodes=(
            FlowNode("p1", "Participants", "screening", 50, "participants"),
            FlowNode("r1", "Reports", "eligibility", 40, "reports"),
        ),
        edges=(FlowEdge("e1", "p1", "r1", "participants", count=40),),
    )
    with pytest.raises(ValueError, match="mixed-unit"):
        evaluate_cohort_flow(bad_edge)

    bad_exclusion = CohortFlowSpec(
        flow_id="mixed-excl",
        title="Mixed Exclusion",
        design_profile="prisma-2020",
        profile_version="1.0",
        primary_unit="participants",
        nodes=(
            FlowNode(
                node_id="s1",
                label="Screened",
                stage="screening",
                count=40,
                unit="participants",
                denominator=50,
                exclusions=(ExclusionReason("dup", "Duplicate report", 10, "reports"),),
                exclusions_disjoint_exhaustive=True,
            ),
        ),
        edges=(),
    )
    with pytest.raises(ValueError, match="mixed-unit"):
        evaluate_cohort_flow(bad_exclusion)


def test_overlapping_exclusions_preserved_without_auto_sum() -> None:
    spec = CohortFlowSpec(
        flow_id="prisma-overlap-01",
        title="Synthetic PRISMA Overlapping Reasons",
        design_profile="prisma-2020",
        profile_version="1.0",
        primary_unit="reports",
        source_basis=("prisma-2020",),
        nodes=(
            FlowNode(
                node_id="assessed",
                label="Reports assessed for eligibility",
                stage="eligibility",
                count=80,
                unit="reports",
                denominator=100,
                exclusions=(
                    ExclusionReason("no_pop", "Wrong population", 15, "reports", ("prisma-2020",)),
                    ExclusionReason("no_out", "Wrong outcome", 12, "reports", ("prisma-2020",)),
                ),
                exclusions_disjoint_exhaustive=False,
            ),
        ),
        edges=(),
    )
    result = evaluate_cohort_flow(spec)

    assert result["discrepancies"] == []
    nodes = object_rows(result["nodes"])
    assert len(nodes) == 1
    node_entry = nodes[0]
    assert node_entry["reconciliation_status"] == "not_reconciled_overlapping"
    assert node_entry["exclusion_sum"] is None
    assert "Wrong population: 15" in str(result["companion_table_markdown"])
    assert "Wrong outcome: 12" in str(result["companion_table_markdown"])


def test_discrepancies_reported_without_mutating_supplied_counts() -> None:
    spec = CohortFlowSpec(
        flow_id="disc-01",
        title="Synthetic Discrepancy",
        design_profile="cohort-selection",
        profile_version="1.0",
        primary_unit="encounters",
        nodes=(
            FlowNode(
                node_id="included",
                label="Included encounters",
                stage="inclusion",
                count=60,
                unit="encounters",
                denominator=100,
                exclusions=(ExclusionReason("miss", "Missing date", 30, "encounters"),),
                exclusions_disjoint_exhaustive=True,
            ),
            FlowNode("sub_a", "Subgroup A", "analysis", 25, "encounters"),
            FlowNode("sub_b", "Subgroup B", "analysis", 25, "encounters"),
        ),
        edges=(
            FlowEdge("e1", "included", "sub_a", "encounters", count=25, disjoint_group="sub"),
            FlowEdge("e2", "included", "sub_b", "encounters", count=25, disjoint_group="sub"),
        ),
    )
    result = evaluate_cohort_flow(spec)
    discrepancies = object_rows(result["discrepancies"])
    assert len(discrepancies) == 2

    kinds = {d["kind"] for d in discrepancies}
    assert kinds == {"exclusion_count_mismatch", "disjoint_branch_mismatch"}

    # Supplied values are never rewritten
    assert is_array(result["nodes"])
    nodes = object_rows(result["nodes"])
    assert nodes
    assert is_object(nodes[0])
    first = nodes[0]
    assert first["count"] == 60
    assert first["denominator"] == 100
    assert first["exclusion_sum"] == 30


def test_cycle_and_label_escaping_and_bool_count_rejected() -> None:
    cyclic = CohortFlowSpec(
        flow_id="cyc-01",
        title="Cycle",
        design_profile="cohort-selection",
        profile_version="1.0",
        primary_unit="specimens",
        nodes=(
            FlowNode("a", "A", "screening", 10, "specimens"),
            FlowNode("b", "B", "eligibility", 5, "specimens"),
        ),
        edges=(
            FlowEdge("e1", "a", "b", "specimens"),
            FlowEdge("e2", "b", "a", "specimens"),
        ),
    )
    with pytest.raises(ValueError, match="cycle"):
        evaluate_cohort_flow(cyclic)

    hostile = CohortFlowSpec(
        flow_id="esc-01",
        title="Escaping Test",
        design_profile="cohort-selection",
        profile_version="1.0",
        primary_unit="studies",
        nodes=(
            FlowNode(
                "n1",
                'Label "with" [brackets] <tags>; |pipe|\nline2',
                "inclusion",
                3,
                "studies",
            ),
        ),
        edges=(),
    )
    mermaid = str(evaluate_cohort_flow(hostile)["mermaid"])
    assert "line2" in mermaid
    assert "\nline2" not in mermaid
    assert "<tags>" not in mermaid

    with pytest.raises(ValueError, match="non-negative integer"):
        evaluate_cohort_flow(
            CohortFlowSpec(
                flow_id="bool-01",
                title="Bool",
                design_profile="consort-2025",
                profile_version="1.0",
                primary_unit="participants",
                nodes=(FlowNode("a", "A", "inclusion", True, "participants"),),
                edges=(),
            )
        )


def test_validation_guards_empty_and_duplicate_and_denominator() -> None:
    with pytest.raises(ValueError, match="flow_id"):
        evaluate_cohort_flow(CohortFlowSpec("", "T", "consort-2025", "1.0", "participants", (), ()))

    with pytest.raises(ValueError, match="duplicate node_id"):
        evaluate_cohort_flow(
            CohortFlowSpec(
                "dup-node",
                "T",
                "consort-2025",
                "1.0",
                "participants",
                (
                    FlowNode("n1", "A", "inclusion", 1, "participants"),
                    FlowNode("n1", "B", "inclusion", 2, "participants"),
                ),
                (),
            )
        )

    with pytest.raises(ValueError, match="denominator"):
        evaluate_cohort_flow(
            CohortFlowSpec(
                "bad-denom",
                "T",
                "consort-2025",
                "1.0",
                "participants",
                (FlowNode("n1", "A", "inclusion", 10, "participants", denominator=5),),
                (),
            )
        )


def test_remaining_edge_and_node_guards() -> None:
    # Unsafe node ID
    with pytest.raises(ValueError, match="node_id"):
        evaluate_cohort_flow(
            CohortFlowSpec(
                "unsafe",
                "T",
                "consort-2025",
                "1.0",
                "participants",
                (FlowNode("1bad", "A", "inclusion", 1, "participants"),),
                (),
            )
        )

    # Duplicate exclusion reason_id
    with pytest.raises(ValueError, match="duplicate reason_id"):
        evaluate_cohort_flow(
            CohortFlowSpec(
                "dup-reason",
                "T",
                "consort-2025",
                "1.0",
                "participants",
                (
                    FlowNode(
                        "n1",
                        "A",
                        "inclusion",
                        5,
                        "participants",
                        denominator=10,
                        exclusions=(
                            ExclusionReason("r1", "One", 2, "participants"),
                            ExclusionReason("r1", "Two", 3, "participants"),
                        ),
                    ),
                ),
                (),
            )
        )

    # Unknown edge endpoints, self-loop, duplicate edge_id
    base_nodes = (
        FlowNode("a", "A", "screening", 10, "participants"),
        FlowNode("b", "B", "inclusion", 5, "participants"),
    )
    with pytest.raises(ValueError, match="unknown source_id"):
        evaluate_cohort_flow(
            CohortFlowSpec(
                "u1",
                "T",
                "consort-2025",
                "1.0",
                "participants",
                base_nodes,
                (FlowEdge("e1", "missing", "b", "participants"),),
            )
        )
    with pytest.raises(ValueError, match="unknown target_id"):
        evaluate_cohort_flow(
            CohortFlowSpec(
                "u2",
                "T",
                "consort-2025",
                "1.0",
                "participants",
                base_nodes,
                (FlowEdge("e1", "a", "missing", "participants"),),
            )
        )
    with pytest.raises(ValueError, match="self-loop"):
        evaluate_cohort_flow(
            CohortFlowSpec(
                "u3",
                "T",
                "consort-2025",
                "1.0",
                "participants",
                base_nodes,
                (FlowEdge("e1", "a", "a", "participants"),),
            )
        )
    with pytest.raises(ValueError, match="duplicate edge_id"):
        evaluate_cohort_flow(
            CohortFlowSpec(
                "u4",
                "T",
                "consort-2025",
                "1.0",
                "participants",
                base_nodes,
                (
                    FlowEdge("e1", "a", "b", "participants"),
                    FlowEdge("e1", "a", "b", "participants"),
                ),
            )
        )

    # Missing denominator with disjoint exclusions + uncounted edge in disjoint group
    result = evaluate_cohort_flow(
        CohortFlowSpec(
            "miss-denom",
            "T",
            "cohort-selection",
            "1.0",
            "participants",
            (
                FlowNode(
                    "a",
                    "A",
                    "eligibility",
                    10,
                    "participants",
                    exclusions=(ExclusionReason("r1", "Missing", 2, "participants"),),
                    exclusions_disjoint_exhaustive=True,
                ),
                FlowNode("b", "B", "inclusion", 5, "participants"),
            ),
            (FlowEdge("e1", "a", "b", "participants", count=None, disjoint_group="g1"),),
        )
    )
    nodes = object_rows(result["nodes"])
    assert nodes[0]["reconciliation_status"] == "not_reconciled_missing_denominator"
    assert "a --> b" in str(result["mermaid"])


def test_mermaid_normalizes_hyphenated_node_ids_without_collision() -> None:
    spec = CohortFlowSpec(
        flow_id="hyphen-01",
        title="Hyphenated node IDs",
        design_profile="cohort-selection",
        profile_version="1.0",
        primary_unit="participants",
        nodes=(
            FlowNode("arm-a", "Arm A", "allocation", 10, "participants"),
            FlowNode("arm_a", "Arm A Alt", "allocation", 10, "participants"),
            FlowNode("s1-excluded", "Excluded", "exclusion", 5, "participants"),
        ),
        edges=(
            FlowEdge("e1", "arm-a", "s1-excluded", "participants", count=5),
            FlowEdge("e2", "arm_a", "s1-excluded", "participants"),
        ),
    )
    result = evaluate_cohort_flow(spec)
    mermaid = str(result["mermaid"])
    assert '    arm_a["Arm A (n=10 participants)"]' in mermaid
    assert '    arm_a_2["Arm A Alt (n=10 participants)"]' in mermaid
    assert '    s1_excluded["Excluded (n=5 participants)"]' in mermaid
    assert '    arm_a -->|"5 participants"| s1_excluded' in mermaid
    assert "    arm_a_2 --> s1_excluded" in mermaid
    assert "arm-a" not in mermaid
    assert "s1-excluded" not in mermaid

    table = str(result["companion_table_markdown"])
    assert "| arm-a |" in table
    assert "| arm_a |" in table
    assert "| s1-excluded |" in table
