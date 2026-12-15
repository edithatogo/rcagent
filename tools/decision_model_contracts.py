"""DM02 model-free decision-model companion contracts (not inference or admission).

These opt-in contracts never alter safety-work, the existing runtime registry or
tool/action permissions. JSON Schema is authoritative for wire shapes; the
checked Python boundary enforces relationships that schemas cannot express.
All raw source bytes enter through a trusted broker-owned context, not the wire.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable, Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from typing import Literal, Protocol, TypeAlias, TypedDict, cast

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError

from tools.evidence_core import fingerprint
from tools.evidence_ports import Operation, OperationResult
from tools.json_shapes import JsonObject, is_array, is_object, object_rows, require_object
from tools.rust_decision_gate import RustGate, RustGateError, explain_rust_gate, verify_rust_gate

SCHEMA_PATH = Path(__file__).parents[1] / "conductor/schemas/decision-models-0.1.schema.json"
SCHEMA_VERSION = "decision-models/0.1"
MAX_WIRE_BYTES = 262_144
PROBABILITY_TOLERANCE = 1e-6
DISPOSITIONS = frozenset({"candidate_for_review", "continue_bounded_step", "escalate", "abstain"})
_OPERATION_STATUSES = {
    "ok": "succeeded",
    "abstained": "rejected",
    "unsupported": "unavailable",
    "invalid_input": "rejected",
    "invalid_output": "failed",
    "timeout": "timeout",
    "cancelled": "rejected",
    "unavailable": "unavailable",
    "error": "failed",
}
RESULT_STATUSES = frozenset(_OPERATION_STATUSES)
_GATE_FIELDS = (
    "hard_review",
    "source_conflict",
    "privacy_veto",
    "authority_veto",
    "all_required_valid",
    "calibrated",
    "uncertain",
    "eligible_continue",
)

MessageKind: TypeAlias = Literal["request", "result", "capability"]


class _SchemaValidator(Protocol):
    """Describe jsonschema's object-validation boundary without claiming input validity."""

    def iter_errors(self, instance: object, /) -> Iterable[ValidationError]: ...


class DecisionBinding(TypedDict):
    """Checked wire identity fields, shared by requests and results."""

    request_id: str
    task_id: str
    task_spec_hash: str
    case_id: str
    view_id: str
    view_hash: str
    source_manifest_hash: str
    capability_receipt_hash: str


class DecisionModelPort(Protocol):
    """Proposed opt-in port; no production registration is performed here."""

    def capabilities(self) -> Sequence[JsonObject]: ...

    def evaluate(self, operation: Operation, request: Mapping[str, object]) -> OperationResult: ...


@dataclass(frozen=True, slots=True)
class SourceAnchor:
    """Trusted source attachment. Its bytes must not be sent in wire receipts."""

    anchor_id: str
    source_id: str
    case_id: str
    view_id: str
    source_hash: str
    raw_bytes: bytes
    start_byte: int
    end_byte: int
    permitted: bool = True
    unit: str | None = None
    media_anchor_id: str | None = None
    transform_hash: str | None = None
    page_index: int | None = None


@dataclass(frozen=True, slots=True)
class ContractContext:
    """Broker-validated authority and reference context; never provider-controlled."""

    task_id: str
    task_spec_hash: str
    case_id: str
    view_id: str
    view_hash: str
    view_bytes: bytes
    source_manifest_hash: str
    privacy_mode: str
    data_class: str
    compartment_id: str
    instructions: Mapping[str, str]
    questions: Mapping[str, str]
    anchors: Mapping[str, SourceAnchor]
    policy_hash: str
    ontology_release_hash: str | None = None
    hard_review: bool = False
    source_conflict: bool = False
    privacy_veto: bool = False
    authority_veto: bool = False
    calibration_required: bool = False
    calibrator_hash: str | None = None
    eligible_continue: bool = False
    now_monotonic_ns: int | None = None
    trusted_candidate_sets: Mapping[str, str] = field(default_factory=dict[str, str])
    trusted_rubrics: Mapping[str, str] = field(default_factory=dict[str, str])
    trusted_fields: frozenset[str] = frozenset()
    rust_gate: RustGate | None = None


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(value: str) -> object:
    raise ValueError("non-finite JSON constant: " + value)


def _check_finite(value: object) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("non-finite JSON number")
    if is_object(value):
        for part in value.values():
            _check_finite(part)
    elif is_array(value):
        for part in value:
            _check_finite(part)


def strict_decode(raw: bytes | str, *, max_bytes: int = MAX_WIRE_BYTES) -> JsonObject:
    """Decode one bounded JSON object, rejecting duplicate and non-finite values."""

    payload = raw.encode("utf-8") if isinstance(raw, str) else raw
    if not payload or len(payload) > max_bytes:
        raise ValueError("invalid wire size")
    try:
        decoded: object = json.loads(
            payload, object_pairs_hook=_unique_pairs, parse_constant=_reject_constant
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid JSON encoding or syntax") from exc
    _check_finite(decoded)
    return require_object(decoded, context="decision-model wire")


def _schema(text: str) -> JsonObject:
    parsed: object = json.loads(text)
    schema = require_object(parsed, context="decision-model schema")
    Draft202012Validator.check_schema(schema)
    return schema


def schema_for(kind: MessageKind) -> JsonObject:
    """Return a self-contained canonical schema for the selected wire envelope."""

    schema = _schema(SCHEMA_PATH.read_text(encoding="utf-8"))
    return {"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": f"#/$defs/{kind}"}


@lru_cache(maxsize=3)
def _validator_for(kind: MessageKind, schema_text: str) -> _SchemaValidator:
    """Reuse private validators by schema text without exposing their objects."""
    schema = _schema(schema_text)
    envelope = {
        "$schema": schema["$schema"],
        "$defs": schema["$defs"],
        "$ref": f"#/$defs/{kind}",
    }
    return cast(_SchemaValidator, Draft202012Validator(envelope, format_checker=FormatChecker()))


def _schema_errors(value: object, kind: MessageKind) -> list[str]:
    validator = _validator_for(kind, SCHEMA_PATH.read_text(encoding="utf-8"))
    # Instance paths may include untrusted property names; messages may quote
    # entire rejected values. Use only paths through the trusted local schema.
    return sorted(
        {
            f"{kind}.schema:{'/'.join(str(p) for p in error.absolute_schema_path)}"
            for error in validator.iter_errors(value)
        }
    )


def validate_capability(capability: object) -> list[str]:
    """Validate declarative features without inferring measured runtime support."""

    return _schema_errors(capability, "capability")


def registry_compatibility(candidate_state: str) -> str | None:
    """Safe descriptive mapping; never mutate or qualify the shared registry."""

    return {
        "candidate": "interface_contract",
        "contract_tested": "interface_contract",
        "measured_research": "experimental",
        "task_qualified": "experimental",
        "unavailable": "unavailable",
        "withdrawn": "unavailable",
    }.get(candidate_state)


def runtime_route_eligible(capability: object, registry: object) -> bool:
    """A DM02 contract pass is never an executable route or runtime admission."""

    # An actual admission is owned by the runtime/assurance coordinator after
    # independent model measurement. This model-free checkpoint cannot grant it.
    _ = capability, registry
    return False


def _rows(value: object) -> list[JsonObject]:
    return object_rows(value)


def _ids(rows: Sequence[Mapping[str, object]], key: str) -> list[str]:
    return [value for item in rows if isinstance(value := item.get(key), str)]


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        result = float(value)
    except (OverflowError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _integer(value: object) -> int | None:
    """Accept JSON Schema integers, including finite integral JSON floats."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and math.isfinite(value) and value.is_integer():
        return int(value)
    return None


def _wire_binding_matches(value: JsonObject, ctx: ContractContext) -> list[str]:
    expected = {
        "task_id": ctx.task_id,
        "task_spec_hash": ctx.task_spec_hash,
        "case_id": ctx.case_id,
        "view_id": ctx.view_id,
        "view_hash": ctx.view_hash,
        "source_manifest_hash": ctx.source_manifest_hash,
    }
    problems = [f"identity.{key}" for key, wanted in expected.items() if value.get(key) != wanted]
    raw_hash = "sha256:" + sha256(ctx.view_bytes).hexdigest()
    if ctx.view_hash != raw_hash:
        problems.append("identity.trusted_view_bytes")
    return problems


def validate_request(request: object, context: ContractContext, capability: object) -> list[str]:
    """Check shape, exact evidence identity, privacy and declared features."""

    errors = _schema_errors(request, "request")
    errors.extend(validate_capability(capability))
    if errors:
        return errors
    req = require_object(request, context="request")
    cap = require_object(capability, context="capability")
    errors.extend(_wire_binding_matches(req, context))
    if req.get("capability_receipt_hash") != fingerprint(cap):
        errors.append("identity.capability_receipt_hash")
    for key, expected in (
        ("privacy_mode", context.privacy_mode),
        ("data_class", context.data_class),
        ("compartment_id", context.compartment_id),
    ):
        if req.get(key) != expected:
            errors.append(f"authority.{key}")
    privacy = require_object(cap["privacy"], context="capability privacy")
    modes = privacy["allowed_modes"]
    classes = privacy["allowed_data_classes"]
    if (
        not is_array(modes)
        or context.privacy_mode not in modes
        or not is_array(classes)
        or context.data_class not in classes
    ):
        errors.append("authority.capability_scope")
    if context.privacy_veto or context.authority_veto:
        errors.append("authority.hard_veto")
    identifiers = req["source_anchor_ids"]
    if is_array(identifiers):
        for anchor_id in identifiers:
            if isinstance(anchor_id, str):
                anchor = context.anchors.get(anchor_id)
                if anchor is None or not anchor.permitted:
                    errors.append("source.unpermitted_anchor")
                elif anchor.case_id != context.case_id or anchor.view_id != context.view_id:
                    errors.append("source.cross_case_or_view")
    questions = _rows(req["questions"])
    ids = _ids(questions, "question_id")
    if len(ids) != len(set(ids)) or set(ids) != set(context.questions):
        errors.append("question.identity_set")
    limits = require_object(cap["limits"], context="limits")
    max_questions = _integer(limits["max_questions"])
    if max_questions is None or len(questions) > max_questions:
        errors.append("capability.question_limit")
    operation = require_object(req["operation"], context="operation")
    timeout = _number(operation["timeout_seconds"])
    maximum_timeout = _number(limits["timeout_seconds"])
    if timeout is None or maximum_timeout is None or timeout > maximum_timeout:
        errors.append("capability.timeout_limit")
    deadline = _integer(operation["deadline_monotonic_ns"])
    if deadline is None:
        errors.append("operation.invalid_deadline")
    elif context.now_monotonic_ns is not None and deadline <= context.now_monotonic_ns:
        errors.append("operation.deadline_expired")
    combinations = {
        (item["kind"], item["modality"], item["multiple"]) for item in _rows(cap["supported"])
    }
    for question in questions:
        kind = question["kind"]
        qid = question["question_id"]
        if context.questions.get(str(qid)) != kind:
            errors.append("question.registered_kind")
        iid = question["instruction_id"]
        if context.instructions.get(str(iid)) != question["instruction_hash"]:
            errors.append("question.untrusted_instruction")
        mode = "image" if kind in {"box", "boxes"} else "text"
        mult = question["multiple"] if kind == "choice" else False
        if (kind, mode, mult) not in combinations:
            errors.append("capability.unsupported_primitive")
        if kind == "choice":
            candidates = _rows(question["candidates"])
            ids = _ids(candidates, "candidate_id")
            if len(ids) != len(set(ids)):
                errors.append("choice.duplicate_candidate")
            max_candidates = _integer(limits["max_candidates"])
            if max_candidates is None or len(candidates) > max_candidates:
                errors.append("capability.candidate_limit")
            if question["candidate_set_hash"] != fingerprint(question["candidates"]):
                errors.append("choice.candidate_hash")
            if context.trusted_candidate_sets.get(str(qid)) != question["candidate_set_hash"]:
                errors.append("choice.untrusted_candidate_set")
            if question.get("ontology_release_hash") != context.ontology_release_hash:
                errors.append("choice.ontology_release")
        if kind == "score":
            if context.trusted_rubrics.get(str(question["rubric_id"])) != question["rubric_hash"]:
                errors.append("score.untrusted_rubric")
            definition = {
                key: question[key] for key in ("rubric_id", "ordered_levels", "severe_level_ids")
            }
            if question["rubric_hash"] != fingerprint(definition):
                errors.append("score.rubric_hash")
            levels = _rows(question["ordered_levels"])
            levels_ids = _ids(levels, "level_id")
            order = [
                value for part in levels if (value := _integer(part["severity_order"])) is not None
            ]
            if (
                len(order) != len(levels)
                or len(set(levels_ids)) != len(levels_ids)
                or order != sorted(set(order))
            ):
                errors.append("score.level_order")
            severe = question["severe_level_ids"]
            if is_array(severe) and not {str(x) for x in severe}.issubset(levels_ids):
                errors.append("score.severe_membership")
        if (
            kind in {"text", "number", "date", "box", "boxes"}
            and question["field_spec_id"] not in context.trusted_fields
        ):
            errors.append("field.untrusted_definition")
        if kind in {"box", "boxes"} and not any(
            anchor.media_anchor_id == question["media_anchor_id"]
            and anchor.transform_hash == question["transform_hash"]
            and anchor.page_index == question["page_index"]
            and not _validate_anchor(anchor_id, req, context)
            for anchor_id, anchor in context.anchors.items()
        ):
            errors.append("source.unpermitted_media")
    return sorted(set(errors))


def _validate_anchor(
    anchor_id: object, req: JsonObject, ctx: ContractContext, *, expected_text: str | None = None
) -> list[str]:
    if not isinstance(anchor_id, str):
        return ["source.missing_anchor"]
    requested_anchor_ids = req["source_anchor_ids"]
    if not is_array(requested_anchor_ids) or anchor_id not in requested_anchor_ids:
        return ["source.outside_view"]
    anchor = ctx.anchors.get(anchor_id)
    if anchor is None or not anchor.permitted:
        return ["source.unpermitted_anchor"]
    if anchor.case_id != ctx.case_id or anchor.view_id != ctx.view_id:
        return ["source.cross_case_or_view"]
    if anchor.source_hash != "sha256:" + sha256(anchor.raw_bytes).hexdigest():
        return ["source.stale_bytes_hash"]
    if (
        anchor.start_byte < 0
        or anchor.start_byte >= anchor.end_byte
        or anchor.end_byte > len(anchor.raw_bytes)
    ):
        return ["source.byte_span_bounds"]
    if expected_text is not None:
        try:
            actual = anchor.raw_bytes[anchor.start_byte : anchor.end_byte].decode("utf-8")
        except UnicodeDecodeError:
            return ["source.partial_utf8"]
        if actual != expected_text:
            return ["source.mismatched_text"]
    return []


def _primitive_errors(
    output: JsonObject, question: JsonObject, req: JsonObject, ctx: ContractContext, cap: JsonObject
) -> list[str]:
    kind = question["kind"]
    errors: list[str] = []
    if output["kind"] != kind:
        return ["output.kind"]
    if kind == "choice":
        candidates = _rows(question["candidates"])
        ids = set(_ids(candidates, "candidate_id"))
        values = require_object(output["probabilities"], context="probabilities")
        selected = output["selected_ids"]
        if set(values) != ids or not is_array(selected) or not set(selected).issubset(ids):
            errors.append("choice.candidate_set")
        if output["multiple"] != question["multiple"]:
            errors.append("choice.multiple")
        if question["multiple"] and is_array(selected):
            expected_selected = {
                key
                for key, value in values.items()
                if _number(value) is not None and float(str(value)) >= 0.5
            }
            if set(selected) != expected_selected:
                errors.append("choice.multilabel_selection")
        if not question["multiple"]:
            probs = [_number(v) for v in values.values()]
            if any(v is None for v in probs):
                errors.append("probability.invalid")
            elif abs(sum(v for v in probs if v is not None) - 1) > PROBABILITY_TOLERANCE:
                errors.append("choice.exclusive_mass")
            # This function is called only for an answer with status "ok".
            # A missing exclusive prediction must instead explicitly abstain.
            if is_array(selected) and len(selected) != 1:
                errors.append("choice.exclusive_selection")
    if kind == "score":
        levels = _rows(question["ordered_levels"])
        ids = _ids(levels, "level_id")
        values = require_object(output["probabilities"], context="score probabilities")
        if output["ordered_level_ids"] != ids or set(values) != set(ids):
            errors.append("score.level_identity")
        probs = [_number(v) for v in values.values()]
        if (
            any(v is None for v in probs)
            or abs(sum(v for v in probs if v is not None) - 1) > PROBABILITY_TOLERANCE
        ):
            errors.append("score.probability_mass")
    if kind in {"text", "number", "date", "box", "boxes"}:
        found = _number(output["found"])
        value = output["value"]
        if found is None:
            errors.append("typed.found")
        elif found < 0.5 and (
            value is not None
            or output["unit"] is not None
            or output["source_anchor_id"] is not None
        ):
            errors.append("typed.below_found_boundary")
        if value is not None:
            text = value if kind in {"text", "date"} and isinstance(value, str) else None
            if kind == "number":
                text = str(value)
            errors.extend(
                _validate_anchor(output["source_anchor_id"], req, ctx, expected_text=text)
            )
        if kind == "number" and value is not None:
            unit = output["unit"]
            allowed_units = question["allowed_units"]
            if not is_array(allowed_units) or unit not in allowed_units:
                errors.append("number.unit_not_allowed")
            anchor = ctx.anchors.get(str(output["source_anchor_id"]))
            if anchor is None or anchor.unit != unit:
                errors.append("number.unproven_unit")
            v = _number(value)
            for bound in ("minimum", "maximum"):
                b = _number(question.get(bound))
                if (
                    v is not None
                    and b is not None
                    and ((bound == "minimum" and v < b) or (bound == "maximum" and v > b))
                ):
                    errors.append("number.bounds")
        if kind == "date" and value is not None and isinstance(value, str):
            if question["precision"] != "day":
                errors.append("date.unadmitted_precision")
            else:
                try:
                    date.fromisoformat(value)
                except ValueError:
                    errors.append("date.invalid_calendar")
        if kind in {"box", "boxes"} and value is not None:
            anchor = ctx.anchors.get(str(output["source_anchor_id"]))
            if (
                anchor is None
                or anchor.media_anchor_id != question["media_anchor_id"]
                or anchor.transform_hash != question["transform_hash"]
                or anchor.page_index != question["page_index"]
                or any(
                    output[key] != question[key]
                    for key in ("media_anchor_id", "transform_hash", "page_index")
                )
            ):
                errors.append("region.media_transform")
            regions = [value] if kind == "box" else value
            if is_array(regions):
                maximum = _integer(question["max_regions"]) if kind == "boxes" else 1
                limits = require_object(cap["limits"], context="capability limits")
                max_regions = _integer(limits["max_regions"])
                if (
                    maximum is None
                    or max_regions is None
                    or len(regions) > maximum
                    or len(regions) > max_regions
                ):
                    errors.append("region.count_limit")
                seen: set[tuple[float, float, float, float]] = set()
                for region in regions:
                    if not is_object(region):
                        errors.append("region.shape")
                        continue
                    left = _number(region["left"])
                    top = _number(region["top"])
                    right = _number(region["right"])
                    bottom = _number(region["bottom"])
                    if left is None or right is None or top is None or bottom is None:
                        errors.append("region.non_numeric")
                        continue
                    if not left < right or not top < bottom:
                        errors.append("region.inverted")
                    coords = (left, top, right, bottom)
                    if coords in seen:
                        errors.append("region.duplicate")
                    seen.add(coords)
    return errors


def gate_disposition(
    *,
    hard_review: bool = False,
    source_conflict: bool = False,
    privacy_veto: bool = False,
    authority_veto: bool = False,
    all_required_valid: bool = True,
    calibrated: bool = True,
    uncertain: bool = False,
    eligible_continue: bool = False,
) -> Literal["abstain", "escalate", "candidate_for_review", "continue_bounded_step"]:
    """Deterministic, model-independent recommendation; never an approval."""

    if privacy_veto or authority_veto:
        return "abstain"
    if hard_review or source_conflict:
        return "escalate"
    if not all_required_valid or not calibrated or uncertain:
        return "abstain"
    return "continue_bounded_step" if eligible_continue else "candidate_for_review"


@dataclass(frozen=True, slots=True)
class _ResultInspection:
    errors: list[str]
    flags: tuple[bool, ...] | None = None
    expected_disposition: str | None = None


def _oracle_disposition(flags: tuple[bool, ...]) -> str:
    return gate_disposition(
        hard_review=flags[0],
        source_conflict=flags[1],
        privacy_veto=flags[2],
        authority_veto=flags[3],
        all_required_valid=flags[4],
        calibrated=flags[5],
        uncertain=flags[6],
        eligible_continue=flags[7],
    )


def _inspect_result(
    result: object,
    request: object,
    context: ContractContext,
    capability: object,
    *,
    native_check: bool,
) -> _ResultInspection:
    """One validation path supplies both the v1 validator and explicit explanations."""

    errors = _schema_errors(result, "result")
    errors.extend(validate_request(request, context, capability))
    if errors:
        return _ResultInspection(errors)
    res = require_object(result, context="result")
    req = require_object(request, context="request")
    cap = require_object(capability, context="capability")
    for key in (
        "request_id",
        "task_id",
        "task_spec_hash",
        "case_id",
        "view_id",
        "view_hash",
        "source_manifest_hash",
        "capability_receipt_hash",
    ):
        if res.get(key) != req.get(key):
            errors.append(f"result.identity.{key}")
    questions = {str(q["question_id"]): q for q in _rows(req["questions"])}
    answers = _rows(res["answers"])
    ids = _ids(answers, "question_id")
    if len(ids) != len(set(ids)) or set(ids) != set(questions):
        errors.append("result.answer_set")
    for answer in answers:
        question = questions.get(str(answer["question_id"]))
        if question is None:
            continue
        if answer["kind"] != question["kind"]:
            errors.append("result.answer_kind")
            continue
        if answer["status"] == "ok":
            output = require_object(answer["output"], context="answer output")
            errors.extend(_primitive_errors(output, question, req, context, cap))
        calibration = require_object(answer["calibration"], context="calibration")
        calibrated = calibration["calibrated_probabilities"]
        calibrator_hash = calibration["calibrator_hash"]
        if (calibrated is None) != (calibrator_hash is None):
            errors.append("calibration.partial_binding")
        if calibrator_hash is not None and calibrator_hash != context.calibrator_hash:
            errors.append("calibration.stale_binding")
        if calibrated is not None:
            values = require_object(calibrated, context="calibrated probabilities")
            if question["kind"] == "noul" and set(values) != {"yes"}:
                errors.append("calibration.noul_keys")
            if question["kind"] in {"choice", "score"}:
                ids_for_prob = (
                    _ids(_rows(question["candidates"]), "candidate_id")
                    if question["kind"] == "choice"
                    else _ids(_rows(question["ordered_levels"]), "level_id")
                )
                if set(values) != set(ids_for_prob):
                    errors.append("calibration.class_keys")
                if question["kind"] == "score" or not question["multiple"]:
                    probs = [_number(value) for value in values.values()]
                    if (
                        any(value is None or not 0 <= value <= 1 for value in probs)
                        or abs(sum(value for value in probs if value is not None) - 1)
                        > PROBABILITY_TOLERANCE
                    ):
                        errors.append("calibration.exclusive_mass")
    if res["status"] == "ok" and any(a["status"] != "ok" for a in answers):
        errors.append("result.partial_success")
    if res["status"] != "ok" and all(a["status"] == "ok" for a in answers):
        errors.append("result.false_failure")
    policy = require_object(res["policy"], context="result policy")
    if policy["policy_hash"] != context.policy_hash:
        errors.append("policy.identity")
    calibrated_ok = not context.calibration_required or (
        context.calibrator_hash is not None
        and all(
            is_object(calibration_value := a.get("calibration"))
            and is_object(calibration_value.get("calibrated_probabilities"))
            and calibration_value.get("calibrator_hash") == context.calibrator_hash
            for a in answers
        )
    )
    all_required_valid = not errors and res["status"] == "ok"
    flags = (
        context.hard_review,
        context.source_conflict,
        context.privacy_veto,
        context.authority_veto,
        all_required_valid,
        calibrated_ok,
        False,
        context.eligible_continue,
    )
    expected_disposition = _oracle_disposition(flags)
    if native_check and context.rust_gate is not None:
        native_error = verify_rust_gate(context.rust_gate, flags, expected_disposition)
        if native_error is not None:
            errors.append(native_error)
    if policy["disposition"] != expected_disposition:
        errors.append("policy.disposition_override")
    return _ResultInspection(sorted(set(errors)), flags, expected_disposition)


def validate_result(
    result: object, request: object, context: ContractContext, capability: object
) -> list[str]:
    """Validate exact response binding, primitive semantics and fail-closed policy."""
    return _inspect_result(result, request, context, capability, native_check=True).errors


def validate_operation_request(
    operation: Operation, request: object, context: ContractContext, capability: object
) -> list[str]:
    """Bind the existing shared operation to an otherwise admissible DM02 request."""
    errors = validate_request(request, context, capability)
    if errors:
        return errors
    req = require_object(request, context="request")
    wire = require_object(req["operation"], context="operation")
    for field_name, actual in (
        ("operation_id", operation.operation_id),
        ("idempotency_key", operation.idempotency_key),
        ("timeout_seconds", _number(operation.timeout_seconds)),
    ):
        if actual != wire[field_name]:
            errors.append(f"operation.{field_name}")
    if operation.privacy_mode != req["privacy_mode"]:
        errors.append("operation.privacy_mode")
    return errors


def map_operation_result(
    operation: Operation,
    result: object,
    request: object,
    context: ContractContext,
    capability: object,
) -> OperationResult:
    """Map checked advisory output without dispatch, registration or retry authority.

    A shared success means a valid result envelope, never policy approval. The
    copied canonical payload retains its original status and policy disposition.
    Rejected bindings expose no provider values and never reach the native gate.
    """
    if validate_operation_request(operation, request, context, capability):
        return OperationResult("rejected", {}, diagnostic="decision_model.invalid_request")
    if _inspect_result(result, request, context, capability, native_check=False).errors:
        return OperationResult("failed", {}, diagnostic="decision_model.invalid_result")
    if context.rust_gate is not None and validate_result(result, request, context, capability):
        return OperationResult("failed", {}, diagnostic="decision_model.invalid_result")
    payload = deepcopy(require_object(result, context="result"))
    status = str(payload["status"])
    return OperationResult(
        _OPERATION_STATUSES[status],
        payload,
        diagnostic=None if status == "ok" else f"decision_model.{status}",
    )


def explain_result(
    result: object,
    request: object,
    context: ContractContext,
    capability: object,
    *,
    hypothetical_changes: object = None,
) -> JsonObject:
    """Explain checked policy facts, optionally comparing one explicit what-if.

    A trusted broker must select a qualified native gate. The original validator
    and frozen Python policy remain authoritative for validation and parity.
    At most eight Boolean edits and two native assessments are permitted. These
    edits are hypotheses, not evidence repairs, source truth or action approval;
    no accepted result, context, permission or stored state is changed.
    """
    inspection = _inspect_result(result, request, context, capability, native_check=False)
    errors: list[str] = []
    report: JsonObject = {
        "schema_version": "rcagent-dm02-explanation.v1",
        "authorises_action": False,
        "hypothetical_applied": False,
        "validation_errors": inspection.errors,
        "explanation_errors": errors,
        "baseline": None,
        "hypothetical": None,
    }
    changes: JsonObject | None = None
    if hypothetical_changes is not None:
        if (
            not is_object(hypothetical_changes)
            or len(hypothetical_changes) > len(_GATE_FIELDS)
            or any(
                key not in _GATE_FIELDS or type(value) is not bool
                for key, value in hypothetical_changes.items()
            )
        ):
            errors.append("policy.hypothetical_input")
            return report
        changes = hypothetical_changes
    if inspection.flags is None or inspection.expected_disposition is None:
        return report
    if context.rust_gate is None:
        errors.append("policy.rust_gate_required")
        return report
    flags = inspection.flags
    try:
        baseline = explain_rust_gate(context.rust_gate, flags, inspection.expected_disposition)
    except RustGateError as exc:
        errors.append(str(exc))
        return report
    report["baseline"] = {
        "binding": {
            "task_spec_hash": context.task_spec_hash,
            "view_hash": context.view_hash,
            "source_manifest_hash": context.source_manifest_hash,
            "policy_hash": context.policy_hash,
        },
        "inputs": dict(zip(_GATE_FIELDS, flags, strict=True)),
        "assessment": baseline.as_json(),
    }
    if changes is None:
        return report
    alternate_flags = tuple(
        bool(changes.get(field, flag)) for field, flag in zip(_GATE_FIELDS, flags, strict=True)
    )
    try:
        alternate = (
            baseline
            if alternate_flags == flags
            else explain_rust_gate(
                context.rust_gate, alternate_flags, _oracle_disposition(alternate_flags)
            )
        )
    except RustGateError as exc:
        errors.append("hypothetical." + str(exc))
        return report
    report["hypothetical"] = {
        "hypothetical": True,
        "inputs": dict(zip(_GATE_FIELDS, alternate_flags, strict=True)),
        "changes": [
            {"field": field, "before": before, "after": after}
            for field, before, after in zip(_GATE_FIELDS, flags, alternate_flags, strict=True)
            if before != after
        ],
        "assessment": alternate.as_json(),
    }
    return report


def idempotency_identity(request: object) -> str:
    """Cache identity includes all immutable request bindings, not only the key."""

    errors = _schema_errors(request, "request")
    if errors:
        raise ValueError("invalid request for idempotency binding")
    value = require_object(request, context="request")
    operation = require_object(value["operation"], context="operation")
    return fingerprint(
        {
            "key": operation["idempotency_key"],
            "request_id": value["request_id"],
            "task": value["task_spec_hash"],
            "case": value["case_id"],
            "view": value["view_hash"],
            "sources": value["source_manifest_hash"],
            "privacy_mode": value["privacy_mode"],
            "data_class": value["data_class"],
            "compartment_id": value["compartment_id"],
            "capability": value["capability_receipt_hash"],
            "questions": value["questions"],
        }
    )


def severe_tail_probability(output: object, question: object) -> float:
    """Calculate a research diagnostic without changing provider-native scores."""

    if not is_object(output) or not is_object(question) or output.get("kind") != "score":
        raise ValueError("score output and question are required")
    values = output.get("probabilities")
    severe = question.get("severe_level_ids")
    if not is_object(values) or not is_array(severe):
        raise ValueError("incomplete score probability binding")
    total = 0.0
    for level in severe:
        if not isinstance(level, str) or level not in values:
            raise ValueError("unknown severe level")
        value = _number(values[level])
        if value is None or not 0 <= value <= 1:
            raise ValueError("invalid severe probability")
        total += value
    return total
