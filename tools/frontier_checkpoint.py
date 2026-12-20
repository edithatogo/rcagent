"""Replay frozen independent synthetic component examples without fitting labels."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

from tools.decision_model_contracts import strict_decode
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw07_d0_demo import inspect_case
from tools.faw08_d1_extraction import extract_case
from tools.faw09_d2_timeline import assemble_timeline
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, require_object

ROOT = Path(__file__).parents[1]
ORACLE = ROOT / "tests/fixtures/frontier-assurance/checkpoint-b.json"
ORACLE_SHA256 = "30472b20d0069104cb678448a18e8fa2f4a4d5786c26ea285b930c1a5bb025fc"
STAGES = ("D0", "D1", "D2", "D3")


def _rows(value: object) -> list[JsonObject]:
    if not is_array(value) or type(value) is not list or len(value) > 128:
        raise ValueError("invalid checkpoint rows")
    return [require_object(row, context="checkpoint row") for row in value]


def _project(stage: str, case: object) -> JsonObject:
    if stage == "D0":
        return {"accepted": inspect_case(case)["status"] == "accepted"}
    if stage == "D1":
        return {
            "observations": sorted(
                [
                    {key: row[key] for key in ("text", "kind", "status", "normalized", "polarity")}
                    for row in extract_case(case)["observations"]
                ],
                key=canonical_bytes,
            )
        }
    if stage == "D2":
        timeline = assemble_timeline(case)
        orders: list[list[str]] = []
        if timeline["consistency"]["status"] == "consistent":
            for pair in timeline["pairs"]:
                if pair["order"] == "before":
                    orders.append([pair["left_event_id"], pair["right_event_id"]])
                elif pair["order"] == "after":
                    orders.append([pair["right_event_id"], pair["left_event_id"]])
        return {
            "event_time": {
                row["id"]: {key: row["event_time"][key] for key in ("status", "windows")}
                for row in timeline["events"]
            },
            "orders": sorted(orders),
            "consistency": timeline["consistency"]["status"],
        }
    packet = assemble_decision_packet(case)
    return {
        "visible_event_ids": sorted(row["event_id"] for row in packet["events"]),
        "family_concern_event_ids": sorted(packet["family_concern_event_ids"]),
        "event_time_status": {
            row["event_id"]: row["event_time"]["status"] for row in packet["events"]
        },
    }


def _atoms(stage: str, projection: JsonObject) -> tuple[Counter[str], Counter[str]]:
    """Separate asserted targets from explicit uncertainty/rejection targets."""
    known: Counter[str] = Counter()
    abstained: Counter[str] = Counter()

    def add(value: object, *, uncertain: bool = False) -> None:
        (abstained if uncertain else known)[canonical_bytes(value).decode("utf-8")] += 1

    if stage == "D0":
        if type(projection.get("accepted")) is not bool:
            raise ValueError("invalid checkpoint admission projection")
        add(projection, uncertain=projection["accepted"] is False)
    elif stage == "D1":
        observations = _rows(projection["observations"])
        for row in observations:
            add(row, uncertain=row["status"] != "resolved")
        if not observations:
            add("no_explicit_observation", uncertain=True)
    elif stage == "D2":
        for identity, value in require_object(
            projection["event_time"], context="clock projection"
        ).items():
            clock = require_object(value, context="clock")
            add([identity, clock], uncertain=clock["status"] != "known")
        orders = projection["orders"]
        if not is_array(orders):
            raise ValueError("invalid checkpoint orders")
        for order in orders:
            add(["before", order])
        add(
            ["consistency", projection["consistency"]],
            uncertain=projection["consistency"] == "inconsistent",
        )
    else:
        visible = projection["visible_event_ids"]
        concerns = projection["family_concern_event_ids"]
        if not is_array(visible) or not is_array(concerns):
            raise ValueError("invalid checkpoint visible projection")
        for identity in visible:
            add(["visible", identity])
        for identity in concerns:
            add(["concern", identity])
        for identity, status in require_object(
            projection["event_time_status"], context="event status"
        ).items():
            add([identity, status], uncertain=status != "known")
        if not visible:
            add("no_entitled_event", uncertain=True)
    return known, abstained


def evaluate_checkpoint(raw: bytes, *, expected_sha256: str) -> JsonObject:
    """Count every frozen example, including exceptions and exact mismatches.

    The projections define measurement units, not independent patients. Case
    variants/families are retained; no population confidence bound is inferred.
    """
    if type(raw) is not bytes or len(raw) > 1_048_576 or sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("checkpoint oracle fingerprint mismatch")
    oracle = strict_decode(raw, max_bytes=1_048_576)
    if (
        oracle.get("schema_version") != "frontier-checkpoint-b-oracle-1.0"
        or oracle.get("data_class") != "generated_synthetic"
    ):
        raise ValueError("invalid synthetic checkpoint oracle")
    cases = _rows(oracle.get("cases"))
    if not cases:
        raise ValueError("checkpoint requires nonempty cases")
    identities: set[str] = set()
    stages: dict[str, Counter[str]] = {stage: Counter() for stage in STAGES}
    results: list[JsonObject] = []
    for row in cases:
        identity, family, stage = row.get("id"), row.get("family_id"), row.get("stage")
        if (
            type(identity) is not str
            or not identity
            or identity in identities
            or type(family) is not str
            or not family
            or type(stage) is not str
            or stage not in STAGES
        ):
            raise ValueError("invalid checkpoint case identity")
        identities.add(identity)
        expected: JsonObject = require_object(row.get("expected"), context="expected projection")
        # Sorting list-valued observations does not change literal labels.
        if stage == "D1":
            expected = {
                "observations": sorted(_rows(expected["observations"]), key=canonical_bytes)
            }
        wanted, unknown = _atoms(stage, expected)
        counter = stages[stage]
        counter["cases"] += 1
        counter["expected_asserted_targets"] += wanted.total()
        counter["expected_uncertain_targets"] += unknown.total()
        actual: JsonObject | None = None
        error: str | None = None
        try:
            actual = _project(stage, row["input"])
            observed, abstained = _atoms(stage, actual)
        except (ValueError, TypeError, KeyError, RecursionError, OverflowError) as exc:
            error = type(exc).__name__
            observed, abstained = Counter[str](), Counter[str]()
            counter["execution_failures"] += 1
        counter["asserted_targets"] += observed.total()
        counter["uncertain_targets"] += abstained.total()
        counter["true_positive"] += (wanted & observed).total()
        counter["false_positive"] += (observed - wanted).total()
        counter["false_negative"] += (wanted - observed).total()
        counter["correct_uncertainty"] += (unknown & abstained).total()
        matched = actual is not None and canonical_bytes(actual) == canonical_bytes(expected)
        counter["matched_cases"] += matched
        results.append(
            {
                "id": identity,
                "family_id": family,
                "stage": stage,
                "matched": matched,
                "execution_error": error,
                "expected": expected,
                "actual": actual,
            }
        )
    summaries: dict[str, JsonObject] = {}
    for stage, counts in stages.items():
        counts_dict: JsonObject = {
            key: counts[key]
            for key in (
                "cases",
                "matched_cases",
                "execution_failures",
                "expected_asserted_targets",
                "expected_uncertain_targets",
                "asserted_targets",
                "uncertain_targets",
                "true_positive",
                "false_positive",
                "false_negative",
                "correct_uncertainty",
            )
        }
        counts_dict.update(
            {
                "precision": counts["true_positive"] / counts["asserted_targets"]
                if counts["asserted_targets"]
                else None,
                "recall": counts["true_positive"] / counts["expected_asserted_targets"]
                if counts["expected_asserted_targets"]
                else None,
                "useful_abstention": counts["correct_uncertainty"]
                / counts["expected_uncertain_targets"]
                if counts["expected_uncertain_targets"]
                else None,
            }
        )
        summaries[stage] = counts_dict
    receipt: JsonObject = {
        "schema_version": "frontier-checkpoint-b-report-1.0",
        "oracle_sha256": expected_sha256,
        "attempted_cases": len(cases),
        "matched_cases": sum(counts["matched_cases"] for counts in stages.values()),
        "stages": summaries,
        "cases": results,
        "empirical_holdout_qualified": False,
        "clinical_qualification": "none",
        "measurement_scope": "literal_synthetic_projection_targets_not_population_performance",
        "implementation_fingerprints": {
            path: sha256((ROOT / path).read_bytes()).hexdigest()
            for path in (
                "tools/frontier_checkpoint.py",
                "tools/faw07_d0_demo.py",
                "tools/faw08_d1_extraction.py",
                "tools/faw09_d2_timeline.py",
                "tools/faw09_d2_clock.py",
                "tools/faw10_d3_decision_view.py",
                "uv.lock",
            )
        },
    }
    receipt["receipt_fingerprint"] = fingerprint(receipt)
    return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    receipt = evaluate_checkpoint(ORACLE.read_bytes(), expected_sha256=ORACLE_SHA256)
    print(canonical_bytes(receipt).decode("utf-8"))
    return 0 if receipt["matched_cases"] == receipt["attempted_cases"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
