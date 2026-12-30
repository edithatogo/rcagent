"""TDD unit tests for bounded source-linked extraction and ordinal review (DM05.2)."""

from __future__ import annotations

from hashlib import sha256
from typing import cast

import pytest

from tools.decision_extraction import (
    SCHEMA_VERSION,
    ExtractionCandidate,
    ExtractionKind,
    LabelDirection,
    OrdinalRubric,
    RubricDomain,
    TemporalUncertainty,
    evaluate_extraction_and_rubrics,
)
from tools.decision_model_contracts import SourceAnchor
from tools.json_shapes import object_rows


def _make_anchor(
    text: str = "Dose 5 mg administered on 2026-11-01",
    *,
    anchor_id: str = "anc-1",
    source_id: str = "src-1",
    case_id: str = "case-1",
    view_id: str = "view-1",
    start_byte: int = 0,
    end_byte: int | None = None,
    permitted: bool = True,
    unit: str | None = None,
) -> SourceAnchor:
    raw = text.encode("utf-8")
    return SourceAnchor(
        anchor_id=anchor_id,
        source_id=source_id,
        case_id=case_id,
        view_id=view_id,
        source_hash=sha256(raw).hexdigest(),
        raw_bytes=raw,
        start_byte=start_byte,
        end_byte=len(raw) if end_byte is None else end_byte,
        permitted=permitted,
        unit=unit,
    )


def test_extraction_preserves_byte_provenance_units_and_temporal_axes() -> None:
    raw_text = "Dose 5 mg given ~14:00; recorded 2026-11-02"
    raw = raw_text.encode("utf-8")
    start = raw_text.index("5 mg")
    end = start + len("5 mg")
    anchor = _make_anchor(raw_text, anchor_id="anc-dose", start_byte=start, end_byte=end, unit="mg")

    candidates = [
        ExtractionCandidate(
            candidate_id="dose-1",
            kind="number",
            value=5,
            found_probability=0.5,
            anchor=anchor,
            unit="mg",
            temporal_uncertainty="approximate",
            occurred_at_utc="2026-11-01T14:00:00Z",
            available_at_utc="2026-11-02T09:00:00Z",
        ),
        ExtractionCandidate(
            candidate_id="event-date",
            kind="date",
            value="2026-11-01",
            found_probability=0.9,
            anchor=_make_anchor(raw_text, anchor_id="anc-date"),
            temporal_uncertainty="bounded_interval",
        ),
        ExtractionCandidate(
            candidate_id="note-text",
            kind="text",
            value="given ~14:00",
            found_probability=0.499,
            anchor=_make_anchor(raw_text, anchor_id="anc-text"),
        ),
        ExtractionCandidate(
            candidate_id="unknown-prob",
            kind="text",
            value=None,
            found_probability=None,
            anchor=_make_anchor(raw_text, anchor_id="anc-unk"),
        ),
    ]

    result = evaluate_extraction_and_rubrics("case-1", "view-1", candidates)
    assert result["schema_version"] == SCHEMA_VERSION
    assert result["advisory_only"] is True
    assert result["composite_score"] is None
    assert isinstance(result["digest"], str)
    assert result["digest"].startswith("sha256:")
    assert len(result["digest"]) == 71

    rows = object_rows(result["extractions"])
    by_id = {str(row["candidate_id"]): row for row in rows}

    dose = by_id["dose-1"]
    assert dose["status"] == "accepted_candidate"
    assert dose["unit"] == "mg"
    assert dose["temporal_uncertainty"] == "approximate"
    assert dose["occurred_at_utc"] == "2026-11-01T14:00:00Z"
    assert dose["available_at_utc"] == "2026-11-02T09:00:00Z"
    assert dose["start_byte"] == start
    assert dose["end_byte"] == end
    assert dose["span_utf8_hash"] == sha256(raw[start:end]).hexdigest()
    assert "raw_bytes" not in dose

    assert by_id["event-date"]["status"] == "accepted_candidate"
    assert by_id["event-date"]["temporal_uncertainty"] == "bounded_interval"
    assert by_id["note-text"]["status"] == "below_threshold"
    assert by_id["unknown-prob"]["status"] == "unknown"


def test_unpermitted_anchor_is_blocked_without_emitting_value() -> None:
    anchor = _make_anchor("Restricted patient note", anchor_id="anc-priv", permitted=False)
    candidate = ExtractionCandidate(
        candidate_id="secret-text",
        kind="text",
        value="Restricted patient note",
        found_probability=0.99,
        anchor=anchor,
    )

    result = evaluate_extraction_and_rubrics("case-1", "view-1", [candidate])
    assert result["extractions"] == []
    blocked = object_rows(result["blocked_unpermitted"])
    assert len(blocked) == 1
    assert blocked[0]["candidate_id"] == "secret-text"
    assert blocked[0]["reason"] == "unpermitted_anchor"
    assert "value" not in blocked[0]


def test_ordinal_rubrics_handle_reversed_direction_tail_risk_and_unqualified_withholding() -> None:
    ascending = OrdinalRubric(
        rubric_id="sev-asc",
        domain="severity",
        labels=("low", "moderate", "high", "catastrophic"),
        direction="ascending",
        probabilities=(0.1, 0.2, 0.4, 0.3),
        source_qualified=True,
        tail_index=2,
        tail_probability_threshold=0.5,
    )
    descending = OrdinalRubric(
        rubric_id="harm-desc",
        domain="harm",
        labels=("catastrophic", "high", "moderate", "low"),
        direction="descending",
        probabilities=(0.3, 0.4, 0.2, 0.1),
        source_qualified=True,
        tail_index=2,
        tail_probability_threshold=0.5,
    )
    unqualified = OrdinalRubric(
        rubric_id="rep-unqual",
        domain="reportability",
        labels=("no", "yes"),
        direction="ascending",
        probabilities=(0.2, 0.8),
        source_qualified=False,
    )

    result = evaluate_extraction_and_rubrics(
        "case-1",
        "view-1",
        (),
        [ascending, descending, unqualified],
    )
    assert result["composite_score"] is None
    assert result["any_tail_risk_flagged"] is True

    rubrics = {str(r["rubric_id"]): r for r in object_rows(result["rubrics"])}
    assert set(rubrics.keys()) == {"sev-asc", "harm-desc"}

    sev = rubrics["sev-asc"]
    harm = rubrics["harm-desc"]
    assert sev["canonical_labels"] == ["low", "moderate", "high", "catastrophic"]
    assert harm["canonical_labels"] == ["low", "moderate", "high", "catastrophic"]
    assert sev["expected_risk_rank"] == pytest.approx(harm["expected_risk_rank"])
    assert sev["tail_risk_probability"] == pytest.approx(0.7)
    assert harm["tail_risk_probability"] == pytest.approx(0.7)
    assert sev["tail_risk_flagged"] is True
    assert harm["tail_risk_flagged"] is True
    assert sev["mode_label"] == "high"
    assert harm["mode_label"] == "high"

    withheld = object_rows(result["withheld_rubrics"])
    assert len(withheld) == 1
    assert withheld[0]["rubric_id"] == "rep-unqual"
    assert withheld[0]["status"] == "withheld_unqualified"
    assert withheld[0]["expected_risk_rank"] is None
    assert withheld[0]["tail_risk_flagged"] is False


def test_default_tail_index_uses_highest_risk_level_and_no_flag_when_below() -> None:
    rubric = OrdinalRubric(
        rubric_id="rep-1",
        domain="reportability",
        labels=("not_reportable", "review", "mandatory"),
        direction="ascending",
        probabilities=(0.7, 0.2, 0.1),
        source_qualified=True,
        tail_probability_threshold=0.25,
    )
    result = evaluate_extraction_and_rubrics("case-1", "view-1", (), [rubric])
    assert result["any_tail_risk_flagged"] is False
    row = object_rows(result["rubrics"])[0]
    assert row["tail_index"] == 2
    assert row["tail_risk_probability"] == pytest.approx(0.1)
    assert row["tail_risk_flagged"] is False


def test_validation_rejects_mismatched_views_conflicting_units_and_invalid_inputs() -> None:
    bad_view = _make_anchor("text", case_id="other-case")
    with pytest.raises(ValueError, match=r"anchor\.case_id"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "text", "text", 0.6, bad_view)],
        )

    bad_view_id = _make_anchor("text", view_id="other-view")
    with pytest.raises(ValueError, match=r"anchor\.view_id"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "text", "text", 0.6, bad_view_id)],
        )

    bad_span = _make_anchor("abc", start_byte=2, end_byte=10)
    with pytest.raises(ValueError, match="byte span"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "text", "abc", 0.6, bad_span)],
        )

    unit_anchor = _make_anchor("5 mg", unit="mg")
    with pytest.raises(ValueError, match="Conflicting units"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "number", 5, 0.6, unit_anchor, unit="mcg")],
        )

    ok_anchor = _make_anchor("5 mg")
    with pytest.raises(ValueError, match="Duplicate candidate_id"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [
                ExtractionCandidate("dup", "number", 5, 0.6, ok_anchor),
                ExtractionCandidate("dup", "number", 5, 0.6, ok_anchor),
            ],
        )

    with pytest.raises(ValueError, match="number value"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "number", True, 0.6, ok_anchor)],
        )

    with pytest.raises(ValueError, match="ISO-8601"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "date", "not-a-date", 0.6, ok_anchor)],
        )

    with pytest.raises(ValueError, match=r"sum to 1\.0"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            (),
            [OrdinalRubric("r1", "severity", ("low", "high"), "ascending", (0.2, 0.2), True)],
        )

    with pytest.raises(ValueError, match="tail_index"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            (),
            [
                OrdinalRubric(
                    "r1",
                    "severity",
                    ("low", "high"),
                    "ascending",
                    (0.5, 0.5),
                    True,
                    tail_index=5,
                )
            ],
        )


def test_digest_is_deterministic_across_reordered_inputs() -> None:
    a1 = _make_anchor("one", anchor_id="a1")
    a2 = _make_anchor("two", anchor_id="a2")
    c1 = ExtractionCandidate("c1", "text", "one", 0.8, a1)
    c2 = ExtractionCandidate("c2", "text", "two", 0.7, a2)
    r1 = OrdinalRubric("r1", "severity", ("low", "high"), "ascending", (0.6, 0.4), True)
    r2 = OrdinalRubric("r2", "harm", ("low", "high"), "ascending", (0.5, 0.5), True)

    res_a = evaluate_extraction_and_rubrics("case-1", "view-1", [c1, c2], [r1, r2])
    res_b = evaluate_extraction_and_rubrics("case-1", "view-1", [c2, c1], [r2, r1])
    assert res_a["digest"] == res_b["digest"]
    assert res_a == res_b


def test_validation_edge_branches() -> None:
    anchor = _make_anchor("5 mg")

    with pytest.raises(ValueError, match="non-empty string"):
        evaluate_extraction_and_rubrics("  ", "view-1", ())

    with pytest.raises(ValueError, match="probability"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "text", "a", 1.5, anchor)],
        )

    with pytest.raises(ValueError, match="probability"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "text", "a", cast(float, True), anchor)],
        )

    with pytest.raises(ValueError, match="threshold"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "text", "a", 0.5, anchor, threshold=1.0)],
        )

    with pytest.raises(ValueError, match="threshold"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "text", "a", 0.5, anchor, threshold=cast(float, False))],
        )

    with pytest.raises(ValueError, match="finite"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "number", float("nan"), 0.5, anchor)],
        )

    with pytest.raises(ValueError, match="date value must be an ISO-8601 date string"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "date", 20261101, 0.5, anchor)],
        )

    with pytest.raises(ValueError, match="timestamp"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", "text", "a", 0.5, anchor, occurred_at_utc="bad-ts")],
        )

    with pytest.raises(ValueError, match="Unsupported extraction kind"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [ExtractionCandidate("c1", cast(ExtractionKind, "bogus"), "a", 0.5, anchor)],
        )

    with pytest.raises(ValueError, match="Unsupported temporal_uncertainty"):
        evaluate_extraction_and_rubrics(
            "case-1",
            "view-1",
            [
                ExtractionCandidate(
                    "c1",
                    "text",
                    "a",
                    0.5,
                    anchor,
                    temporal_uncertainty=cast(TemporalUncertainty, "maybe"),
                )
            ],
        )

    dup_r = OrdinalRubric("dup", "severity", ("low", "high"), "ascending", (0.5, 0.5), True)
    with pytest.raises(ValueError, match="Duplicate rubric_id"):
        evaluate_extraction_and_rubrics("case-1", "view-1", (), [dup_r, dup_r])

    bad_domain = OrdinalRubric(
        "r1", cast(RubricDomain, "other"), ("low", "high"), "ascending", (0.5, 0.5), True
    )
    with pytest.raises(ValueError, match="Unsupported rubric domain"):
        evaluate_extraction_and_rubrics("case-1", "view-1", (), [bad_domain])

    bad_dir = OrdinalRubric(
        "r1", "severity", ("low", "high"), cast(LabelDirection, "sideways"), (0.5, 0.5), True
    )
    with pytest.raises(ValueError, match="Unsupported rubric direction"):
        evaluate_extraction_and_rubrics("case-1", "view-1", (), [bad_dir])

    dup_labels = OrdinalRubric("r1", "severity", ("dup", "dup"), "ascending", (0.5, 0.5), True)
    with pytest.raises(ValueError, match="at least 2 unique labels"):
        evaluate_extraction_and_rubrics("case-1", "view-1", (), [dup_labels])

    bad_qual = OrdinalRubric(
        "r1", "severity", ("low", "high"), "ascending", (0.5, 0.5), cast(bool, "yes")
    )
    with pytest.raises(TypeError, match="source_qualified"):
        evaluate_extraction_and_rubrics("case-1", "view-1", (), [bad_qual])

    bad_len = OrdinalRubric("r1", "severity", ("low", "high"), "ascending", (1.0,), True)
    with pytest.raises(ValueError, match="probabilities length"):
        evaluate_extraction_and_rubrics("case-1", "view-1", (), [bad_len])

    bad_tail = OrdinalRubric(
        "r1",
        "severity",
        ("low", "high"),
        "ascending",
        (0.5, 0.5),
        True,
        tail_index=True,
    )
    with pytest.raises(ValueError, match="tail_index must be an int"):
        evaluate_extraction_and_rubrics("case-1", "view-1", (), [bad_tail])
