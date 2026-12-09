"""Unprofiled benchmark of the existing synthetic evidence workload."""
from __future__ import annotations

import json

import pyperf

from tools.evidence_core import canonical_bytes, fingerprint, validate_record
from tools.profile_workload import FIXTURE


def main():
    record = json.loads(FIXTURE.read_text(encoding="utf-8"))
    expected = fingerprint(record)

    def round_trip():
        if validate_record(record):
            raise ValueError("synthetic evidence fixture failed validation")
        if fingerprint(json.loads(canonical_bytes(record))) != expected:
            raise ValueError("synthetic evidence fingerprint changed")

    round_trip()
    runner = pyperf.Runner(metadata={"fixture_fingerprint": expected, "scope": "synthetic"})
    runner.bench_func("schema-validation-and-provenance-round-trip", round_trip)


if __name__ == "__main__":
    main()
