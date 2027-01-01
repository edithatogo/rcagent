"""Tests for Track 17 DM09.1 frozen-comparison ledger and cascade attribution."""

from __future__ import annotations

import pytest

from tools.decision_frozen_comparison import (
    ComparisonAttempt,
    FrozenComparisonManifest,
    evaluate_frozen_comparison,
)
from tools.json_shapes import is_object, object_rows

PROTO = "sha256:" + "a" * 64
SRC = "sha256:" + "b" * 64
RAW_1 = "sha256:" + "1" * 64
RAW_2 = "sha256:" + "2" * 64
RAW_3 = "sha256:" + "3" * 64
RAW_4 = "sha256:" + "4" * 64


def _manifest() -> FrozenComparisonManifest:
    return FrozenComparisonManifest(
        comparison_id="cmp-001",
        task_id="dm-f01-intake",
        protocol_sha256=PROTO,
        source_manifest_sha256=SRC,
        planned_case_ids=("case-1", "case-2"),
        arms=(
            ("rules-v1", "rules"),
            ("classical-v1", "classical"),
            ("gen-v1", "generative"),
            ("dec-v1", "decision_only"),
            ("hybrid-v1", "hybrid_cascade"),
        ),
    )


def _full_attempts() -> list[ComparisonAttempt]:
    return [
        ComparisonAttempt(
            case_id="case-1",
            arm_id="rules-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="succeeded",
            raw_result_sha256=RAW_1,
            material_correct=True,
        ),
        ComparisonAttempt(
            case_id="case-2",
            arm_id="rules-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="abstained",
            raw_result_sha256=None,
            error_code="unsupported_syntax",
        ),
        ComparisonAttempt(
            case_id="case-1",
            arm_id="classical-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="succeeded",
            raw_result_sha256=RAW_2,
            material_correct=False,
        ),
        ComparisonAttempt(
            case_id="case-2",
            arm_id="classical-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="timeout",
            raw_result_sha256=None,
            error_code="deadline_exceeded",
        ),
        ComparisonAttempt(
            case_id="case-1",
            arm_id="gen-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="invalid",
            raw_result_sha256=RAW_3,
            error_code="schema_invalid",
        ),
        ComparisonAttempt(
            case_id="case-2",
            arm_id="gen-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="unavailable",
            raw_result_sha256=None,
            error_code="runtime_absent",
        ),
        ComparisonAttempt(
            case_id="case-1",
            arm_id="dec-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="error",
            raw_result_sha256=None,
            error_code="transport_error",
        ),
        ComparisonAttempt(
            case_id="case-2",
            arm_id="dec-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="succeeded",
            raw_result_sha256=RAW_4,
            material_correct=True,
        ),
        ComparisonAttempt(
            case_id="case-1",
            arm_id="hybrid-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="succeeded",
            raw_result_sha256=RAW_1,
            fallback_from_arm_id="dec-v1",
            fallback_succeeded=True,
            material_correct=True,
        ),
        ComparisonAttempt(
            case_id="case-2",
            arm_id="hybrid-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="succeeded",
            raw_result_sha256=RAW_4,
            material_correct=True,
        ),
    ]


def test_complete_comparison_preserves_all_attempts_and_attributes_fallback() -> None:
    result = evaluate_frozen_comparison(_manifest(), _full_attempts())

    assert result["schema_version"] == "dm09.1-frozen-comparison-1"
    assert result["ledger_complete"] is True
    assert result["actual_model_execution"] is False
    assert result["model_qualification"] == "unqualified"
    assert result["clinical_effectiveness"] == "unestablished"
    assert result["authority_label"] == "advisory_candidate"
    assert result["authorises_action"] is False
    assert isinstance(result["digest"], str)
    assert result["digest"].startswith("sha256:")

    assert result["total_planned_slots"] == 10
    assert result["total_attempted_slots"] == 10
    assert result["total_missing_slots"] == 0

    arm_map = {str(row["arm_id"]): row for row in object_rows(result["arms"])}
    rules_counts = arm_map["rules-v1"]["status_counts"]
    assert is_object(rules_counts)
    assert rules_counts["succeeded"] == 1
    assert rules_counts["abstained"] == 1
    dec_counts = arm_map["dec-v1"]["status_counts"]
    assert is_object(dec_counts)
    assert dec_counts["error"] == 1
    assert dec_counts["succeeded"] == 1
    assert arm_map["dec-v1"]["direct_success_count"] == 1
    assert arm_map["dec-v1"]["cascade_fallback_success_count"] == 0

    hybrid = arm_map["hybrid-v1"]
    assert hybrid["direct_success_count"] == 1
    assert hybrid["cascade_fallback_success_count"] == 1
    assert hybrid["direct_only_correct_count"] == 1
    assert hybrid["material_correct_count"] == 2
    assert hybrid["material_correct_denominator"] == 2

    attributions = result["cascade_attributions"]
    assert attributions == [
        {
            "case_id": "case-1",
            "cascade_arm_id": "hybrid-v1",
            "fallback_from_arm_id": "dec-v1",
            "material_correct": True,
            "raw_result_sha256": RAW_1,
        }
    ]


def test_deterministic_digest_independent_of_attempt_order() -> None:
    attempts = _full_attempts()
    forward = evaluate_frozen_comparison(_manifest(), attempts)
    reversed_res = evaluate_frozen_comparison(_manifest(), list(reversed(attempts)))
    assert forward["digest"] == reversed_res["digest"]
    assert forward["attempts"] == reversed_res["attempts"]


def test_missing_attempts_remain_in_denominators_and_mark_incomplete() -> None:
    attempts = _full_attempts()[:-2]
    result = evaluate_frozen_comparison(_manifest(), attempts)

    assert result["ledger_complete"] is False
    assert result["total_planned_slots"] == 10
    assert result["total_attempted_slots"] == 8
    assert result["total_missing_slots"] == 2
    assert result["missing_slots"] == [
        {"arm_id": "hybrid-v1", "case_id": "case-1"},
        {"arm_id": "hybrid-v1", "case_id": "case-2"},
    ]


def test_rejects_protocol_or_source_digest_drift() -> None:
    drift_proto = _full_attempts()
    drift_proto[0] = ComparisonAttempt(
        case_id="case-1",
        arm_id="rules-v1",
        protocol_sha256="sha256:" + "f" * 64,
        source_manifest_sha256=SRC,
        status="succeeded",
        raw_result_sha256=RAW_1,
        material_correct=True,
    )
    with pytest.raises(ValueError, match="protocol_sha256 mismatch"):
        evaluate_frozen_comparison(_manifest(), drift_proto)

    drift_src = _full_attempts()
    drift_src[0] = ComparisonAttempt(
        case_id="case-1",
        arm_id="rules-v1",
        protocol_sha256=PROTO,
        source_manifest_sha256="sha256:" + "e" * 64,
        status="succeeded",
        raw_result_sha256=RAW_1,
        material_correct=True,
    )
    with pytest.raises(ValueError, match="source_manifest_sha256 mismatch"):
        evaluate_frozen_comparison(_manifest(), drift_src)


def test_rejects_invalid_manifest_fields() -> None:
    with pytest.raises(ValueError, match="comparison_id"):
        evaluate_frozen_comparison(
            FrozenComparisonManifest(
                comparison_id="  ",
                task_id="t",
                protocol_sha256=PROTO,
                source_manifest_sha256=SRC,
                planned_case_ids=("c1",),
                arms=(("r1", "rules"),),
            ),
            [],
        )
    with pytest.raises(ValueError, match="protocol_sha256"):
        evaluate_frozen_comparison(
            FrozenComparisonManifest(
                comparison_id="cmp",
                task_id="t",
                protocol_sha256="md5:123",
                source_manifest_sha256=SRC,
                planned_case_ids=("c1",),
                arms=(("r1", "rules"),),
            ),
            [],
        )
    with pytest.raises(ValueError, match="planned_case_ids"):
        evaluate_frozen_comparison(
            FrozenComparisonManifest(
                comparison_id="cmp",
                task_id="t",
                protocol_sha256=PROTO,
                source_manifest_sha256=SRC,
                planned_case_ids=("c1", "c1"),
                arms=(("r1", "rules"),),
            ),
            [],
        )
    with pytest.raises(ValueError, match="planned_case_ids must not be empty"):
        evaluate_frozen_comparison(
            FrozenComparisonManifest(
                comparison_id="cmp",
                task_id="t",
                protocol_sha256=PROTO,
                source_manifest_sha256=SRC,
                planned_case_ids=(),
                arms=(("r1", "rules"),),
            ),
            [],
        )
    with pytest.raises(ValueError, match="arms"):
        evaluate_frozen_comparison(
            FrozenComparisonManifest(
                comparison_id="cmp",
                task_id="t",
                protocol_sha256=PROTO,
                source_manifest_sha256=SRC,
                planned_case_ids=("c1",),
                arms=(),
            ),
            [],
        )
    with pytest.raises(ValueError, match="duplicate arm_id"):
        evaluate_frozen_comparison(
            FrozenComparisonManifest(
                comparison_id="cmp",
                task_id="t",
                protocol_sha256=PROTO,
                source_manifest_sha256=SRC,
                planned_case_ids=("c1",),
                arms=(("r1", "rules"), ("r1", "classical")),
            ),
            [],
        )


def test_rejects_fallback_on_non_cascade_arm_or_invalid_status() -> None:
    manifest = _manifest()
    bad_non_cascade = [
        ComparisonAttempt(
            case_id="case-1",
            arm_id="rules-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="succeeded",
            raw_result_sha256=RAW_1,
            fallback_from_arm_id="dec-v1",
            fallback_succeeded=True,
            material_correct=True,
        )
    ]
    with pytest.raises(ValueError, match="hybrid_cascade"):
        evaluate_frozen_comparison(manifest, bad_non_cascade)

    bad_unknown_fb = [
        ComparisonAttempt(
            case_id="case-1",
            arm_id="hybrid-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="succeeded",
            raw_result_sha256=RAW_1,
            fallback_from_arm_id="no-such-arm",
            fallback_succeeded=True,
            material_correct=True,
        )
    ]
    with pytest.raises(ValueError, match="unknown fallback_from_arm_id"):
        evaluate_frozen_comparison(manifest, bad_unknown_fb)

    bad_self = [
        ComparisonAttempt(
            case_id="case-1",
            arm_id="hybrid-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="succeeded",
            raw_result_sha256=RAW_1,
            fallback_from_arm_id="hybrid-v1",
            fallback_succeeded=True,
            material_correct=True,
        )
    ]
    with pytest.raises(ValueError, match="fallback_from_arm_id"):
        evaluate_frozen_comparison(manifest, bad_self)

    bad_flag = [
        ComparisonAttempt(
            case_id="case-1",
            arm_id="hybrid-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="succeeded",
            raw_result_sha256=RAW_1,
            fallback_succeeded=True,
            material_correct=True,
        )
    ]
    with pytest.raises(ValueError, match="fallback_succeeded"):
        evaluate_frozen_comparison(manifest, bad_flag)

    bad_failed_flag = [
        ComparisonAttempt(
            case_id="case-1",
            arm_id="hybrid-v1",
            protocol_sha256=PROTO,
            source_manifest_sha256=SRC,
            status="error",
            raw_result_sha256=None,
            fallback_from_arm_id="dec-v1",
            fallback_succeeded=True,
        )
    ]
    with pytest.raises(ValueError, match="fallback_succeeded"):
        evaluate_frozen_comparison(manifest, bad_failed_flag)


def test_rejects_unknown_duplicate_and_malformed_attempts() -> None:
    manifest = _manifest()
    with pytest.raises(ValueError, match="unknown case_id"):
        evaluate_frozen_comparison(
            manifest,
            [
                ComparisonAttempt(
                    case_id="case-99",
                    arm_id="rules-v1",
                    protocol_sha256=PROTO,
                    source_manifest_sha256=SRC,
                    status="abstained",
                    raw_result_sha256=None,
                )
            ],
        )
    with pytest.raises(ValueError, match="unknown arm_id"):
        evaluate_frozen_comparison(
            manifest,
            [
                ComparisonAttempt(
                    case_id="case-1",
                    arm_id="missing-arm",
                    protocol_sha256=PROTO,
                    source_manifest_sha256=SRC,
                    status="abstained",
                    raw_result_sha256=None,
                )
            ],
        )
    dup = ComparisonAttempt(
        case_id="case-1",
        arm_id="rules-v1",
        protocol_sha256=PROTO,
        source_manifest_sha256=SRC,
        status="abstained",
        raw_result_sha256=None,
    )
    with pytest.raises(ValueError, match="duplicate attempt"):
        evaluate_frozen_comparison(manifest, [dup, dup])
    with pytest.raises(ValueError, match="raw_result_sha256"):
        evaluate_frozen_comparison(
            manifest,
            [
                ComparisonAttempt(
                    case_id="case-1",
                    arm_id="rules-v1",
                    protocol_sha256=PROTO,
                    source_manifest_sha256=SRC,
                    status="succeeded",
                    raw_result_sha256=None,
                )
            ],
        )
    with pytest.raises(ValueError, match="raw_result_sha256"):
        evaluate_frozen_comparison(
            manifest,
            [
                ComparisonAttempt(
                    case_id="case-1",
                    arm_id="rules-v1",
                    protocol_sha256=PROTO,
                    source_manifest_sha256=SRC,
                    status="error",
                    raw_result_sha256="not-a-digest",
                )
            ],
        )
    with pytest.raises(ValueError, match="material_correct"):
        evaluate_frozen_comparison(
            manifest,
            [
                ComparisonAttempt(
                    case_id="case-1",
                    arm_id="rules-v1",
                    protocol_sha256=PROTO,
                    source_manifest_sha256=SRC,
                    status="error",
                    raw_result_sha256=None,
                    material_correct=True,
                )
            ],
        )


def test_cascade_succeeded_without_fallback_success_counts_as_direct() -> None:
    manifest = _manifest()
    result = evaluate_frozen_comparison(
        manifest,
        [
            ComparisonAttempt(
                case_id="case-1",
                arm_id="hybrid-v1",
                protocol_sha256=PROTO,
                source_manifest_sha256=SRC,
                status="succeeded",
                raw_result_sha256=RAW_1,
                fallback_from_arm_id="dec-v1",
                fallback_succeeded=False,
                material_correct=True,
            ),
        ],
    )
    arm_map = {str(row["arm_id"]): row for row in object_rows(result["arms"])}
    hybrid = arm_map["hybrid-v1"]
    hybrid_counts = hybrid["status_counts"]
    assert is_object(hybrid_counts)
    assert hybrid_counts["succeeded"] == 1
    assert hybrid["direct_success_count"] == 1
    assert hybrid["cascade_fallback_success_count"] == 0
    assert hybrid["direct_only_correct_count"] == 1
    assert result["cascade_attributions"] == []
