"""Tests for bounded capability-matched re-ranking helpers (DM06.3)."""

from __future__ import annotations

import pytest

from tools.decision_linking import NIL_ID
from tools.decision_reranking import (
    SCHEMA_VERSION,
    AssertionContext,
    RerankCandidate,
    RerankCase,
    evaluate_rerank_batch,
    evaluate_rerank_case,
)


def _candidates() -> tuple[RerankCandidate, ...]:
    return (
        RerankCandidate("c1", "Concept one", status="current"),
        RerankCandidate("c2", "Concept two", status="current"),
        RerankCandidate(NIL_ID, "No matching concept", status="current"),
    )


def test_single_choice_selects_clear_winner_and_emits_digest() -> None:
    case = RerankCase(
        case_id="sc-1",
        multiple=False,
        candidates=_candidates(),
        probabilities={"c1": 0.85, "c2": 0.10, NIL_ID: 0.05},
        gold_ids=("c1",),
    )
    res = evaluate_rerank_case(case)
    assert res["schema_version"] == SCHEMA_VERSION
    assert res["outcome"] == "selected"
    assert res["active_selected_ids"] == ["c1"]
    assert res["gold_in_candidates"] is True
    assert res["exact_match_full_pipeline"] is True
    assert res["exact_match_candidate_conditioned"] is True
    assert res["positive_assertion_eligible"] is True
    assert res["authority_label"] == "advisory_candidate"
    assert res["authorises_action"] is False
    assert res["clinical_qualification"] == "unqualified"
    digest = res["digest"]
    assert isinstance(digest, str)
    assert digest.startswith("sha256:")
    # Deterministic across repeat calls
    assert evaluate_rerank_case(case)["digest"] == digest


def test_single_choice_tie_and_below_threshold_are_ambiguous() -> None:
    tied = RerankCase(
        case_id="sc-tie",
        multiple=False,
        candidates=_candidates(),
        probabilities={"c1": 0.45, "c2": 0.45, NIL_ID: 0.10},
        gold_ids=("c1",),
    )
    res_tie = evaluate_rerank_case(tied)
    assert res_tie["outcome"] == "ambiguous"
    assert res_tie["active_selected_ids"] == []
    assert res_tie["exact_match_full_pipeline"] is False
    assert res_tie["exact_match_candidate_conditioned"] is False

    low = RerankCase(
        case_id="sc-low",
        multiple=False,
        candidates=_candidates(),
        probabilities={"c1": 0.40, "c2": 0.35, NIL_ID: 0.25},
        gold_ids=("c1",),
        threshold=0.5,
    )
    res_low = evaluate_rerank_case(low)
    assert res_low["outcome"] == "ambiguous"
    assert res_low["active_selected_ids"] == []


def test_nil_case_and_missing_gold_separation() -> None:
    nil_case = RerankCase(
        case_id="nil-1",
        multiple=False,
        candidates=_candidates(),
        probabilities={"c1": 0.10, "c2": 0.10, NIL_ID: 0.80},
        gold_ids=(),
    )
    res_nil = evaluate_rerank_case(nil_case)
    assert res_nil["outcome"] == "nil"
    assert res_nil["gold_is_nil"] is True
    assert res_nil["gold_in_candidates"] is True
    assert res_nil["exact_match_full_pipeline"] is True
    assert res_nil["exact_match_candidate_conditioned"] is True

    missing_gold = RerankCase(
        case_id="mg-1",
        multiple=False,
        candidates=_candidates(),
        probabilities={"c1": 0.80, "c2": 0.15, NIL_ID: 0.05},
        gold_ids=("c-absent",),
    )
    res_mg = evaluate_rerank_case(missing_gold)
    assert res_mg["gold_in_candidates"] is False
    assert res_mg["missing_gold_ids"] == ["c-absent"]
    assert res_mg["exact_match_full_pipeline"] is False
    assert res_mg["exact_match_candidate_conditioned"] is None


def test_inactive_code_is_rejected_from_active_selection() -> None:
    candidates = (
        RerankCandidate("old-1", "Retired code", status="inactive"),
        RerankCandidate("c2", "Current code", status="current"),
        RerankCandidate(NIL_ID, "No matching concept", status="current"),
    )
    single = RerankCase(
        case_id="inact-single",
        multiple=False,
        candidates=candidates,
        probabilities={"old-1": 0.90, "c2": 0.05, NIL_ID: 0.05},
        gold_ids=("c2",),
    )
    res_single = evaluate_rerank_case(single)
    assert res_single["outcome"] == "inactive_rejected"
    assert res_single["inactive_code_selected"] is True
    assert res_single["active_selected_ids"] == []
    assert res_single["exact_match_full_pipeline"] is False

    multi = RerankCase(
        case_id="inact-multi",
        multiple=True,
        candidates=candidates,
        probabilities={"old-1": 0.80, "c2": 0.70, NIL_ID: 0.10},
        gold_ids=("c2",),
    )
    res_multi = evaluate_rerank_case(multi)
    assert res_multi["outcome"] == "selected"
    assert res_multi["inactive_code_selected"] is True
    assert res_multi["active_selected_ids"] == ["c2"]
    assert res_multi["exact_match_full_pipeline"] is True


def test_multilabel_boundary_tie_and_empty_abstention() -> None:
    case = RerankCase(
        case_id="ml-1",
        multiple=True,
        candidates=_candidates(),
        probabilities={"c1": 0.80, "c2": 0.50, NIL_ID: 0.10},
        gold_ids=("c1", "c2"),
        threshold=0.5,
    )
    res = evaluate_rerank_case(case)
    assert res["outcome"] == "selected"
    assert res["active_selected_ids"] == ["c1"]
    assert res["boundary_ties"] == ["c2"]
    assert res["exact_match_full_pipeline"] is False

    abstain = RerankCase(
        case_id="ml-empty",
        multiple=True,
        candidates=_candidates(),
        probabilities={"c1": 0.20, "c2": 0.30, NIL_ID: 0.10},
        gold_ids=(),
    )
    res_abstain = evaluate_rerank_case(abstain)
    assert res_abstain["outcome"] == "abstained"
    assert res_abstain["exact_match_full_pipeline"] is True

    ml_nil = RerankCase(
        case_id="ml-nil",
        multiple=True,
        candidates=_candidates(),
        probabilities={"c1": 0.10, "c2": 0.20, NIL_ID: 0.80},
        gold_ids=(),
    )
    assert evaluate_rerank_case(ml_nil)["outcome"] == "nil"

    ml_inact = RerankCase(
        case_id="ml-inact",
        multiple=True,
        candidates=(
            RerankCandidate("old-1", "Retired", status="inactive"),
            RerankCandidate(NIL_ID, "No matching concept", status="current"),
        ),
        probabilities={"old-1": 0.80, NIL_ID: 0.10},
        gold_ids=(),
    )
    assert evaluate_rerank_case(ml_inact)["outcome"] == "inactive_rejected"


def test_assertion_context_gates_positive_eligibility() -> None:
    for ctx in (
        AssertionContext(negated=True),
        AssertionContext(uncertain=True),
        AssertionContext(experiencer="family"),
        AssertionContext(experiencer="other"),
        AssertionContext(experiencer="unknown"),
    ):
        case = RerankCase(
            case_id="assert-1",
            multiple=False,
            candidates=_candidates(),
            probabilities={"c1": 0.90, "c2": 0.05, NIL_ID: 0.05},
            gold_ids=("c1",),
            assertion=ctx,
        )
        res = evaluate_rerank_case(case)
        assert res["positive_assertion_eligible"] is False
        assert res["assertion_flags"] == {
            "negated": ctx.negated,
            "uncertain": ctx.uncertain,
            "experiencer": ctx.experiencer,
        }


def test_option_order_permutation_stability() -> None:
    stable = RerankCase(
        case_id="ord-stable",
        multiple=False,
        candidates=_candidates(),
        probabilities={"c1": 0.80, "c2": 0.15, NIL_ID: 0.05},
        gold_ids=("c1",),
        permuted_probabilities={NIL_ID: 0.06, "c2": 0.16, "c1": 0.78},
    )
    assert evaluate_rerank_case(stable)["option_order_stable"] is True

    unstable = RerankCase(
        case_id="ord-unstable",
        multiple=False,
        candidates=_candidates(),
        probabilities={"c1": 0.60, "c2": 0.35, NIL_ID: 0.05},
        gold_ids=("c1",),
        permuted_probabilities={NIL_ID: 0.05, "c2": 0.60, "c1": 0.35},
    )
    assert evaluate_rerank_case(unstable)["option_order_stable"] is False


def test_batch_separates_candidate_conditioned_and_full_pipeline_errors() -> None:
    cases = (
        RerankCase(
            case_id="b-ok",
            multiple=False,
            candidates=_candidates(),
            probabilities={"c1": 0.80, "c2": 0.15, NIL_ID: 0.05},
            gold_ids=("c1",),
        ),
        RerankCase(
            case_id="b-err",
            multiple=False,
            candidates=_candidates(),
            probabilities={"c1": 0.15, "c2": 0.80, NIL_ID: 0.05},
            gold_ids=("c1",),
        ),
        RerankCase(
            case_id="b-missing-gold",
            multiple=False,
            candidates=_candidates(),
            probabilities={"c1": 0.80, "c2": 0.15, NIL_ID: 0.05},
            gold_ids=("absent",),
        ),
        RerankCase(
            case_id="b-nil-ambig",
            multiple=False,
            candidates=_candidates(),
            probabilities={"c1": 0.40, "c2": 0.40, NIL_ID: 0.20},
            gold_ids=(),
            assertion=AssertionContext(negated=True),
            permuted_probabilities={"c1": 0.80, "c2": 0.10, NIL_ID: 0.10},
        ),
        RerankCase(
            case_id="b-inact",
            multiple=False,
            candidates=(
                RerankCandidate("old", "Retired", status="inactive"),
                RerankCandidate(NIL_ID, "No matching concept", status="current"),
            ),
            probabilities={"old": 0.90, NIL_ID: 0.10},
            gold_ids=(),
        ),
    )
    report = evaluate_rerank_batch(cases)
    assert report["full_pipeline_total"] == 5
    assert report["full_pipeline_errors"] == 4
    assert report["full_pipeline_error_rate"] == pytest.approx(4 / 5)
    assert report["candidate_conditioned_total"] == 4
    assert report["candidate_conditioned_errors"] == 3
    assert report["candidate_conditioned_error_rate"] == pytest.approx(3 / 4)
    assert report["missing_gold_cases"] == 1
    assert report["nil_cases"] == 2
    assert report["ambiguous_cases"] == 1
    assert report["inactive_code_flagged_cases"] == 1
    assert report["non_affirmative_assertion_cases"] == 1
    assert report["option_order_unstable_cases"] == 1
    assert report["authority_label"] == "advisory_candidate"
    assert report["authorises_action"] is False
    assert report["clinical_qualification"] == "unqualified"
    digest = report["digest"]
    assert isinstance(digest, str)
    assert digest.startswith("sha256:")


def test_validation_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="case_id"):
        evaluate_rerank_case(
            RerankCase("", False, _candidates(), {"c1": 0.8, "c2": 0.1, NIL_ID: 0.1}, ("c1",))
        )
    with pytest.raises(ValueError, match="duplicate"):
        evaluate_rerank_case(
            RerankCase(
                "dup",
                False,
                (RerankCandidate("c1", "a"), RerankCandidate("c1", "b")),
                {"c1": 1.0},
                ("c1",),
            )
        )
    with pytest.raises(ValueError, match="multiple=False"):
        evaluate_rerank_case(
            RerankCase(
                "two-gold",
                False,
                _candidates(),
                {"c1": 0.8, "c2": 0.1, NIL_ID: 0.1},
                ("c1", "c2"),
            )
        )
    with pytest.raises(ValueError, match="probabilities"):
        evaluate_rerank_case(RerankCase("keys", False, _candidates(), {"c1": 1.0}, ("c1",)))
    with pytest.raises(ValueError, match="probability"):
        evaluate_rerank_case(
            RerankCase("oob", False, _candidates(), {"c1": 1.2, "c2": 0.0, NIL_ID: 0.0}, ("c1",))
        )
    with pytest.raises(ValueError, match="threshold"):
        evaluate_rerank_case(
            RerankCase(
                "thr",
                False,
                _candidates(),
                {"c1": 0.8, "c2": 0.1, NIL_ID: 0.1},
                ("c1",),
                threshold=0.0,
            )
        )
    with pytest.raises(ValueError, match="experiencer"):
        evaluate_rerank_case(
            RerankCase(
                "exp",
                False,
                _candidates(),
                {"c1": 0.8, "c2": 0.1, NIL_ID: 0.1},
                ("c1",),
                assertion=AssertionContext(experiencer="clinician"),
            )
        )
    with pytest.raises(ValueError, match="empty"):
        evaluate_rerank_batch(())
    dup_case = RerankCase(
        "same", False, _candidates(), {"c1": 0.8, "c2": 0.1, NIL_ID: 0.1}, ("c1",)
    )
    with pytest.raises(ValueError, match="duplicate"):
        evaluate_rerank_batch((dup_case, dup_case))
    with pytest.raises(ValueError, match="non-empty"):
        evaluate_rerank_case(RerankCase("no-cand", False, (), {}, ()))
    with pytest.raises(ValueError, match="candidate_id"):
        evaluate_rerank_case(
            RerankCase("blank-cid", False, (RerankCandidate("", "x"),), {"": 1.0}, ())
        )
    with pytest.raises(ValueError, match="duplicate gold_ids"):
        evaluate_rerank_case(
            RerankCase(
                "dup-gold",
                True,
                _candidates(),
                {"c1": 0.8, "c2": 0.1, NIL_ID: 0.1},
                ("c1", "c1"),
            )
        )
    with pytest.raises(ValueError, match="real number"):
        evaluate_rerank_case(
            RerankCase(
                "bool-prob",
                False,
                _candidates(),
                {"c1": True, "c2": 0.0, NIL_ID: 0.0},
                ("c1",),
            )
        )
