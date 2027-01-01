"""Tests for bounded Track 18 CM03 clinical event/interval gap-study validator."""

from __future__ import annotations

import pytest

from tools.clinical_timeline_profile import (
    SCHEMA_VERSION,
    evaluate_clinical_timeline_profile,
)


def _entry(
    entry_id: str,
    *,
    label: str = "Clinical event",
    lane: str = "ward",
    kind: str = "interval",
    clock_axis: str = "occurrence",
    status: str = "observed",
    precision: str = "minute",
    start: str | None = "2026-01-01T10:00:00Z",
    end: str | None = "2026-01-01T11:00:00Z",
    relative_offset_days: int | None = None,
    alternative_windows: int = 1,
    source_refs: list[str] | None = None,
) -> dict[str, object]:
    return {
        "entry_id": entry_id,
        "label": label,
        "lane": lane,
        "kind": kind,
        "clock_axis": clock_axis,
        "status": status,
        "precision": precision,
        "start": start,
        "end": end,
        "relative_offset_days": relative_offset_days,
        "alternative_windows": alternative_windows,
        "source_refs": ["src-1#p1"] if source_refs is None else source_refs,
    }


def _fixture(
    entries: list[dict[str, object]],
    *,
    fixture_id: str = "fx-1",
    fixture_kind: str = "acute",
    limitations: list[str] | None = None,
) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": fixture_id,
        "fixture_kind": fixture_kind,
        "entries": entries,
        "limitations": ["Synthetic gap-study fixture only."]
        if limitations is None
        else limitations,
    }


def test_acute_lossless_fixture_reports_no_gaps_and_native_gantt_compatible() -> None:
    payload = _fixture(
        [
            _entry("e1", label="Triage", kind="milestone", end="2026-01-01T10:00:00Z"),
            _entry(
                "e2",
                label="Antibiotic infusion",
                start="2026-01-01T10:15:00Z",
                end="2026-01-01T11:15:00Z",
            ),
        ],
        fixture_kind="acute",
    )

    result = evaluate_clinical_timeline_profile(payload)

    assert result["schema_version"] == SCHEMA_VERSION
    assert result["fixture_kind"] == "acute"
    assert result["entry_count"] == 2
    assert result["gap_codes"] == []
    assert result["native_gantt_verdict"] == "compatible"
    assert result["native_timeline_verdict"] == "lossy_interval_collapse"
    assert result["recommended_route"] == "native_gantt"
    assert result["new_renderer_added"] is False
    assert result["clinical_qualification"] == "none"
    assert isinstance(result["result_fingerprint"], str)
    assert result["result_fingerprint"].startswith("sha256:")
    assert len(result["result_fingerprint"]) == 71
    table = result["markdown_table"]
    assert isinstance(table, str)
    assert "| e1 |" in table
    assert "| e2 |" in table


def test_diagnostic_journey_detects_bitemporal_uncertain_and_conflicting_gaps() -> None:
    payload = _fixture(
        [
            _entry(
                "e1",
                label="Symptom onset",
                lane="history",
                kind="event",
                clock_axis="occurrence",
                status="uncertain",
                precision="hour",
                start="2026-01-01T08:00:00Z",
                end="2026-01-01T10:00:00Z",
                alternative_windows=2,
            ),
            _entry(
                "e2",
                label="CT report posted",
                lane="imaging",
                kind="milestone",
                clock_axis="availability",
                status="conflicting",
                precision="minute",
                start="2026-01-02T09:00:00Z",
                end="2026-01-02T09:00:00Z",
            ),
        ],
        fixture_kind="diagnostic_journey",
    )

    result = evaluate_clinical_timeline_profile(payload)

    assert result["gap_codes"] == [
        "bitemporal_axis_loss",
        "conflicting_clocks",
        "mixed_precision",
        "uncertain_window_alternative",
    ]
    assert result["native_gantt_verdict"] == "lossy_or_unsupported"
    assert result["native_timeline_verdict"] == "lossy_or_unsupported"
    assert result["recommended_route"] == "companion_table_required"
    assert result["status_counts"] == {
        "conflicting": 1,
        "missing": 0,
        "observed": 0,
        "uncertain": 1,
    }


def test_swimmer_fixture_detects_relative_time_and_missing_endpoint() -> None:
    payload = _fixture(
        [
            _entry(
                "e1",
                label="Cohort therapy span",
                lane="patient-a",
                kind="interval",
                precision="relative_day",
                start=None,
                end=None,
                relative_offset_days=0,
            ),
            _entry(
                "e2",
                label="Follow-up censored",
                lane="patient-a",
                kind="milestone",
                status="missing",
                precision="unknown",
                start=None,
                end=None,
            ),
        ],
        fixture_kind="swimmer",
    )

    result = evaluate_clinical_timeline_profile(payload)

    gaps = result["gap_codes"]
    assert isinstance(gaps, list)
    assert "missing_endpoint" in gaps
    assert "relative_time_without_anchor" in gaps
    assert "mixed_precision" in gaps
    assert result["recommended_route"] == "companion_table_required"


def test_event_only_lossless_fixture_is_native_timeline_compatible() -> None:
    payload = _fixture(
        [
            _entry("e1", kind="event", start="2026-01-01T10:00:00Z", end=None),
            _entry("e2", kind="milestone", start="2026-01-01T11:00:00Z", end=None),
        ],
        fixture_kind="acute",
    )

    result = evaluate_clinical_timeline_profile(payload)

    assert result["gap_codes"] == []
    assert result["native_timeline_verdict"] == "compatible"
    assert result["native_gantt_verdict"] == "compatible"


def test_fingerprint_is_permutation_invariant_across_entry_order() -> None:
    a = _entry("e1", label="Alpha", start="2026-01-01T10:00:00Z", end="2026-01-01T10:30:00Z")
    b = _entry("e2", label="Beta", start="2026-01-01T11:00:00Z", end="2026-01-01T11:30:00Z")

    r1 = evaluate_clinical_timeline_profile(_fixture([a, b]))
    r2 = evaluate_clinical_timeline_profile(_fixture([b, a]))

    assert r1["result_fingerprint"] == r2["result_fingerprint"]
    assert r1["markdown_table"] == r2["markdown_table"]


def test_rejects_invalid_shapes_duplicates_bools_and_reversed_intervals() -> None:
    with pytest.raises(ValueError, match="object"):
        evaluate_clinical_timeline_profile([])

    bad_schema = _fixture([_entry("e1")])
    bad_schema["schema_version"] = "wrong"
    with pytest.raises(ValueError, match="schema_version"):
        evaluate_clinical_timeline_profile(bad_schema)

    with pytest.raises(ValueError, match="fixture_kind"):
        evaluate_clinical_timeline_profile(_fixture([_entry("e1")], fixture_kind="unknown"))

    with pytest.raises(ValueError, match="limitations"):
        evaluate_clinical_timeline_profile(_fixture([_entry("e1")], limitations=[]))

    with pytest.raises(ValueError, match="duplicate"):
        evaluate_clinical_timeline_profile(_fixture([_entry("e1"), _entry("e1")]))

    with pytest.raises(ValueError, match="end before start"):
        evaluate_clinical_timeline_profile(
            _fixture(
                [
                    _entry(
                        "e1",
                        start="2026-01-01T12:00:00Z",
                        end="2026-01-01T11:00:00Z",
                    )
                ]
            )
        )

    bad_entry = _entry("e1")
    bad_entry["alternative_windows"] = True
    with pytest.raises(ValueError, match="alternative_windows"):
        evaluate_clinical_timeline_profile(_fixture([bad_entry]))

    with pytest.raises(ValueError, match="relative_offset_days"):
        evaluate_clinical_timeline_profile(
            _fixture(
                [
                    _entry(
                        "e1",
                        precision="relative_day",
                        start=None,
                        end=None,
                        relative_offset_days=None,
                    )
                ]
            )
        )

    with pytest.raises(ValueError, match="source_refs"):
        evaluate_clinical_timeline_profile(_fixture([_entry("e1", source_refs=[])]))

    with pytest.raises(ValueError, match="clock_axis"):
        evaluate_clinical_timeline_profile(_fixture([_entry("e1", clock_axis="guessed")]))

    extra_key = _fixture([_entry("e1")])
    extra_key["extra"] = 1
    with pytest.raises(ValueError, match="keys"):
        evaluate_clinical_timeline_profile(extra_key)

    with pytest.raises(ValueError, match="non-empty string"):
        evaluate_clinical_timeline_profile(_fixture([_entry("e1", label="   ")]))

    with pytest.raises(ValueError, match="ISO-8601"):
        evaluate_clinical_timeline_profile(_fixture([_entry("e1", start="01/01/2026")]))

    with pytest.raises(ValueError, match="safe identifier"):
        evaluate_clinical_timeline_profile(_fixture([_entry("1bad")]))

    with pytest.raises(ValueError, match="safe identifier"):
        evaluate_clinical_timeline_profile(_fixture([_entry("e1")], fixture_id="bad id"))

    bad_rel = _entry("e1")
    bad_rel["relative_offset_days"] = True
    with pytest.raises(ValueError, match="integer or null"):
        evaluate_clinical_timeline_profile(_fixture([bad_rel]))

    with pytest.raises(ValueError, match="non-empty list"):
        evaluate_clinical_timeline_profile(_fixture([]))


def test_iso_date_and_missing_interval_end_are_handled() -> None:
    payload = _fixture(
        [
            _entry(
                "e1",
                kind="interval",
                precision="day",
                start="2026-01-01",
                end=None,
            )
        ]
    )
    result = evaluate_clinical_timeline_profile(payload)
    gaps = result["gap_codes"]
    assert isinstance(gaps, list)
    assert "missing_endpoint" in gaps
