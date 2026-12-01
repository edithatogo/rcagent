from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.json_shapes import JsonObject, is_array, require_object
from tools.policy_watch import compare_sources, main

NOW = datetime(2026, 12, 1, 12, tzinfo=UTC)


def source() -> JsonObject:
    return {
        "source_id": "POLICY-A",
        "urls": ["https://example.org/policy"],
        "retrieved_at": "2026-12-01T10:00:00+00:00",
        "document_id": "A-2026",
        "byte_capture_sha256": None,
        "full_policy_text_verified": False,
    }


def register(*rows: JsonObject) -> JsonObject:
    return {"sources": list(rows)}


def first(receipt: JsonObject) -> JsonObject:
    rows = receipt["observations"]
    assert is_array(rows)
    return require_object(rows[0], context="test observation")


def test_same_observation_does_not_claim_acquisition_or_full_text() -> None:
    baseline = register(source())
    saved = deepcopy(baseline)
    receipt = compare_sources(baseline, baseline, now=NOW)
    assert first(receipt)["status"] == "unchanged_observation"
    assert first(receipt)["capture_hashes_compared"] is False
    assert receipt["acquisition_performed"] is False
    assert receipt["automatic_policy_acceptance"] is False
    assert baseline == saved


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("document_id", "A-2027"),
        ("issuer", "Different issuer"),
        ("jurisdiction", "AU-NSW"),
        ("access_scope", "restricted"),
        ("retrieval_status", "metadata_only"),
        ("replaces", "A-2025"),
        ("verified_locators", {"chronology": "new appendix"}),
        ("effective_date", "2027-01-01"),
        ("urls", ["https://example.org/replacement"]),
        ("authority", "withdrawn"),
        ("uncertainty", ["conflicting effective dates"]),
        ("rights", {"copying": "restricted"}),
    ],
)
def test_material_metadata_change_requires_review(field: str, value: object) -> None:
    old, new = source(), source()
    new[field] = value
    receipt = compare_sources(register(old), register(new), now=NOW)
    assert first(receipt)["changed_fields"] == [field]
    assert receipt["requires_review"] is True


def test_same_url_changed_bytes_and_missing_sources_are_visible() -> None:
    old, new = source(), source()
    old["byte_capture_sha256"], new["byte_capture_sha256"] = "0" * 64, "1" * 64
    missing = dict(source(), source_id="POLICY-B")
    receipt = compare_sources(register(old, missing), register(new), now=NOW)
    assert first(receipt)["changed_fields"] == ["byte_capture_sha256"]
    assert "missing_observation" in str(receipt)
    assert first(receipt)["capture_hashes_compared"] is True


def test_new_unavailable_and_stale_observations_do_not_clear_watch() -> None:
    new = dict(source(), source_id="POLICY-B")
    assert (
        first(compare_sources(register(new), register(source()), now=NOW))["status"] == "new_source"
    )
    new = dict(source(), retrieval_status="unavailable")
    assert (
        first(compare_sources(register(source()), register(new), now=NOW))["status"]
        == "unavailable"
    )
    new = dict(source(), retrieved_at="2026-11-01T10:00:00+00:00")
    receipt = compare_sources(register(source()), register(new), now=NOW)
    assert first(receipt)["freshness"] == "stale"
    assert receipt["requires_review"] is True


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("retrieved_at", "2026-12-01", "aware ISO"),
        ("retrieved_at", "2027-12-01T00:00:00+00:00", "future"),
        ("retrieved_at", None, "aware ISO"),
        ("byte_capture_sha256", "not-a-hash", "SHA-256"),
        ("urls", ["http://example.org"], "HTTPS"),
        ("retrieval_status", ["full_text"], "retrieval_status"),
        ("retrieval_status", "unknown", "retrieval_status"),
        ("source_id", "", "identifier"),
    ],
)
def test_malformed_observation_is_rejected(field: str, value: object, reason: str) -> None:
    new = source()
    new[field] = value
    with pytest.raises(ValueError, match=reason):
        compare_sources(register(source()), register(new), now=NOW)


@given(st.integers(min_value=2, max_value=64))
def test_duplicate_source_identity_never_collapses_silently(count: int) -> None:
    with pytest.raises(ValueError, match="duplicate source_id"):
        compare_sources(register(source()), register(*[source() for _ in range(count)]), now=NOW)


@pytest.mark.parametrize("rows", [[], [source()] * 65, "not-a-list"])
def test_source_count_boundary(rows: object) -> None:
    with pytest.raises(ValueError, match=r"1\.\.64"):
        compare_sources(register(source()), {"sources": rows}, now=NOW)


def test_age_budget_and_naive_observation_clock_rejected() -> None:
    with pytest.raises(ValueError, match="integer in"):
        compare_sources(register(source()), register(source()), now=NOW, max_age_days=True)
    with pytest.raises(ValueError, match="timezone-aware"):
        compare_sources(
            register(source()), register(source()), now=datetime.fromisoformat("2026-12-01")
        )


def test_cli_reads_bounded_files_and_reports_invalid_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import json

    path = tmp_path / "sources.json"
    path.write_text(json.dumps(register(source())), encoding="utf-8")
    argv = [str(path), str(path), "--now", NOW.isoformat()]
    assert main(argv) == 0
    assert '"acquisition_performed": false' in capsys.readouterr().out
    path.write_bytes(b" " * 1_048_577)
    assert main(argv) == 2
    assert "exceeds 1 MiB" in capsys.readouterr().err


def test_failed_fetch_and_regressed_observation_remain_reviewable() -> None:
    for status in ("failed", "blocked"):
        new = dict(source(), retrieval_status=status)
        receipt = compare_sources(register(source()), register(new), now=NOW)
        assert first(receipt)["status"] == "unavailable"
        assert receipt["requires_review"] is True
    new = dict(source(), retrieved_at="2026-12-01T09:00:00+00:00")
    receipt = compare_sources(register(source()), register(new), now=NOW)
    assert "retrieved_at_regressed" in str(first(receipt)["changed_fields"])
    assert receipt["requires_review"] is True
