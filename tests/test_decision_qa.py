"""Unit tests for Track 17 DM05.4 bounded QA rubrics and deterministic context selection."""

from __future__ import annotations

import pytest

from tools.decision_qa import (
    ACTION_CRITERIA,
    ALL_QA_CRITERIA,
    CONCERN_CRITERIA,
    FORBIDDEN_LABELS,
    ContextItem,
    CriterionScore,
    RiskRubricResult,
    compare_risk_statements,
    evaluate_qa_rubrics,
    select_qa_context,
)
from tools.json_shapes import is_object


def _full_passing_scores() -> list[CriterionScore]:
    scores: list[CriterionScore] = []
    for criterion in CONCERN_CRITERIA:
        scores.append(
            CriterionScore(
                criterion=criterion,
                kind="noul",
                value=0.9,
                source_anchor_id=f"anchor:{criterion}",
                question=f"Does the draft satisfy {criterion}?",
                critical=(criterion == "evidence_linkage"),
            )
        )
    for criterion in ACTION_CRITERIA:
        scores.append(
            CriterionScore(
                criterion=criterion,
                kind="score",
                value=3,
                source_anchor_id=f"anchor:{criterion}",
                question=f"How specific is {criterion}?",
                critical=False,
                max_score=4,
            )
        )
    return scores


def test_evaluate_separates_concern_and_action_criteria_without_composite_or_blame_labels() -> None:
    report = evaluate_qa_rubrics(_full_passing_scores())

    assert report["status"] == "criteria_met_advisory"
    assert report["composite_score_withheld"] is True
    assert "composite_score" not in report
    assert report["critical_failures"] == []
    assert report["unassessed_criteria"] == []

    concern = report["concern_coverage"]
    action = report["corrective_action_criteria"]
    assert is_object(concern)
    assert is_object(action)
    assert set(concern.keys()) == set(CONCERN_CRITERIA)
    assert set(action.keys()) == set(ACTION_CRITERIA)
    assert set(concern.keys()) | set(action.keys()) == set(ALL_QA_CRITERIA)

    rendered = str(report).lower()
    for forbidden in FORBIDDEN_LABELS:
        assert f"'{forbidden}'" not in rendered
    digest = report["digest"]
    assert isinstance(digest, str)
    assert digest.startswith("sha256:")


def test_critical_failure_cannot_be_hidden_by_high_other_scores() -> None:
    scores = [
        CriterionScore(
            criterion=item.criterion,
            kind=item.kind,
            value=0.1 if item.criterion == "evidence_linkage" else item.value,
            source_anchor_id=item.source_anchor_id,
            question=item.question,
            critical=item.critical,
            max_score=item.max_score,
        )
        for item in _full_passing_scores()
    ]
    report = evaluate_qa_rubrics(scores)

    assert report["status"] == "critical_failure"
    assert report["critical_failures"] == ["evidence_linkage"]
    assert report["composite_score_withheld"] is True


def test_unassessed_critical_criterion_blocks_advisory_pass() -> None:
    scores = [
        CriterionScore(
            criterion="evidence_linkage",
            kind="noul",
            value=None,
            source_anchor_id="anchor:evidence_linkage",
            question="Are claims linked to sources?",
            critical=True,
        ),
        CriterionScore(
            criterion="owner_timeframe",
            kind="score",
            value=4,
            source_anchor_id="anchor:owner",
            question="Is owner and timeframe explicit?",
        ),
    ]
    report = evaluate_qa_rubrics(scores)

    assert report["status"] == "critical_failure"
    unassessed = report["unassessed_criteria"]
    critical_failures = report["critical_failures"]
    assert isinstance(unassessed, list)
    assert isinstance(critical_failures, list)
    assert "evidence_linkage" in unassessed
    assert "evidence_linkage" in critical_failures


def test_non_critical_failure_sets_review_required() -> None:
    scores = [
        CriterionScore(
            criterion=item.criterion,
            kind=item.kind,
            value=1 if item.criterion == "owner_timeframe" else item.value,
            source_anchor_id=item.source_anchor_id,
            question=item.question,
            critical=item.critical,
            max_score=item.max_score,
        )
        for item in _full_passing_scores()
    ]
    report = evaluate_qa_rubrics(scores, score_fail_threshold=1)

    assert report["status"] == "review_required"
    assert report["critical_failures"] == []


def test_evaluate_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="unknown QA criterion"):
        evaluate_qa_rubrics(
            [
                CriterionScore(
                    criterion="blame_score",
                    kind="noul",
                    value=0.5,
                    source_anchor_id="a1",
                    question="Invalid?",
                )
            ]
        )

    with pytest.raises(ValueError, match="source_anchor_id"):
        evaluate_qa_rubrics(
            [
                CriterionScore(
                    criterion="evidence_linkage",
                    kind="noul",
                    value=0.8,
                    source_anchor_id="   ",
                    question="Linked?",
                )
            ]
        )

    duplicate_item = CriterionScore(
        criterion="evidence_linkage",
        kind="noul",
        value=0.8,
        source_anchor_id="a1",
        question="Linked?",
    )
    with pytest.raises(ValueError, match="duplicate criterion"):
        evaluate_qa_rubrics([duplicate_item, duplicate_item])

    with pytest.raises(ValueError, match="out of range"):
        evaluate_qa_rubrics(
            [
                CriterionScore(
                    criterion="evidence_linkage",
                    kind="noul",
                    value=1.2,
                    source_anchor_id="a1",
                    question="Linked?",
                )
            ]
        )

    with pytest.raises(ValueError, match="boolean"):
        evaluate_qa_rubrics(
            [
                CriterionScore(
                    criterion="owner_timeframe",
                    kind="score",
                    value=True,
                    source_anchor_id="a1",
                    question="Owner?",
                )
            ]
        )


def test_compare_risk_statements_requires_same_rubric_and_preserves_missing() -> None:
    first = RiskRubricResult(
        statement_id="risk-a",
        rubric_id="risk-rubric-v1",
        scores={"likelihood": 2, "severity": 4, "uncertainty_preservation": None},
    )
    second = RiskRubricResult(
        statement_id="risk-b",
        rubric_id="risk-rubric-v1",
        scores={"likelihood": 3, "severity": 4, "uncertainty_preservation": 2},
    )
    result = compare_risk_statements(first, second)

    assert result["rubric_id"] == "risk-rubric-v1"
    assert result["composite_score_withheld"] is True
    assert result["deltas"] == {
        "likelihood": 1,
        "severity": 0,
        "uncertainty_preservation": None,
    }
    assert result["missing_pairs"] == ["uncertainty_preservation"]

    mismatched = RiskRubricResult(
        statement_id="risk-c",
        rubric_id="risk-rubric-v2",
        scores={"likelihood": 1, "severity": 2, "uncertainty_preservation": 1},
    )
    with pytest.raises(ValueError, match="rubric_id"):
        compare_risk_statements(first, mismatched)

    different_keys = RiskRubricResult(
        statement_id="risk-d",
        rubric_id="risk-rubric-v1",
        scores={"likelihood": 1},
    )
    with pytest.raises(ValueError, match="criterion keys"):
        compare_risk_statements(first, different_keys)


def test_select_qa_context_preserves_critical_opposing_and_terminal_deterministically() -> None:
    items = [
        ContextItem(item_id="普通-1", text="x" * 30, source_anchor_id="a1", priority=100),
        ContextItem(
            item_id="opp-1",
            text="y" * 20,
            source_anchor_id="a2",
            opposing=True,
            priority=0,
        ),
        ContextItem(
            item_id="crit-1",
            text="z" * 20,
            source_anchor_id="a3",
            critical=True,
            priority=0,
        ),
        ContextItem(
            item_id="term-1",
            text="t" * 15,
            source_anchor_id="a4",
            terminal=True,
            priority=0,
        ),
        ContextItem(item_id="low-1", text="w" * 10, source_anchor_id="a5", priority=1),
    ]
    res1 = select_qa_context(items, max_chars=60)
    res2 = select_qa_context(list(reversed(items)), max_chars=60)

    assert res1 == res2
    assert res1["selected_ids"] == ["term-1", "crit-1", "opp-1"]
    assert res1["omitted_ids"] == ["普通-1", "low-1"]
    assert res1["unfitted_protected_ids"] == []
    assert res1["budget_exhausted_for_protected"] is False
    assert res1["used_chars"] == 55
    assert res1["preserved_critical_ids"] == ["crit-1"]
    assert res1["preserved_opposing_ids"] == ["opp-1"]
    assert res1["preserved_terminal_ids"] == ["term-1"]


def test_select_qa_context_flags_unfitted_protected_items_instead_of_dropping_silently() -> None:
    items = [
        ContextItem(
            item_id="crit-big",
            text="a" * 50,
            source_anchor_id="a1",
            critical=True,
        ),
        ContextItem(item_id="small", text="b" * 10, source_anchor_id="a2", priority=5),
    ]
    result = select_qa_context(items, max_chars=20)

    assert result["selected_ids"] == ["small"]
    assert result["unfitted_protected_ids"] == ["crit-big"]
    assert result["budget_exhausted_for_protected"] is True
    assert result["used_chars"] == 10


def test_select_qa_context_rejects_invalid_budget_and_duplicates() -> None:
    item = ContextItem(item_id="x1", text="ok", source_anchor_id="a1")
    with pytest.raises(ValueError, match="max_chars"):
        select_qa_context([item], max_chars=-1)
    with pytest.raises(ValueError, match="duplicate item_id"):
        select_qa_context([item, item], max_chars=10)
    with pytest.raises(ValueError, match="priority"):
        select_qa_context(
            [ContextItem(item_id="p1", text="ok", source_anchor_id="a1", priority=True)],
            max_chars=10,
        )


def test_boundary_validation_and_incomplete_status() -> None:
    with pytest.raises(ValueError, match="max_score"):
        evaluate_qa_rubrics(
            [
                CriterionScore(
                    criterion="owner_timeframe",
                    kind="score",
                    value=1,
                    source_anchor_id="a1",
                    question="Owner?",
                    max_score=0,
                )
            ]
        )
    with pytest.raises(ValueError, match="unsupported criterion kind"):
        evaluate_qa_rubrics(
            [
                CriterionScore(
                    criterion="owner_timeframe",
                    kind="free_text",
                    value=None,
                    source_anchor_id="a1",
                    question="Owner?",
                )
            ]
        )
    with pytest.raises(ValueError, match="integer"):
        evaluate_qa_rubrics(
            [
                CriterionScore(
                    criterion="owner_timeframe",
                    kind="score",
                    value=1.5,
                    source_anchor_id="a1",
                    question="Owner?",
                )
            ]
        )
    with pytest.raises(ValueError, match="out of range"):
        evaluate_qa_rubrics(
            [
                CriterionScore(
                    criterion="owner_timeframe",
                    kind="score",
                    value=5,
                    source_anchor_id="a1",
                    question="Owner?",
                    max_score=4,
                )
            ]
        )
    with pytest.raises(ValueError, match="noul_fail_threshold"):
        evaluate_qa_rubrics([], noul_fail_threshold=1.5)
    with pytest.raises(ValueError, match="score_fail_threshold"):
        evaluate_qa_rubrics([], score_fail_threshold=-1)
    with pytest.raises(ValueError, match="finite"):
        evaluate_qa_rubrics(
            [
                CriterionScore(
                    criterion="evidence_linkage",
                    kind="noul",
                    value=float("nan"),
                    source_anchor_id="a1",
                    question="Linked?",
                )
            ]
        )

    incomplete = evaluate_qa_rubrics(
        [
            CriterionScore(
                criterion="owner_timeframe",
                kind="score",
                value=None,
                source_anchor_id="a1",
                question="Owner?",
                critical=False,
            )
        ]
    )
    assert incomplete["status"] == "incomplete"

    float_cmp = compare_risk_statements(
        RiskRubricResult("s1", "r1", {"p": 0.2}),
        RiskRubricResult("s2", "r1", {"p": 0.5}),
    )
    assert float_cmp["deltas"] == {"p": 0.3}
