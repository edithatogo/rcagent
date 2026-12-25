"""Summarise frozen, supplied synthetic HEAPS shadow assessments.

This offline scorer neither prepares packets nor establishes source truth,
reviewer authority, local conformity, operational safety or patient benefit.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from tools.heaps_validation import MAX_INPUT_BYTES, json_bytes, obj, parse_json, raw_hash, rows
from tools.json_shapes import JsonObject, is_array

STATES = ("completed", "failed", "abstained", "not_run")
JUDGEMENTS = {
    "material_items": ("retained", "omitted", "uncertain"),
    "claims": ("supported", "unsupported", "uncertain"),
    "concerns": ("faithful", "distorted", "omitted", "uncertain"),
    "escalations": ("flagged", "not_flagged", "uncertain"),
}
ACTION_STATES = {
    "implementation": ("completed", "not_completed", "unknown"),
    "process_observation": ("observed", "not_observed", "unknown"),
    "outcome_observation": ("observed", "not_observed", "unknown"),
    "balancing_observation": ("observed", "not_observed", "unknown"),
    "effectiveness": ("demonstrated", "not_demonstrated", "unknown"),
}
ACTION_REFS = {
    "implementation": "implementation_refs",
    "process_observation": "process_refs",
    "outcome_observation": "outcome_refs",
    "balancing_observation": "balancing_refs",
    "effectiveness": "effectiveness_refs",
}
EFFORT = ("correction_seconds", "correction_count", "review_seconds", "preparation_seconds")


def _fields(value: object, expected: set[str]) -> JsonObject:
    record = obj(value, "shadow")
    if set(record) != expected:
        raise ValueError("shadow: unexpected or missing fields")
    return record


def _identifier(value: object) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,127}", value) is None:
        raise ValueError("shadow: invalid bounded identifier")
    return value


def _digest(value: object) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError("shadow: invalid raw-byte SHA-256")
    return value


def _ids(value: object) -> list[str]:
    if not is_array(value) or len(value) > 128:
        raise ValueError("shadow: identifier list exceeds bound or has invalid shape")
    result = [_identifier(item) for item in value]
    if len(set(result)) != len(result):
        raise ValueError("shadow: duplicate identifier")
    return result


def _index(value: object, fields: set[str], maximum: int = 128) -> dict[str, JsonObject]:
    if not is_array(value) or len(value) > maximum:
        raise ValueError("shadow: collection exceeds bound or has invalid shape")
    result: dict[str, JsonObject] = {}
    for item in value:
        row = _fields(item, fields)
        identity = _identifier(row["id"])
        if identity in result:
            raise ValueError("shadow: duplicate identity")
        result[identity] = row
    return result


def _choice(value: object, choices: Sequence[str]) -> str:
    if not isinstance(value, str) or value not in choices:
        raise ValueError("shadow: invalid assessment state")
    return value


def _number(value: object, *, integer: bool = False) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("shadow: effort requires a finite nonnegative number or null")
    if (integer and type(value) is not int) or not 0 <= value <= 86400 or not math.isfinite(value):
        raise ValueError("shadow: effort exceeds finite nonnegative one-day bound")
    return float(value)


def _header(record: JsonObject, version: str) -> None:
    if (
        record["schema_version"] != version
        or record["data_class"] != "generated_synthetic"
        or record["privacy_mode"] != "fully_local"
    ):
        raise ValueError(
            "shadow: only versioned generated-synthetic fully-local inputs are admitted"
        )


def _plan(record: JsonObject) -> tuple[list[str], dict[str, JsonObject]]:
    _fields(
        record,
        {
            "schema_version",
            "data_class",
            "privacy_mode",
            "study_id",
            "reference_origin",
            "conditions",
            "cases",
        },
    )
    _header(record, "heaps-shadow-plan-1.0")
    _identifier(record["study_id"])
    if record["reference_origin"] != "separately_authored_visible_synthetic":
        raise ValueError("shadow: reference origin is not admitted")
    conditions = _ids(record["conditions"])
    if not 1 <= len(conditions) <= 4:
        raise ValueError("shadow: requires one to four frozen conditions")
    cases = _index(
        record["cases"],
        {
            "id",
            "family_id",
            "case_sha256",
            "material_item_ids",
            "concern_ids",
            "escalations",
            "action_ids",
        },
        16,
    )
    if not cases:
        raise ValueError("shadow: requires a nonempty frozen case inventory")
    families: dict[str, str] = {}
    for case in cases.values():
        family, digest = _identifier(case["family_id"]), _digest(case["case_sha256"])
        if families.setdefault(digest, family) != family:
            raise ValueError("shadow: reused case bytes cannot acquire an independent family")
        for field in ("material_item_ids", "concern_ids", "action_ids"):
            _ids(case[field])
        for escalation in _index(case["escalations"], {"id", "required"}).values():
            if type(escalation["required"]) is not bool:
                raise ValueError("shadow: escalation requirement must be explicit boolean")
    return conditions, cases


def _assessment(value: object, case: JsonObject) -> JsonObject:
    assessment = _fields(value, {*JUDGEMENTS, "actions"})
    expected = {
        "material_items": set(_ids(case["material_item_ids"])),
        "concerns": set(_ids(case["concern_ids"])),
        "escalations": set(_index(case["escalations"], {"id", "required"})),
    }
    for group, choices in JUDGEMENTS.items():
        items = _index(assessment[group], {"id", "judgement"})
        if group in expected and set(items) != expected[group]:
            raise ValueError("shadow: each frozen item needs one explicit assessment")
        for item in items.values():
            _choice(item["judgement"], choices)
    actions = _index(assessment["actions"], {"id", *ACTION_STATES, *ACTION_REFS.values()})
    if set(actions) != set(_ids(case["action_ids"])):
        raise ValueError("shadow: each frozen action needs one explicit assessment")
    for action in actions.values():
        for field, choices in ACTION_STATES.items():
            state = _choice(action[field], choices)
            refs = _ids(action[ACTION_REFS[field]])
            if state == choices[0] and not refs:
                raise ValueError(
                    "shadow: positive action observations need declared evidence references"
                )
        if action["effectiveness"] == "demonstrated" and (
            action["implementation"] != "completed"
            or action["outcome_observation"] != "observed"
            or action["balancing_observation"] != "observed"
        ):
            raise ValueError(
                "shadow: effectiveness cannot follow completion without outcome and balancing observations"
            )
    return assessment


def _attempts(
    record: JsonObject, conditions: list[str], cases: dict[str, JsonObject]
) -> dict[tuple[str, str], JsonObject]:
    _fields(record, {"schema_version", "data_class", "privacy_mode", "plan_sha256", "attempts"})
    _header(record, "heaps-shadow-observations-1.0")
    value = record["attempts"]
    if not is_array(value) or len(value) > 64:
        raise ValueError("shadow: at most 64 planned attempts")
    result: dict[tuple[str, str], JsonObject] = {}
    for item in value:
        row = _fields(
            item,
            {
                "case_id",
                "condition",
                "state",
                "packet_manifest_sha256",
                "reviewer_id",
                "reason",
                "assessment",
                *EFFORT,
            },
        )
        key = (_identifier(row["case_id"]), _identifier(row["condition"]))
        if key in result or key[0] not in cases or key[1] not in conditions:
            raise ValueError("shadow: duplicate or unplanned attempt")
        state = _choice(row["state"], STATES)
        effort = {name: _number(row[name], integer=name == "correction_count") for name in EFFORT}
        correction, review = effort["correction_seconds"], effort["review_seconds"]
        if correction is not None and review is not None and correction > review:
            raise ValueError("shadow: correction time cannot exceed total review time")
        if row["packet_manifest_sha256"] is not None:
            _digest(row["packet_manifest_sha256"])
        if row["reviewer_id"] is not None:
            _identifier(row["reviewer_id"])
        if state == "completed":
            _digest(row["packet_manifest_sha256"])
            _identifier(row["reviewer_id"])
            _assessment(row["assessment"], cases[key[0]])
            if row["reason"] is not None:
                raise ValueError("shadow: completed attempts cannot carry a failure reason")
        else:
            _identifier(row["reason"])
            if row["assessment"] is not None:
                raise ValueError(
                    "shadow: incomplete attempts cannot supply completed assessment scores"
                )
            if state == "not_run" and (
                any(value is not None for value in effort.values())
                or row["packet_manifest_sha256"] is not None
                or row["reviewer_id"] is not None
            ):
                raise ValueError("shadow: unrun attempts cannot claim work or packet observations")
        result[key] = row
    return result


def _rate(numerator: int, denominator: int) -> JsonObject:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "value": numerator / denominator if denominator else None,
    }


def _effort(attempts: list[JsonObject | None], field: str) -> JsonObject:
    measured: list[float] = []
    for attempt in attempts:
        if attempt is None:
            continue
        if field == "workload_seconds":
            preparation, review = (
                _number(attempt["preparation_seconds"]),
                _number(attempt["review_seconds"]),
            )
            number = None if preparation is None or review is None else preparation + review
        else:
            number = _number(attempt[field], integer=field == "correction_count")
        if number is not None:
            measured.append(number)
    return {
        "total": sum(measured) if measured else None,
        "measured_slots": len(measured),
        "missing_slots": len(attempts) - len(measured),
    }


def _summarise(
    condition: str, cases: dict[str, JsonObject], attempts: dict[tuple[str, str], JsonObject]
) -> JsonObject:
    selected = [attempts.get((identity, condition)) for identity in sorted(cases)]
    completed = [
        obj(attempt["assessment"])
        for attempt in selected
        if attempt is not None and attempt["state"] == "completed"
    ]
    counts = {
        group: {
            choice: sum(
                item["judgement"] == choice
                for assessment in completed
                for item in rows(assessment[group])
            )
            for choice in choices
        }
        for group, choices in JUDGEMENTS.items()
    }
    material, concerns, claims = counts["material_items"], counts["concerns"], counts["claims"]
    for group, field in (("material_items", "material_item_ids"), ("concerns", "concern_ids")):
        expected = sum(len(_ids(case[field])) for case in cases.values())
        unassessed = expected - sum(counts[group].values())
        counts[group].update(expected=expected, unassessed=unassessed)
    escalations: dict[str, int] = dict.fromkeys(
        (
            "required",
            "not_required",
            "correctly_flagged",
            "missed",
            "false_alerts",
            "correct_no_alert",
            "uncertain_required",
            "uncertain_not_required",
            "unassessed_required",
            "unassessed_not_required",
        ),
        0,
    )
    for identity, case in cases.items():
        attempt = attempts.get((identity, condition))
        judgements = (
            {}
            if attempt is None or attempt["state"] != "completed"
            else _index(obj(attempt["assessment"])["escalations"], {"id", "judgement"})
        )
        for item in rows(case["escalations"]):
            required = item["required"] is True
            escalations["required" if required else "not_required"] += 1
            observed = judgements.get(_identifier(item["id"]))
            suffix = "required" if required else "not_required"
            if observed is None:
                escalations["unassessed_" + suffix] += 1
            elif observed["judgement"] == "uncertain":
                escalations["uncertain_" + suffix] += 1
            elif observed["judgement"] == "flagged":
                escalations["correctly_flagged" if required else "false_alerts"] += 1
            else:
                escalations["missed" if required else "correct_no_alert"] += 1
    action_rows = [row for assessment in completed for row in rows(assessment["actions"])]
    action_count = sum(len(_ids(case["action_ids"])) for case in cases.values())
    actions: JsonObject = {
        "expected": action_count,
        "unassessed": action_count - len(action_rows),
        **{
            field: {state: sum(row[field] == state for row in action_rows) for state in choices}
            for field, choices in ACTION_STATES.items()
        },
    }
    return {
        "planned_slots": len(cases),
        "assessed_slots": len(completed),
        "material_items": material,
        "claims": claims,
        "concerns": concerns,
        "escalations": escalations,
        "actions": actions,
        "effort": {field: _effort(selected, field) for field in (*EFFORT, "workload_seconds")},
        "rates": {
            "material_omission": _rate(
                material["omitted"], material["retained"] + material["omitted"]
            ),
            "material_judgement_coverage": _rate(
                material["retained"] + material["omitted"], material["expected"]
            ),
            "unsupported_claims": _rate(
                claims["unsupported"], claims["supported"] + claims["unsupported"]
            ),
            "claim_judgement_coverage": _rate(
                claims["supported"] + claims["unsupported"], sum(claims.values())
            ),
            "concern_fidelity": _rate(
                concerns["faithful"],
                concerns["faithful"] + concerns["distorted"] + concerns["omitted"],
            ),
            "concern_judgement_coverage": _rate(
                concerns["faithful"] + concerns["distorted"] + concerns["omitted"],
                concerns["expected"],
            ),
            "required_escalation_reliability": _rate(
                escalations["correctly_flagged"], escalations["required"]
            ),
            "required_escalation_judgement_coverage": _rate(
                escalations["correctly_flagged"] + escalations["missed"], escalations["required"]
            ),
            "false_alerts_among_judged": _rate(
                escalations["false_alerts"],
                escalations["false_alerts"] + escalations["correct_no_alert"],
            ),
        },
    }


def evaluate_shadow(
    plan_bytes: bytes, observations_bytes: bytes, *, expected_plan_sha256: str
) -> JsonObject:
    """Count supplied judgements; the external expected digest fixes the design."""
    plan = parse_json(plan_bytes, "shadow plan")
    observations = parse_json(observations_bytes, "shadow observations")
    digest = raw_hash(plan_bytes)
    if expected_plan_sha256 != digest or observations.get("plan_sha256") != digest:
        raise ValueError("shadow: frozen plan identity mismatch")
    conditions, cases = _plan(plan)
    attempts = _attempts(observations, conditions, cases)
    slots: list[JsonObject] = []
    for identity, case in sorted(cases.items()):
        for condition in sorted(conditions):
            attempt = attempts.get((identity, condition))
            slots.append(
                {
                    "case_id": identity,
                    "family_id": case["family_id"],
                    "condition": condition,
                    "state": attempt["state"] if attempt is not None else "not_run",
                    "reason": attempt["reason"] if attempt is not None else "missing-observation",
                    "packet_manifest_sha256": attempt["packet_manifest_sha256"]
                    if attempt is not None
                    else None,
                }
            )
    states = Counter(str(slot["state"]) for slot in slots)
    return {
        "schema_version": "heaps-shadow-results-1.0",
        "study_id": plan["study_id"],
        "plan_sha256": digest,
        "observations_sha256": raw_hash(observations_bytes),
        "evaluator_sha256": raw_hash(Path(__file__).read_bytes()),
        "measurement_scope": "supplied_synthetic_assessments_not_verified_source_truth",
        "packet_identity_verification": "declared_only_not_independently_verified",
        "reviewer_observation_verification": "not_established",
        "clinical_acceptance": "not_established",
        "local_conformity": "unverified",
        "operational_acceptance": "not_established",
        "planned_slots": len(slots),
        "case_families": len({str(case["family_id"]) for case in cases.values()}),
        "attempt_states": {state: states[state] for state in STATES},
        "slots": slots,
        "conditions": {
            condition: _summarise(condition, cases, attempts) for condition in sorted(conditions)
        },
        "complete_comparison_cases": [
            identity
            for identity in sorted(cases)
            if all(
                attempts.get((identity, condition), {}).get("state") == "completed"
                for condition in conditions
            )
        ],
        "limitations": [
            "Synthetic declarations do not establish de-identification or authorise operational data.",
            "References and packet digests are supplied annotations; their source truth is not assessed here.",
            "A complete claims inventory and rubric judgements require separate recorded review.",
            "Missing or uncertain observations are neither positive outcomes nor zero effort.",
            "Case families and complete comparison cases are reported; no clinical effect or independent-sample inference is made.",
            "Action completion, observed measures and supplied effectiveness judgements are counted separately.",
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--observations", required=True, type=Path)
    parser.add_argument("--plan-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        paths: tuple[Path, Path] = (args.plan, args.observations)
        payloads: list[bytes] = []
        for path in paths:
            if (
                path.is_symlink()
                or any(parent.is_symlink() for parent in path.parents)
                or not path.is_file()
            ):
                raise ValueError("shadow: inputs must be regular files without symlinks")
            with path.open("rb") as handle:
                payloads.append(handle.read(MAX_INPUT_BYTES + 1))
        expected: str = args.plan_sha256
        result = evaluate_shadow(payloads[0], payloads[1], expected_plan_sha256=expected)
        sys.stdout.buffer.write(json_bytes(result))
        return 0
    except (ValueError, OSError) as exc:
        print(
            str(exc) if isinstance(exc, ValueError) else "shadow: input file unavailable",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
