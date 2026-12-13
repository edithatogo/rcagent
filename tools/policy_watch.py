"""Compare public-source observations without accepting policy changes.

This offline adapter consumes the existing source-register shape. Acquisition
is a separate, identified search/fetch step; a timestamp or matching hash never
proves legal applicability, complete retrieval or absence of a new publication.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

from tools.autonomy_harness import freshness_status
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, is_object, require_object

MAX_BYTES = 1_048_576
MAX_SOURCES = 64
CHANGE_FIELDS = (
    "title",
    "issuer",
    "jurisdiction",
    "document_type",
    "access_scope",
    "retrieval_status",
    "retrieval_method",
    "replaces",
    "supersedes",
    "verified_locators",
    "urls",
    "document_id",
    "publication_date",
    "publication_date_basis",
    "effective_date",
    "header_effective_date",
    "approval_block_effective_date",
    "review_date",
    "review_date_basis",
    "date_precision",
    "edition_month",
    "version",
    "version_history_date",
    "last_updated",
    "resource_listing_date",
    "observed_status",
    "status_basis",
    "authority",
    "byte_capture_sha256",
    "uncertainty",
    "access_limit",
    "full_policy_text_verified",
    "rights",
)


def _rows(value: object) -> dict[str, JsonObject]:
    register = require_object(value, context="source register")
    rows = register.get("sources")
    if not is_array(rows) or not 1 <= len(rows) <= MAX_SOURCES:
        raise ValueError("source register requires 1..64 sources")
    result: dict[str, JsonObject] = {}
    for raw in rows:
        row = require_object(raw, context="source observation")
        source_id = row.get("source_id")
        if not isinstance(source_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", source_id):
            raise ValueError("source_id must be a bounded identifier")
        if source_id in result:
            raise ValueError("duplicate source_id")
        retrieval_status = row.get("retrieval_status")
        if retrieval_status is not None and (
            not isinstance(retrieval_status, str)
            or retrieval_status
            not in {"full_text", "metadata_only", "unavailable", "failed", "blocked"}
        ):
            raise ValueError(
                "retrieval_status must identify full_text, metadata_only or retrieval failure"
            )
        retrieved_at = row.get("retrieved_at")
        if not isinstance(retrieved_at, str):
            raise ValueError("retrieved_at must be an aware ISO timestamp")
        stamp = datetime.fromisoformat(retrieved_at)
        if stamp.utcoffset() is None:
            raise ValueError("retrieved_at must be an aware ISO timestamp")
        digest = row.get("byte_capture_sha256")
        if digest is not None and (
            not isinstance(digest, str) or not re.fullmatch(r"(?:sha256:)?[0-9a-f]{64}", digest)
        ):
            raise ValueError("byte_capture_sha256 must be null or a SHA-256 digest")
        urls = row.get("urls")
        if (
            not is_array(urls)
            or not 1 <= len(urls) <= 16
            or any(not isinstance(url, str) or not url.startswith("https://") for url in urls)
        ):
            raise ValueError("urls must contain 1..16 HTTPS source references")
        result[source_id] = row
    return result


def _historical_copy_metadata(value: object) -> object:
    # Re-observing the same historical copy is not itself a metadata change.
    # The complete input, including its clocks, remains fingerprinted below.
    if is_object(value):
        return {key: item for key, item in value.items() if key != "observed_at"}
    return value


def compare_sources(
    previous: object, current: object, *, now: datetime, max_age_days: int = 14
) -> JsonObject:
    """Retain gaps, changed metadata and age independently of source authority."""
    if type(max_age_days) is not int or not 1 <= max_age_days <= 90:
        raise ValueError("max_age_days must be an integer in 1..90")
    # Validate the supplied clock even if every previous source disappears.
    freshness_status(now, timedelta(days=max_age_days), now=now)
    before, after = _rows(previous), _rows(current)
    observations: list[JsonObject] = []
    for source_id in sorted(before.keys() | after.keys()):
        old, new = before.get(source_id), after.get(source_id)
        if new is None:
            observations.append(
                {
                    "source_id": source_id,
                    "status": "missing_observation",
                    "changed_fields": [],
                    "requires_review": True,
                    "retrieval_gap": True,
                    "new_review_candidate": True,
                }
            )
            continue
        timestamp = new["retrieved_at"]
        if not isinstance(timestamp, str):  # checked by _rows; keep the typed boundary explicit
            raise ValueError("retrieved_at must be an aware ISO timestamp")
        age = freshness_status(
            datetime.fromisoformat(timestamp), timedelta(days=max_age_days), now=now
        )
        changed = [
            field for field in CHANGE_FIELDS if old is not None and old.get(field) != new.get(field)
        ]
        retrieval_status = new.get("retrieval_status")
        unavailable = retrieval_status in ("unavailable", "failed", "blocked")
        retrieval_gap = (
            unavailable
            or retrieval_status == "metadata_only"
            or (
                retrieval_status == "full_text" and new.get("full_policy_text_verified") is not True
            )
        )
        if old is not None:
            old_copy = _historical_copy_metadata(old.get("historical_host_copy"))
            new_copy = _historical_copy_metadata(new.get("historical_host_copy"))
            if old_copy != new_copy:
                changed.append("historical_host_copy")
            old_timestamp = old["retrieved_at"]
            if not isinstance(old_timestamp, str):
                raise ValueError("retrieved_at must be an aware ISO timestamp")
            if datetime.fromisoformat(timestamp) < datetime.fromisoformat(old_timestamp):
                changed.append("retrieved_at_regressed")
        status = (
            "unavailable"
            if unavailable
            else "new_source"
            if old is None
            else "changed"
            if changed
            else "incomplete_observation"
            if retrieval_gap
            else "unchanged_observation"
        )
        observations.append(
            {
                "source_id": source_id,
                "status": status,
                "freshness": age,
                "changed_fields": changed,
                "requires_review": status != "unchanged_observation" or age == "stale",
                "retrieval_gap": retrieval_gap,
                "new_review_candidate": old is None or bool(changed),
                "capture_hashes_compared": old is not None
                and old.get("byte_capture_sha256") is not None
                and new.get("byte_capture_sha256") is not None,
                "full_text_verified": new.get("full_policy_text_verified") is True,
            }
        )
    return {
        "schema_version": "policy-watch-1.1",
        "acquisition_performed": False,
        "checked_at": now.isoformat(),
        "previous_fingerprint": fingerprint(previous),
        "current_fingerprint": fingerprint(current),
        "observations": observations,
        "requires_review": any(row["requires_review"] is True for row in observations),
        "has_new_review_candidates": any(
            row["new_review_candidate"] is True for row in observations
        ),
        "automatic_policy_acceptance": False,
        "limitations": [
            "Unchanged observations do not prove source currentness.",
            "Repeated retrieval gaps remain reviewable without becoming new review candidates.",
            "New review candidates are observation changes, not verified material policy changes.",
            "Byte changes can be presentational; inspect the actual policy difference.",
            "Retrieve official indexes as well as known URLs to discover replacements.",
            "Retain the incident-time policy edition separately from current guidance.",
        ],
    }


def _load(path: Path) -> object:
    with path.open("rb") as stream:
        payload = stream.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise ValueError("source register exceeds 1 MiB")
    value: object = json.loads(payload)
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument(
        "--now", required=True, help="Aware ISO observation clock for reproducibility"
    )
    parser.add_argument("--max-age-days", type=int, default=14)
    args = parser.parse_args(argv)
    try:
        receipt = compare_sources(
            _load(Path(args.previous)),
            _load(Path(args.current)),
            now=datetime.fromisoformat(str(args.now)),
            max_age_days=int(args.max_age_days),
        )
    except (OSError, ValueError) as error:
        print(f"policy watch rejected input: {error}", file=sys.stderr)
        return 2
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover - command wrapper
    raise SystemExit(main())
