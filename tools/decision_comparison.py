"""Bounded advisory composition of existing DM02 results, without model dispatch."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from tools import decision_model_contracts as dm
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, object_rows, require_object
from tools.rust_decision_gate import verify_rust_gate


@dataclass(frozen=True, slots=True)
class DecisionAttempt:
    """Broker-supplied method/source lineage and an optional received result."""

    method_id: str
    method_family: str
    source_family: str
    request: JsonObject
    result: object
    capability: JsonObject


def _signature(answer: JsonObject) -> str | None:
    """Preserve native summaries; never average confidences or infer support."""
    output = require_object(answer["output"], context="checked answer")
    kind = output["kind"]
    if kind == "noul":
        probability = output["p_yes"]
        if not isinstance(probability, (int, float)) or probability == 0.5:
            return None
        value: object = probability > 0.5
    elif kind == "score":
        summary = output["native_summary"]
        semantics = output["native_semantics"]
        if summary is None or semantics == "unavailable":
            return None
        if semantics == "category":
            probabilities = require_object(output["probabilities"], context="checked probabilities")
            values = [
                float(item) for item in probabilities.values() if isinstance(item, (int, float))
            ]
            if values.count(max(values)) != 1:
                return None
        if isinstance(summary, float) and summary.is_integer():
            summary = int(summary)
        value = {"native_semantics": semantics, "native_summary": summary}
    elif kind == "choice":
        probabilities = require_object(output["probabilities"], context="checked probabilities")
        values = [float(item) for item in probabilities.values() if isinstance(item, (int, float))]
        if output["multiple"]:
            if any(item == 0.5 for item in values):
                return None
            selected = output["selected_ids"]
            if not is_array(selected):
                return None
            value = sorted(str(item) for item in selected)
        else:
            if values.count(max(values)) != 1:
                return None
            value = output["selected_ids"]
    else:
        if output["value"] is None:
            return None
        # DM02 owns byte-span, unit, media and transform checks.
        value = {
            key: output.get(key)
            for key in (
                "value",
                "unit",
                "source_anchor_id",
                "media_anchor_id",
                "transform_hash",
                "page_index",
            )
        }
    return fingerprint({"kind": kind, "answer": value})


def _policy(
    context: dm.ContractContext,
    *,
    conflict: bool,
    valid: bool,
    uncertain: bool,
    calibrated: bool,
) -> tuple[str, list[str]]:
    flags = (
        context.hard_review,
        context.source_conflict or conflict,
        context.privacy_veto,
        context.authority_veto,
        valid,
        calibrated,
        uncertain,
        context.eligible_continue,
    )
    disposition = dm.gate_disposition(
        hard_review=flags[0],
        source_conflict=flags[1],
        privacy_veto=flags[2],
        authority_veto=flags[3],
        all_required_valid=flags[4],
        calibrated=flags[5],
        uncertain=flags[6],
        eligible_continue=flags[7],
    )
    if context.privacy_veto or context.authority_veto:
        return disposition, []
    if context.rust_gate is not None:
        error = verify_rust_gate(context.rust_gate, flags, disposition)
        if error is not None:
            return "abstain", [error]
    return disposition, []


def compare_decisions(
    attempts: Sequence[DecisionAttempt],
    context: dm.ContractContext,
    *,
    expected_methods: Sequence[object],
) -> JsonObject:
    """Replay exact source/view checks for every planned method on every call.

    Missing attempts must be explicit. Agreement is descriptive; duplicated
    source or model families never acquire independent corroboration. Changed
    context/source identities invalidate old responses; no cached proof survives
    withdrawal. This checks attribution and policy, not semantic entailment.
    """
    methods = tuple(expected_methods)
    if (
        not 1 <= len(methods) <= 8
        or any(not isinstance(item, str) or not item or len(item) > 128 for item in methods)
        or len(set(methods)) != len(methods)
        or tuple(attempt.method_id for attempt in attempts) != methods
    ):
        raise ValueError("decision.method_plan")
    if any(not item.method_family or not item.source_family for item in attempts):
        raise ValueError("decision.lineage")
    signatures: dict[str, list[str | None]] = {key: [] for key in context.questions}
    native_semantics: dict[str, set[str]] = {key: set() for key in context.questions}
    comparable: dict[str, dict[str, set[str]]] = {key: {} for key in context.questions}
    records: list[JsonObject] = []
    question_bindings: set[str] = set()
    calibrated = not context.calibration_required or context.calibrator_hash is not None
    inherited_abstention = False
    valid = missing = invalid = unavailable = 0
    for attempt in attempts:
        record: JsonObject = {
            "method_id": attempt.method_id,
            "method_family": attempt.method_family,
            "source_family": attempt.source_family,
            "status": "missing",
            "errors": [],
            "result_hash": None,
        }
        if attempt.result is None:
            missing += 1
            calibrated = calibrated and not context.calibration_required
        else:
            errors = dm.validate_result(
                attempt.result, attempt.request, context, attempt.capability
            )
            if errors:
                record.update(status="invalid", errors=errors)
                invalid += 1
            else:
                result = require_object(attempt.result, context="checked result")
                question_binding = fingerprint(attempt.request["questions"])
                question_bindings.add(question_binding)
                policy = require_object(result["policy"], context="checked policy")
                inherited_abstention = inherited_abstention or policy["disposition"] == "abstain"
                record.update(status=result["status"], result_hash=fingerprint(result))
                if result["status"] != "ok":
                    unavailable += 1
                else:
                    valid += 1
                    for answer in object_rows(result["answers"]):
                        calibration = require_object(
                            answer["calibration"], context="checked calibration"
                        )
                        if context.calibration_required:
                            calibrated = (
                                calibrated and calibration["calibrated_probabilities"] is not None
                            )
                        question_id = str(answer["question_id"])
                        output = require_object(answer["output"], context="checked output")
                        if output["kind"] == "score":
                            native_semantics[question_id].add(str(output["native_semantics"]))
                        signature = _signature(answer)
                        signatures[question_id].append(signature)
                        if signature is not None:
                            group = fingerprint(
                                {
                                    "questions": question_binding,
                                    "semantics": output.get("native_semantics", output["kind"]),
                                }
                            )
                            comparable[question_id].setdefault(group, set()).add(signature)
        records.append(record)
    compatible = len(question_bindings) <= 1
    states: dict[str, str] = {}
    for question, values in signatures.items():
        if any(len(group) > 1 for group in comparable[question].values()):
            states[question] = "conflict"
        elif not compatible or len(native_semantics[question]) > 1:
            states[question] = "unknown"
        elif len(values) == len(attempts) and None not in values:
            states[question] = "agreement"
        else:
            states[question] = "unknown"
    semantics_match = all(len(values) <= 1 for values in native_semantics.values())
    comparison_errors = [] if compatible else ["decision.question_binding_mismatch"]
    if not semantics_match:
        comparison_errors.append("decision.native_semantics_mismatch")
    disposition, native_errors = _policy(
        context,
        conflict="conflict" in states.values(),
        valid=valid == len(attempts) and compatible and semantics_match,
        uncertain=not states or "unknown" in states.values() or inherited_abstention,
        calibrated=calibrated,
    )
    return {
        "schema_version": "decision-comparison/0.1",
        "authority_label": "advisory_candidate",
        "authorises_action": False,
        "runtime_route_eligible": False,
        "semantic_support_verified": False,
        "comparison_scope": "native_decision_summaries_or_exact_attributed_values",
        "probability_agreement_assessed": False,
        "question_bindings_match": compatible,
        "native_semantics_match": semantics_match,
        "comparison_errors": comparison_errors,
        "inherited_abstention": inherited_abstention,
        "independent_corroboration_claimed": False,
        "binding": {
            "task_spec_hash": context.task_spec_hash,
            "view_hash": context.view_hash,
            "source_manifest_hash": context.source_manifest_hash,
            "policy_hash": context.policy_hash,
        },
        "planned": len(attempts),
        "valid": valid,
        "missing": missing,
        "invalid": invalid,
        "unavailable": unavailable,
        "question_states": states,
        "disposition": disposition,
        "native_errors": native_errors,
        "distinct_source_families": len({item.source_family for item in attempts}),
        "distinct_method_families": len({item.method_family for item in attempts}),
        "attempts": records,
    }


def eligible_routes(
    attempt: DecisionAttempt,
    context: dm.ContractContext,
    *,
    question_id: str,
    permitted_ids: frozenset[str],
) -> JsonObject:
    """Intersect a validated choice with broker permissions; never execute it."""
    if context.questions.get(question_id) != "choice":
        raise ValueError("decision.route_question")
    report = compare_decisions([attempt], context, expected_methods=(attempt.method_id,))
    report["candidate_ids"] = []
    if report["valid"] != 1 or report["disposition"] == "abstain":
        return report
    result = require_object(attempt.result, context="checked route")
    answer = next(
        row for row in object_rows(result["answers"]) if row["question_id"] == question_id
    )
    output = require_object(answer["output"], context="checked route output")
    selected = output["selected_ids"]
    if not is_array(selected) or any(item not in permitted_ids for item in selected):
        disposition, errors = _policy(
            replace(context, authority_veto=True),
            conflict=False,
            valid=True,
            uncertain=False,
            calibrated=False,
        )
        report.update(disposition=disposition, native_errors=errors)
        return report
    report["candidate_ids"] = list(selected)
    return report
