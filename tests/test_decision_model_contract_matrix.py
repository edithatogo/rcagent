"""Independent DM02 model-free envelope and invariant controls.

Each C01-C42 scenario uses newly authored synthetic data. Success demonstrates
software-contract checks only; no model, patient case or clinical authority.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Iterable
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import Protocol, cast

import pytest
from hypothesis import given
from hypothesis import strategies as st
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from tools import decision_model_contracts as dm
from tools.evidence_core import fingerprint
from tools.evidence_ports import Operation
from tools.json_shapes import JsonObject, is_array, require_object
from tools.rust_decision_gate import RustGate


class SchemaValidator(Protocol):
    """Use the upstream validator without assuming the synthetic input is valid."""

    def iter_errors(self, instance: object, /) -> Iterable[ValidationError]: ...


def _hash_bytes(value: bytes) -> str:
    return "sha256:" + sha256(value).hexdigest()


def _array(value: object) -> list[object]:
    assert is_array(value)
    return value


def _obj(value: object) -> JsonObject:
    return require_object(value, context="synthetic test fixture")


def _question(request: JsonObject) -> JsonObject:
    return _obj(_array(request["questions"])[0])


def _answer(result: JsonObject) -> JsonObject:
    return _obj(_array(result["answers"])[0])


def _payload(result: JsonObject) -> JsonObject:
    return _obj(_answer(result)["output"])


def _capability() -> JsonObject:
    return {
        "message_type": "capability",
        "schema_version": dm.SCHEMA_VERSION,
        "provider_id": "fixture-provider",
        "model_id": "fixture-no-model",
        "model_revision": "source-revision",
        "weight_hash": None,
        "tokenizer_hash": None,
        "runtime_id": "fixture-not-installed",
        "runtime_revision": "source-build",
        "precision": "fp32",
        "device_profile_hash": None,
        "candidate_state": "contract_tested",
        "supported": [
            {
                "kind": kind,
                "modality": "image" if kind in {"box", "boxes"} else "text",
                "multiple": multiple,
            }
            for kind in ("noul", "choice", "score", "text", "number", "date", "box", "boxes")
            for multiple in ((False, True) if kind == "choice" else (False,))
        ],
        "limits": {
            "max_questions": 8,
            "max_candidates": 8,
            "max_regions": 4,
            "max_payload_bytes": 262144,
            "timeout_seconds": 120,
        },
        "privacy": {
            "allowed_modes": ["fully_local"],
            "allowed_data_classes": ["synthetic"],
            "remote_code": False,
            "external_inference": False,
            "telemetry": "disabled",
        },
        "measurement_receipt_hash": None,
    }


def _sample() -> tuple[JsonObject, JsonObject, JsonObject, dm.ContractContext]:
    raw = "Report é date 2026-11-17 volume 5 mg".encode()
    start = raw.index("é".encode())
    anchor = dm.SourceAnchor(
        anchor_id="anchor-1",
        source_id="source-1",
        case_id="case-1",
        view_id="view-1",
        source_hash=_hash_bytes(raw),
        raw_bytes=raw,
        start_byte=start,
        end_byte=start + len("é".encode()),
    )
    context = dm.ContractContext(
        task_id="synthetic-task",
        task_spec_hash=_hash_bytes(b"task"),
        case_id="case-1",
        view_id="view-1",
        view_hash=_hash_bytes(raw),
        view_bytes=raw,
        source_manifest_hash=_hash_bytes(b"manifest"),
        privacy_mode="fully_local",
        data_class="synthetic",
        compartment_id="fixture-only",
        instructions={"noul-rubric": _hash_bytes(b"instruction")},
        questions={"q-severe": "noul"},
        anchors={"anchor-1": anchor},
        policy_hash=_hash_bytes(b"policy"),
    )
    capability = _capability()
    request: JsonObject = {
        "message_type": "request",
        "schema_version": dm.SCHEMA_VERSION,
        "request_id": "request-1",
        "task_id": context.task_id,
        "task_spec_hash": context.task_spec_hash,
        "case_id": context.case_id,
        "view_id": context.view_id,
        "view_hash": context.view_hash,
        "source_manifest_hash": context.source_manifest_hash,
        "capability_receipt_hash": fingerprint(capability),
        "privacy_mode": context.privacy_mode,
        "data_class": context.data_class,
        "compartment_id": context.compartment_id,
        "source_anchor_ids": ["anchor-1"],
        "questions": [
            {
                "kind": "noul",
                "question_id": "q-severe",
                "instruction_id": "noul-rubric",
                "instruction_hash": context.instructions["noul-rubric"],
            }
        ],
        "operation": {
            "operation_id": "synthetic-evaluate",
            "idempotency_key": "key-1",
            "timeout_seconds": 30,
            "deadline_monotonic_ns": 9_999_999_999,
        },
    }
    result: JsonObject = {
        "message_type": "result",
        "schema_version": dm.SCHEMA_VERSION,
        **{
            name: request[name]
            for name in (
                "request_id",
                "task_id",
                "task_spec_hash",
                "case_id",
                "view_id",
                "view_hash",
                "source_manifest_hash",
                "capability_receipt_hash",
            )
        },
        "status": "ok",
        "authority_label": "advisory_candidate",
        "answers": [
            {
                "question_id": "q-severe",
                "kind": "noul",
                "status": "ok",
                "output": {"kind": "noul", "p_yes": 0.25},
                "native": {"raw_response_hash": None, "semantics": "mock-binary"},
                "calibration": {"calibrator_hash": None, "calibrated_probabilities": None},
            }
        ],
        "usage": {"elapsed_ms": None, "retries": 0, "input_tokens": None, "output_tokens": None},
        "policy": {
            "policy_hash": context.policy_hash,
            "disposition": "candidate_for_review",
            "reasons": [],
        },
    }
    return request, result, capability, context


@pytest.mark.parametrize(
    ("status", "shared_status"),
    [
        ("ok", "succeeded"),
        ("abstained", "rejected"),
        ("unsupported", "unavailable"),
        ("invalid_input", "rejected"),
        ("invalid_output", "failed"),
        ("timeout", "timeout"),
        ("cancelled", "rejected"),
        ("unavailable", "unavailable"),
        ("error", "failed"),
    ],
)
def test_shared_result_mapping_preserves_advisory_status_without_retry(
    status: str, shared_status: str
) -> None:
    request, result, capability, context = _sample()
    operation = Operation("synthetic-evaluate", 30.0, "key-1", "fully_local")
    if status != "ok":
        result["status"] = status
        _answer(result).update({"status": status, "output": None})
        _obj(result["policy"])["disposition"] = "abstain"
    original = deepcopy(result)
    mapped = dm.map_operation_result(operation, result, request, context, capability)
    assert mapped.status == shared_status
    assert mapped.payload == original
    assert mapped.payload["authority_label"] == "advisory_candidate"
    assert not mapped.retryable
    assert mapped.diagnostic == (None if status == "ok" else f"decision_model.{status}")
    _obj(mapped.payload["policy"])["disposition"] = "changed-by-caller"
    assert result == original
    assert dm.runtime_route_eligible(capability, {"models": []}) is False


@pytest.mark.parametrize(
    ("operation", "diagnostic"),
    [
        (Operation("other", 30, "key-1", "fully_local"), "operation.operation_id"),
        (Operation("synthetic-evaluate", 30, "other", "fully_local"), "operation.idempotency_key"),
        (Operation("synthetic-evaluate", 29, "key-1", "fully_local"), "operation.timeout_seconds"),
        (
            Operation("synthetic-evaluate", float("nan"), "key-1", "fully_local"),
            "operation.timeout_seconds",
        ),
        (
            Operation("synthetic-evaluate", float("inf"), "key-1", "fully_local"),
            "operation.timeout_seconds",
        ),
        (
            Operation("synthetic-evaluate", True, "key-1", "fully_local"),
            "operation.timeout_seconds",
        ),
        (Operation("synthetic-evaluate", 30, "key-1", "public_remote"), "operation.privacy_mode"),
    ],
)
def test_shared_operation_mismatch_is_rejected_before_native_assessment(
    operation: Operation, diagnostic: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    request, result, capability, context = _sample()
    if operation.timeout_seconds is True:
        _obj(request["operation"])["timeout_seconds"] = 1
    context = replace(context, rust_gate=RustGate(tmp_path / "not-called", "0" * 64))

    def unexpected(*args: object) -> None:
        pytest.fail("invalid operation reached the native gate")

    monkeypatch.setattr(dm, "verify_rust_gate", unexpected)
    assert dm.validate_operation_request(operation, request, context, capability) == [diagnostic]
    mapped = dm.map_operation_result(operation, result, request, context, capability)
    assert (mapped.status, mapped.payload, mapped.retryable, mapped.diagnostic) == (
        "rejected",
        {},
        False,
        "decision_model.invalid_request",
    )


@pytest.mark.parametrize(
    "veto", ["privacy_veto", "authority_veto", "expired", "changed_capability"]
)
def test_shared_mapping_reuses_request_vetoes(
    veto: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    request, result, capability, context = _sample()
    operation = Operation("synthetic-evaluate", 30, "key-1", "fully_local")
    context = replace(context, rust_gate=RustGate(tmp_path / "not-called", "0" * 64))
    if veto == "privacy_veto":
        context = replace(context, privacy_veto=True)
    elif veto == "authority_veto":
        context = replace(context, authority_veto=True)
    elif veto == "expired":
        context = replace(context, now_monotonic_ns=10_000_000_000)
    else:
        capability["runtime_revision"] = "unreceived-revision"

    def unexpected(*args: object) -> None:
        pytest.fail("inadmissible request reached the native gate")

    monkeypatch.setattr(dm, "verify_rust_gate", unexpected)
    assert dm.validate_operation_request(operation, request, context, capability)
    mapped = dm.map_operation_result(operation, result, request, context, capability)
    assert mapped.status == "rejected"
    assert mapped.payload == {}
    assert mapped.diagnostic == "decision_model.invalid_request"


@pytest.mark.parametrize("violation", ["shape", "identity", "policy", "authority"])
def test_shared_mapping_discards_invalid_results_before_native_assessment(
    violation: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    request, result, capability, context = _sample()
    operation = Operation("synthetic-evaluate", 30, "key-1", "fully_local")
    context = replace(context, rust_gate=RustGate(tmp_path / "not-called", "0" * 64))
    if violation == "shape":
        result["status"] = "unexpected-private-text"
    elif violation == "identity":
        result["request_id"] = "unexpected-private-text"
    elif violation == "policy":
        _obj(result["policy"])["disposition"] = "continue_bounded_step"
    else:
        result["authority_label"] = "approved"

    def unexpected(*args: object) -> None:
        pytest.fail("invalid result reached the native gate")

    monkeypatch.setattr(dm, "verify_rust_gate", unexpected)
    mapped = dm.map_operation_result(operation, result, request, context, capability)
    assert (mapped.status, mapped.payload, mapped.retryable, mapped.diagnostic) == (
        "failed",
        {},
        False,
        "decision_model.invalid_result",
    )


@pytest.mark.parametrize("native_error", [None, "policy.rust_gate_disagreement"])
def test_shared_mapping_checks_the_configured_native_gate_once(
    native_error: str | None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    request, result, capability, context = _sample()
    operation = Operation("synthetic-evaluate", 30, "key-1", "fully_local")
    gate = RustGate(tmp_path / "synthetic-gate", "0" * 64)
    context = replace(context, rust_gate=gate, source_conflict=True)
    _obj(result["policy"])["disposition"] = "escalate"
    calls: list[tuple[bool, ...]] = []

    def verify(configured: RustGate, flags: tuple[bool, ...], expected: str) -> str | None:
        assert configured is gate
        assert expected == "escalate"
        calls.append(flags)
        return native_error

    monkeypatch.setattr(dm, "verify_rust_gate", verify)
    mapped = dm.map_operation_result(operation, result, request, context, capability)
    assert calls == [(False, True, False, False, True, True, False, False)]
    assert mapped.status == ("succeeded" if native_error is None else "failed")
    assert mapped.payload == (result if native_error is None else {})
    assert not mapped.retryable


def _set_question(
    request: JsonObject,
    result: JsonObject,
    context: dm.ContractContext,
    question: JsonObject,
    output: JsonObject,
) -> dm.ContractContext:
    request["questions"] = [question]
    answer = _answer(result)
    answer["question_id"] = question["question_id"]
    answer["kind"] = question["kind"]
    answer["output"] = output
    return replace(context, questions={str(question["question_id"]): str(question["kind"])})


def test_optional_rust_gate_missing_binary_invalidates_result(tmp_path: Path) -> None:
    request, result, capability, context = _sample()
    context = replace(context, rust_gate=RustGate(tmp_path / "missing", "0" * 64))
    assert dm.validate_result(result, request, context, capability) == ["policy.rust_gate_identity"]


@pytest.mark.parametrize("native_error", [None, "policy.rust_gate_disagreement"])
def test_optional_rust_gate_receives_trusted_policy_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, native_error: str | None
) -> None:
    request, result, capability, context = _sample()
    gate = RustGate(tmp_path / "synthetic-gate", "0" * 64)
    context = replace(context, rust_gate=gate, source_conflict=True, eligible_continue=True)
    _obj(result["policy"])["disposition"] = "escalate"
    calls: list[tuple[bool, ...]] = []

    def verify(configured: RustGate, flags: tuple[bool, ...], expected: str) -> str | None:
        assert configured is gate
        assert expected == "escalate"
        calls.append(flags)
        return native_error

    monkeypatch.setattr(dm, "verify_rust_gate", verify)
    expected_errors: list[str] = [] if native_error is None else [native_error]
    assert dm.validate_result(result, request, context, capability) == expected_errors
    assert calls == [(False, True, False, False, True, True, False, True)]


def _common_question(context: dm.ContractContext, kind: str) -> JsonObject:
    return {
        "kind": kind,
        "question_id": "q-other",
        "instruction_id": "noul-rubric",
        "instruction_hash": context.instructions["noul-rubric"],
    }


def _choice(
    request: JsonObject, result: JsonObject, context: dm.ContractContext, *, multiple: bool = False
) -> dm.ContractContext:
    candidates: list[JsonObject] = [
        {"candidate_id": "alpha", "description": "Synthetic A"},
        {"candidate_id": "beta", "description": "Synthetic B"},
    ]
    question = {
        **_common_question(context, "choice"),
        "multiple": multiple,
        "candidates": candidates,
        "candidate_set_hash": fingerprint(candidates),
        "ontology_release_hash": None,
    }
    output: JsonObject = {
        "kind": "choice",
        "multiple": multiple,
        "probabilities": {"alpha": 0.6, "beta": 0.4},
        "selected_ids": ["alpha"],
        "nil_reason": None,
    }
    return replace(
        _set_question(request, result, context, question, output),
        trusted_candidate_sets={"q-other": fingerprint(candidates)},
    )


def _score(
    request: JsonObject, result: JsonObject, context: dm.ContractContext
) -> dm.ContractContext:
    rubric: JsonObject = {
        "rubric_id": "synthetic-rubric",
        "ordered_levels": [
            {"level_id": "high", "description": "Synthetic severe", "severity_order": 0},
            {"level_id": "low", "description": "Synthetic non-severe", "severity_order": 1},
        ],
        "severe_level_ids": ["high"],
    }
    rubric_hash = fingerprint(rubric)
    updated = _set_question(
        request,
        result,
        context,
        {**_common_question(context, "score"), **rubric, "rubric_hash": rubric_hash},
        {
            "kind": "score",
            "ordered_level_ids": ["high", "low"],
            "probabilities": {"high": 0.3, "low": 0.7},
            "native_summary": "low",
            "native_semantics": "category",
        },
    )
    return replace(updated, trusted_rubrics={"synthetic-rubric": rubric_hash})


def _typed(
    request: JsonObject, result: JsonObject, context: dm.ContractContext, kind: str = "text"
) -> dm.ContractContext:
    question = {**_common_question(context, kind), "field_spec_id": "synthetic-field"}
    output: JsonObject = {
        "kind": kind,
        "found": 0.5,
        "value": "é",
        "unit": None,
        "source_anchor_id": "anchor-1",
        "missing_reason": None,
    }
    if kind == "number":
        question["allowed_units"] = ["mg"]
        output["value"] = 5
        output["unit"] = "mg"
    if kind == "date":
        question["precision"] = "day"
        output["value"] = "2026-11-17"
    if kind in {"box", "boxes"}:
        question.update(
            {
                "media_anchor_id": "image-1",
                "transform_hash": _hash_bytes(b"transform"),
                "page_index": 0,
            }
        )
        region = {"left": 0.1, "top": 0.2, "right": 0.8, "bottom": 0.9}
        output.update(
            {
                "media_anchor_id": "image-1",
                "transform_hash": _hash_bytes(b"transform"),
                "page_index": 0,
                "value": [region] if kind == "boxes" else region,
            }
        )
        if kind == "boxes":
            question["max_regions"] = 2
    return replace(
        _set_question(request, result, context, question, output),
        trusted_fields=frozenset({"synthetic-field"}),
    )


def _replace_anchor(
    ctx: dm.ContractContext,
    *,
    target: str | None = None,
    permitted: bool = True,
    case_id: str = "case-1",
    unit: str | None = None,
    media: bool = False,
) -> dm.ContractContext:
    original = ctx.anchors["anchor-1"]
    start = original.raw_bytes.index(target.encode()) if target is not None else original.start_byte
    end = start + len(target.encode()) if target is not None else original.end_byte
    return replace(
        ctx,
        anchors={
            "anchor-1": replace(
                original,
                start_byte=start,
                end_byte=end,
                permitted=permitted,
                case_id=case_id,
                unit=unit,
                media_anchor_id="image-1" if media else None,
                transform_hash=_hash_bytes(b"transform") if media else None,
                page_index=0 if media else None,
            )
        },
    )


def _validate(
    req: JsonObject,
    res: JsonObject,
    cap: JsonObject,
    ctx: dm.ContractContext,
    *,
    request_only: bool = False,
) -> list[str]:
    return (
        dm.validate_request(req, ctx, cap)
        if request_only
        else dm.validate_result(res, req, ctx, cap)
    )


def test_canonical_json_schema_has_complete_dialect_and_parses_all_three_envelopes() -> None:
    req, res, cap, ctx = _sample()
    envelopes: tuple[tuple[dm.MessageKind, JsonObject], ...] = (
        ("request", req),
        ("result", res),
        ("capability", cap),
    )
    for kind, value in envelopes:
        schema = dm.schema_for(kind)
        Draft202012Validator.check_schema(schema)
        validator = cast(SchemaValidator, Draft202012Validator(schema))
        assert list(validator.iter_errors(value)) == []
    assert dm.validate_request(req, ctx, cap) == []
    assert dm.validate_result(res, req, ctx, cap) == []


def test_public_schema_mutation_cannot_change_subsequent_validation() -> None:
    cap = _capability()
    assert dm.validate_capability(cap) == []
    public_schema = dm.schema_for("capability")
    _obj(public_schema["$defs"])["capability"] = {}
    cap["untrusted_extra_field"] = "synthetic"
    assert any(error.endswith("additionalProperties") for error in dm.validate_capability(cap))


def test_schema_content_changes_are_observed_after_prior_validation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw: object = json.loads(dm.SCHEMA_PATH.read_text(encoding="utf-8"))
    schema = _obj(raw)
    path = tmp_path / "synthetic-schema.json"
    path.write_text(json.dumps(schema), encoding="utf-8")
    monkeypatch.setattr(dm, "SCHEMA_PATH", path)
    cap = _capability()
    assert dm.validate_capability(cap) == []
    _obj(schema["$defs"])["capability"] = {"const": {"synthetic-version": "changed"}}
    path.write_text(json.dumps(schema), encoding="utf-8")
    assert dm.validate_capability(cap)


@pytest.mark.parametrize(
    "wire",
    [
        '{"a":1,"a":2}',
        '{"p":NaN}',
        '{"p":Infinity}',
        '{"p":-Infinity}',
        '{"p":1e999}',
    ],
)
def test_c01_to_c03_strict_json_rejects_duplicates_and_non_finite(wire: str) -> None:
    with pytest.raises(ValueError, match=r"duplicate|non-finite"):
        dm.strict_decode(wire)


@pytest.mark.parametrize("invalid", [-0.01, 1.01, True, "0.2", float("inf")])
def test_c01_to_c03_noul_probabilities_are_finite_numeric(invalid: object) -> None:
    req, res, cap, ctx = _sample()
    _payload(res)["p_yes"] = invalid
    assert _validate(req, res, cap, ctx)


@pytest.mark.parametrize(
    ("variant", "expected"),
    [
        ("mass", "choice.exclusive_mass"),
        ("missing", "choice.candidate_set"),
        ("invented", "choice.candidate_set"),
        ("multi_selected", "choice.exclusive_selection"),
        ("candidate_hash", "choice.candidate_hash"),
        ("ontology", "choice.ontology_release"),
    ],
)
def test_c04_to_c08_exclusive_choice_and_candidate_provenance(variant: str, expected: str) -> None:
    req, res, cap, ctx = _sample()
    ctx = _choice(req, res, ctx)
    output = _payload(res)
    question = _question(req)
    probs = _obj(output["probabilities"])
    if variant == "mass":
        probs["alpha"] = 0.7
    elif variant == "missing":
        probs.pop("beta")
    elif variant == "invented":
        _array(output["selected_ids"]).append("outside-supplied-candidates")
    elif variant == "multi_selected":
        _array(output["selected_ids"]).append("beta")
    elif variant == "candidate_hash":
        _obj(_array(question["candidates"])[0])["description"] = "mutated"
    else:
        question["ontology_release_hash"] = _hash_bytes(b"different")
    assert any(expected in x for x in _validate(req, res, cap, ctx))


def test_c06_multilabel_choice_keeps_independent_non_normalized_probabilities() -> None:
    req, res, cap, ctx = _sample()
    ctx = _choice(req, res, ctx, multiple=True)
    output = _payload(res)
    _obj(output["probabilities"]).update({"alpha": 0.9, "beta": 0.9})
    output["selected_ids"] = ["alpha", "beta"]
    assert _validate(req, res, cap, ctx) == []
    assert output["probabilities"] == {"alpha": 0.9, "beta": 0.9}


def test_c09_to_c10_score_preserves_provider_semantics_and_rubric_order() -> None:
    req, res, cap, ctx = _sample()
    ctx = _score(req, res, ctx)
    output = _payload(res)
    assert dm.severe_tail_probability(output, _question(req)) == pytest.approx(0.3)
    assert _validate(req, res, cap, ctx) == []
    output["native_semantics"] = "weighted_position"
    output["native_summary"] = 0.7
    assert _validate(req, res, cap, ctx) == []
    _array(_question(req)["ordered_levels"]).reverse()
    assert any("score.level_order" in e for e in _validate(req, res, cap, ctx))


@pytest.mark.parametrize("found", [0.499999, 0.5, 0.500001])
def test_c11_to_c13_found_boundary_is_inclusive_at_half(found: float) -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx)
    payload = _payload(res)
    payload["found"] = found
    if found < 0.5:
        payload.update(
            {"value": None, "unit": None, "source_anchor_id": None, "missing_reason": "not_found"}
        )
    assert _validate(req, res, cap, ctx) == []


def test_c13_conflicting_non_null_below_found_boundary_rejects() -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx)
    _payload(res)["found"] = 0.499999
    assert _validate(req, res, cap, ctx)


@pytest.mark.parametrize(
    ("variant", "error"),
    [
        ("span", "source.mismatched_text"),
        ("cross-case", "source.cross_case_or_view"),
        ("stale", "source.stale_bytes_hash"),
        ("cutoff", "source.unpermitted_anchor"),
    ],
)
def test_c14_to_c16_exact_utf8_source_anchors(variant: str, error: str) -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx)
    if variant == "span":
        ctx = _replace_anchor(ctx, target="date")
    elif variant == "cross-case":
        ctx = _replace_anchor(ctx, case_id="case-2")
    elif variant == "cutoff":
        ctx = _replace_anchor(ctx, permitted=False)
    else:
        bad = replace(ctx.anchors["anchor-1"], source_hash=_hash_bytes(b"stale"))
        ctx = replace(ctx, anchors={"anchor-1": bad})
    assert any(error in e for e in _validate(req, res, cap, ctx))


def test_c17_to_c19_dates_require_calendar_precision_and_original_source() -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx, "date")
    ctx = _replace_anchor(ctx, target="2026-11-17")
    assert _validate(req, res, cap, ctx) == []
    _payload(res)["value"] = "2026-02-30"
    assert _validate(req, res, cap, ctx)
    _payload(res).update(
        {"value": None, "source_anchor_id": None, "missing_reason": "ambiguous_missing_year"}
    )
    assert _validate(req, res, cap, ctx) == []
    _question(req)["precision"] = "unknown"
    _payload(res).update(
        {"value": "2026-11-17", "source_anchor_id": "anchor-1", "missing_reason": None}
    )
    assert any("date.unadmitted_precision" in e for e in _validate(req, res, cap, ctx))


def test_c19_numbers_never_guess_or_convert_units() -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx, "number")
    ctx = _replace_anchor(ctx, target="5", unit="mg")
    assert _validate(req, res, cap, ctx) == []
    _payload(res)["unit"] = "mmol"
    assert any("number.unit_not_allowed" in e for e in _validate(req, res, cap, ctx))


@pytest.mark.parametrize(
    ("variant", "error"),
    [
        ("inverted", "region.inverted"),
        ("page", "region.media_transform"),
        ("transform", "region.media_transform"),
        ("media", "region.media_transform"),
        ("count", "region.count_limit"),
    ],
)
def test_c20_to_c21_boxes_reject_bad_geometry_and_provenance(variant: str, error: str) -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx, "boxes")
    ctx = _replace_anchor(ctx, media=True)
    assert _validate(req, res, cap, ctx) == []
    payload = _payload(res)
    if variant == "inverted":
        _obj(_array(payload["value"])[0])["right"] = 0.0
    elif variant == "page":
        payload["page_index"] = 1
    elif variant == "transform":
        payload["transform_hash"] = _hash_bytes(b"wrong")
    elif variant == "media":
        payload["media_anchor_id"] = "image-other"
    else:
        payload["value"] = [
            {"left": float(i) / 10, "top": 0.0, "right": float(i + 1) / 10, "bottom": 0.5}
            for i in range(3)
        ]
    assert any(error in e for e in _validate(req, res, cap, ctx))


@pytest.mark.parametrize("kind", ["box", "boxes"])
def test_media_request_uses_the_requested_source_anchor_media_identity(kind: str) -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx, kind)
    ctx = _replace_anchor(ctx, media=True)
    assert "image-1" not in ctx.anchors
    assert ctx.anchors["anchor-1"].media_anchor_id == "image-1"
    assert dm.validate_request(req, ctx, cap) == []
    assert dm.validate_result(res, req, ctx, cap) == []


@pytest.mark.parametrize(
    "violation", ["unpermitted", "unrequested", "cross-case", "cross-view", "stale-bytes"]
)
def test_media_metadata_cannot_bypass_source_anchor_admission(violation: str) -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx, "box")
    ctx = _replace_anchor(ctx, media=True)
    anchor = ctx.anchors["anchor-1"]
    if violation == "unpermitted":
        ctx = replace(ctx, anchors={"anchor-1": replace(anchor, permitted=False)})
    elif violation == "unrequested":
        other = replace(anchor, anchor_id="anchor-other", media_anchor_id=None)
        ctx = replace(ctx, anchors={"anchor-1": anchor, "anchor-other": other})
        req["source_anchor_ids"] = ["anchor-other"]
    elif violation == "cross-case":
        ctx = replace(ctx, anchors={"anchor-1": replace(anchor, case_id="case-other")})
    elif violation == "cross-view":
        ctx = replace(ctx, anchors={"anchor-1": replace(anchor, view_id="view-other")})
    else:
        ctx = replace(ctx, anchors={"anchor-1": replace(anchor, raw_bytes=b"changed-source")})
    assert "source.unpermitted_media" in dm.validate_request(req, ctx, cap)
    assert dm.validate_result(res, req, ctx, cap)


@pytest.mark.parametrize("field", ["media_anchor_id", "transform_hash", "page_index"])
def test_media_question_cannot_substitute_trusted_media_coordinates(field: str) -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx, "box")
    ctx = _replace_anchor(ctx, media=True)
    replacement: object = {
        "media_anchor_id": "anchor-1",
        "transform_hash": _hash_bytes(b"untrusted-transform"),
        "page_index": 1,
    }[field]
    _question(req)[field] = replacement
    _payload(res)[field] = replacement
    assert "source.unpermitted_media" in dm.validate_request(req, ctx, cap)


def test_c22_to_c24_timeout_cancel_unavailable_and_missing_calibration_abstain() -> None:
    for status in ("timeout", "cancelled", "unavailable"):
        req, res, cap, ctx = _sample()
        res["status"] = status
        _answer(res).update({"status": status, "output": None})
        _obj(res["policy"])["disposition"] = "abstain"
        assert _validate(req, res, cap, ctx) == []
    req, res, cap, ctx = _sample()
    ctx = replace(ctx, calibration_required=True, calibrator_hash=_hash_bytes(b"fitted-calibrator"))
    _obj(res["policy"])["disposition"] = "abstain"
    assert _validate(req, res, cap, ctx) == []


def test_c25_to_c27_undeclared_capability_and_remote_code_never_become_supported() -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx, "text")
    cap["supported"] = [{"kind": "noul", "modality": "text", "multiple": False}]
    req["capability_receipt_hash"] = fingerprint(cap)
    res["capability_receipt_hash"] = req["capability_receipt_hash"]
    assert any(
        "capability.unsupported_primitive" in e
        for e in _validate(req, res, cap, ctx, request_only=True)
    )
    _obj(cap["privacy"])["remote_code"] = True
    assert dm.validate_capability(cap)
    assert dm.runtime_route_eligible(cap, {"models": []}) is False


@pytest.mark.parametrize(
    ("variant", "disposition"),
    [
        ("hard-review", "escalate"),
        ("source-conflict", "escalate"),
        ("privacy", "abstain"),
        ("authority", "abstain"),
    ],
)
def test_c28_to_c33_deterministic_hard_vetoes_ignore_high_model_confidence(
    variant: str, disposition: str
) -> None:
    req, res, cap, ctx = _sample()
    _payload(res)["p_yes"] = 0.0001
    if variant == "hard-review":
        ctx = replace(ctx, hard_review=True)
    elif variant == "source-conflict":
        ctx = replace(ctx, source_conflict=True)
    elif variant == "privacy":
        ctx = replace(ctx, privacy_veto=True)
    else:
        ctx = replace(ctx, authority_veto=True)
    _obj(res["policy"])["disposition"] = disposition
    if variant in {"privacy", "authority"}:
        assert any("authority.hard_veto" in e for e in _validate(req, res, cap, ctx))
    else:
        assert _validate(req, res, cap, ctx) == []
    _obj(res["policy"])["disposition"] = "continue_bounded_step"
    issues = _validate(req, res, cap, ctx)
    if variant in {"privacy", "authority"}:
        assert any("authority.hard_veto" in e for e in issues)
    else:
        assert any("policy.disposition_override" in e for e in issues)


def test_c31_untrusted_text_cannot_override_instruction_or_add_tools() -> None:
    req, res, cap, ctx = _sample()
    _question(req)["instruction_hash"] = _hash_bytes(b"injected instruction")
    assert any(
        "question.untrusted_instruction" in e
        for e in _validate(req, res, cap, ctx, request_only=True)
    )
    req, res, cap, ctx = _sample()
    req["tool_recipient"] = "external-webhook"
    assert _validate(req, res, cap, ctx, request_only=True)


def test_c34_to_c36_lineage_deduplication_hash_and_view_changes_fail_closed() -> None:
    req, _res, cap, ctx = _sample()
    _array(req["source_anchor_ids"]).append("anchor-1")
    assert dm.validate_request(req, ctx, cap)
    req, _res, cap, ctx = _sample()
    old = dm.idempotency_identity(req)
    req["view_hash"] = _hash_bytes(b"changed-view")
    assert dm.idempotency_identity(req) != old
    assert any("identity.view_hash" in e for e in dm.validate_request(req, ctx, cap))


def test_c37_to_c39_runtime_and_rubric_drift_invalidates_identity() -> None:
    req, res, cap, ctx = _sample()
    cap["precision"] = "int8"
    assert any("identity.capability_receipt_hash" in e for e in dm.validate_request(req, ctx, cap))
    req, res, cap, ctx = _sample()
    ctx = _score(req, res, ctx)
    old = dm.idempotency_identity(req)
    _question(req)["rubric_hash"] = _hash_bytes(b"changed-rubric")
    assert dm.idempotency_identity(req) != old
    assert dm.runtime_route_eligible(cap, {"models": []}) is False


def test_c40_to_c42_score_cannot_sign_approval_render_or_complete_action() -> None:
    req, res, cap, ctx = _sample()
    _obj(res["policy"])["disposition"] = "approved"
    assert _validate(req, res, cap, ctx)
    req, res, cap, ctx = _sample()
    res["action_completed"] = True
    assert _validate(req, res, cap, ctx)
    req, res, cap, ctx = _sample()
    res["domain_validated"] = True
    assert _validate(req, res, cap, ctx)


@pytest.mark.parametrize(
    "state",
    [
        "candidate",
        "contract_tested",
        "measured_research",
        "task_qualified",
        "unavailable",
        "withdrawn",
    ],
)
def test_registry_mapping_is_descriptive_and_never_promotes(state: str) -> None:
    expected = dm.registry_compatibility(state)
    assert expected in {"interface_contract", "experimental", "unavailable"}
    assert dm.runtime_route_eligible(_capability(), {"models": []}) is False


@given(p=st.floats(allow_nan=False, allow_infinity=False, width=64))
def test_property_noul_probability_is_finite_bounded_without_coercion(p: float) -> None:
    req, res, cap, ctx = _sample()
    _payload(res)["p_yes"] = p
    errors = dm.validate_result(res, req, ctx, cap)
    assert (not errors) == (0 <= p <= 1)


@given(
    left=st.floats(min_value=0, max_value=1, allow_nan=False),
    right=st.floats(min_value=0, max_value=1, allow_nan=False),
)
def test_property_regions_require_strict_nonzero_width(left: float, right: float) -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx, "box")
    ctx = _replace_anchor(ctx, media=True)
    box = _obj(_payload(res)["value"])
    box["left"] = left
    box["right"] = right
    errors = dm.validate_result(res, req, ctx, cap)
    assert (not errors) == (left < right)


def test_wire_parser_bounds_and_no_untrusted_scalar() -> None:
    with pytest.raises(ValueError, match="size"):
        dm.strict_decode(b"x" * (dm.MAX_WIRE_BYTES + 1))
    with pytest.raises(ValueError, match="object"):
        dm.strict_decode("[]")
    assert dm.strict_decode('{"safe":"synthetic"}') == {"safe": "synthetic"}


def test_trusted_task_controls_prevent_unsigned_candidate_rubric_or_field_substitution() -> None:
    req, res, cap, ctx = _sample()
    ctx = _choice(req, res, ctx)
    assert dm.validate_request(req, replace(ctx, trusted_candidate_sets={}), cap)
    req, res, cap, ctx = _sample()
    ctx = _score(req, res, ctx)
    assert any(
        "score.untrusted_rubric" in error
        for error in dm.validate_request(req, replace(ctx, trusted_rubrics={}), cap)
    )
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx)
    assert any(
        "field.untrusted_definition" in error
        for error in dm.validate_request(req, replace(ctx, trusted_fields=frozenset()), cap)
    )


def test_number_candidate_must_match_source_bytes_not_only_unit() -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx, "number")
    ctx = _replace_anchor(ctx, target="5", unit="mg")
    assert _validate(req, res, cap, ctx) == []
    _payload(res)["value"] = 6
    assert any("source.mismatched_text" in error for error in _validate(req, res, cap, ctx))


@pytest.mark.parametrize("wire", [b"{", b"\xff"])
def test_wire_parser_rejects_invalid_encoding_or_syntax(wire: bytes) -> None:
    with pytest.raises(ValueError, match="invalid JSON encoding or syntax"):
        dm.strict_decode(wire)


def test_wire_parser_inspects_numbers_in_nested_arrays() -> None:
    assert dm.strict_decode('{"values":[1,2.5]}') == {"values": [1, 2.5]}
    with pytest.raises(ValueError, match="non-finite JSON number"):
        dm.strict_decode('{"values":[1e999]}')


@pytest.mark.parametrize(
    ("violation", "diagnostic"),
    [
        ("view-bytes", "identity.trusted_view_bytes"),
        ("compartment", "authority.compartment_id"),
        ("capability-scope", "authority.capability_scope"),
        ("question-set", "question.identity_set"),
        ("question-kind", "question.registered_kind"),
        ("timeout", "capability.timeout_limit"),
        ("deadline", "operation.deadline_expired"),
    ],
)
def test_request_cannot_overwrite_broker_identity_or_resource_limits(
    violation: str, diagnostic: str
) -> None:
    req, _res, cap, ctx = _sample()
    assert dm.validate_request(req, ctx, cap) == []
    if violation == "view-bytes":
        ctx = replace(ctx, view_bytes=b"different synthetic view")
    elif violation == "compartment":
        req["compartment_id"] = "different-fixture-compartment"
    elif violation == "capability-scope":
        _obj(cap["privacy"])["allowed_data_classes"] = ["public"]
        req["capability_receipt_hash"] = fingerprint(cap)
    elif violation == "question-set":
        ctx = replace(ctx, questions={})
    elif violation == "question-kind":
        ctx = replace(ctx, questions={"q-severe": "choice"})
    elif violation == "timeout":
        _obj(cap["limits"])["timeout_seconds"] = 10
        req["capability_receipt_hash"] = fingerprint(cap)
    else:
        deadline = _obj(req["operation"])["deadline_monotonic_ns"]
        assert isinstance(deadline, int)
        ctx = replace(ctx, now_monotonic_ns=deadline)
    assert diagnostic in dm.validate_request(req, ctx, cap)


def test_request_cannot_exceed_the_admitted_question_count() -> None:
    req, _res, cap, ctx = _sample()
    second = {**_question(req), "question_id": "q-second"}
    req["questions"] = [_question(req), second]
    ctx = replace(ctx, questions={"q-severe": "noul", "q-second": "noul"})
    _obj(cap["limits"])["max_questions"] = 1
    req["capability_receipt_hash"] = fingerprint(cap)
    assert "capability.question_limit" in dm.validate_request(req, ctx, cap)


@pytest.mark.parametrize("boundary", ["byte-bounds", "partial-utf8"])
def test_text_extraction_requires_a_complete_utf8_span(boundary: str) -> None:
    req, res, cap, ctx = _sample()
    ctx = _typed(req, res, ctx)
    anchor = ctx.anchors["anchor-1"]
    assert dm.validate_result(res, req, ctx, cap) == []
    if boundary == "byte-bounds":
        anchor = replace(anchor, end_byte=len(anchor.raw_bytes) + 1)
        diagnostic = "source.byte_span_bounds"
    else:
        anchor = replace(anchor, end_byte=anchor.start_byte + 1)
        diagnostic = "source.partial_utf8"
    ctx = replace(ctx, anchors={"anchor-1": anchor})
    assert diagnostic in dm.validate_result(res, req, ctx, cap)


@pytest.mark.parametrize(
    ("violation", "diagnostic"),
    [
        ("request-identity", "result.identity.request_id"),
        ("unknown-question", "result.answer_set"),
        ("answer-kind", "result.answer_kind"),
        ("partial-success", "result.partial_success"),
        ("false-failure", "result.false_failure"),
        ("policy-identity", "policy.identity"),
    ],
)
def test_result_cannot_substitute_request_answers_status_or_policy(
    violation: str, diagnostic: str
) -> None:
    req, res, cap, ctx = _sample()
    assert dm.validate_result(res, req, ctx, cap) == []
    if violation == "request-identity":
        res["request_id"] = "request-other"
    elif violation == "unknown-question":
        _answer(res)["question_id"] = "q-absent"
    elif violation == "answer-kind":
        _answer(res)["kind"] = "choice"
    elif violation == "partial-success":
        _answer(res).update({"status": "timeout", "output": None})
    elif violation == "false-failure":
        res["status"] = "timeout"
    else:
        _obj(res["policy"])["policy_hash"] = _hash_bytes(b"untrusted-policy")
    assert diagnostic in dm.validate_result(res, req, ctx, cap)


@pytest.mark.parametrize("kind", ["noul", "choice", "score"])
def test_calibration_requires_the_exact_trusted_probability_labels(kind: str) -> None:
    req, res, cap, ctx = _sample()
    expected: dict[str, float]
    if kind == "choice":
        ctx = _choice(req, res, ctx)
        expected = {"alpha": 0.6, "beta": 0.4}
    elif kind == "score":
        ctx = _score(req, res, ctx)
        expected = {"high": 0.3, "low": 0.7}
    else:
        expected = {"yes": 0.25}
    calibrator = _hash_bytes(b"trusted-synthetic-calibrator")
    ctx = replace(ctx, calibration_required=True, calibrator_hash=calibrator)
    calibration = _obj(_answer(res)["calibration"])
    calibration.update({"calibrator_hash": calibrator, "calibrated_probabilities": expected})
    assert dm.validate_result(res, req, ctx, cap) == []
    calibration["calibrated_probabilities"] = {"unrequested-class": 0.5}
    diagnostic = "calibration.noul_keys" if kind == "noul" else "calibration.class_keys"
    assert diagnostic in dm.validate_result(res, req, ctx, cap)


@pytest.mark.parametrize("violation", ["missing-hash", "missing-probabilities", "stale-hash"])
def test_calibration_cannot_be_partial_or_inherited_from_another_calibrator(violation: str) -> None:
    req, res, cap, ctx = _sample()
    calibrator = _hash_bytes(b"trusted-synthetic-calibrator")
    ctx = replace(ctx, calibrator_hash=calibrator)
    calibration = _obj(_answer(res)["calibration"])
    calibration.update({"calibrator_hash": calibrator, "calibrated_probabilities": {"yes": 0.25}})
    assert dm.validate_result(res, req, ctx, cap) == []
    if violation == "missing-hash":
        calibration["calibrator_hash"] = None
    elif violation == "missing-probabilities":
        calibration["calibrated_probabilities"] = None
    else:
        calibration["calibrator_hash"] = _hash_bytes(b"other-calibrator")
    diagnostic = (
        "calibration.stale_binding" if violation == "stale-hash" else "calibration.partial_binding"
    )
    assert diagnostic in dm.validate_result(res, req, ctx, cap)


def test_required_calibration_without_a_trusted_calibrator_must_abstain() -> None:
    req, res, cap, ctx = _sample()
    ctx = replace(ctx, calibration_required=True)
    assert ctx.calibrator_hash is None
    assert "policy.disposition_override" in dm.validate_result(res, req, ctx, cap)
    _obj(res["policy"])["disposition"] = "abstain"
    assert dm.validate_result(res, req, ctx, cap) == []


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        ({"privacy_veto": True, "eligible_continue": True}, "abstain"),
        ({"authority_veto": True, "hard_review": True}, "abstain"),
        ({"all_required_valid": False}, "abstain"),
        ({"calibrated": False}, "abstain"),
        ({"uncertain": True}, "abstain"),
        ({"source_conflict": True}, "escalate"),
        ({"eligible_continue": True}, "continue_bounded_step"),
        ({}, "candidate_for_review"),
    ],
)
def test_policy_vetoes_and_missing_evidence_cannot_be_overridden(
    flags: dict[str, bool], expected: str
) -> None:
    assert dm.gate_disposition(**flags) == expected


def test_idempotency_does_not_identify_a_malformed_request() -> None:
    with pytest.raises(ValueError, match="invalid request for idempotency binding"):
        dm.idempotency_identity({"request_id": "incomplete"})


@pytest.mark.parametrize(
    ("output", "question", "diagnostic"),
    [
        (None, {}, "score output and question are required"),
        ({"kind": "noul"}, {}, "score output and question are required"),
        ({"kind": "score"}, {"severe_level_ids": []}, "incomplete score probability binding"),
        (
            {"kind": "score", "probabilities": {"high": 0.3}},
            {"severe_level_ids": ["unknown"]},
            "unknown severe level",
        ),
    ],
)
def test_severe_tail_rejects_incomplete_or_unknown_bindings(
    output: object, question: object, diagnostic: str
) -> None:
    with pytest.raises(ValueError, match=diagnostic):
        dm.severe_tail_probability(output, question)


@pytest.mark.parametrize("probability", [True, -0.1, 1.1, float("nan"), 10**400])
def test_severe_tail_rejects_nonprobabilities_without_coercion(probability: object) -> None:
    with pytest.raises(ValueError, match="invalid severe probability"):
        dm.severe_tail_probability(
            {"kind": "score", "probabilities": {"high": probability}},
            {"severe_level_ids": ["high"]},
        )


@pytest.mark.parametrize("envelope", ["request", "result", "capability"])
def test_review_schema_diagnostics_do_not_echo_instance_values_or_keys(envelope: str) -> None:
    req, res, cap, ctx = _sample()
    marker = "SYNTHETIC_DM02_REVIEW_CANARY"
    if envelope == "request":
        _question(req)["kind"] = marker
        errors = dm.validate_request(req, ctx, cap)
    elif envelope == "result":
        _payload(res)[marker] = marker
        errors = dm.validate_result(res, req, ctx, cap)
    else:
        cap[marker] = marker
        errors = dm.validate_capability(cap)
    assert errors
    assert all(marker not in error for error in errors)
    assert any(error.startswith(f"{envelope}.schema:") for error in errors)


@pytest.mark.parametrize("kind", ["choice", "score", "boxes"])
def test_review_schema_valid_integral_numbers_do_not_crash(kind: str) -> None:
    req, res, cap, ctx = _sample()
    limits = _obj(cap["limits"])
    limits.update({"max_questions": 8.0, "max_candidates": 8.0, "max_regions": 4.0})
    if kind == "choice":
        ctx = _choice(req, res, ctx)
    elif kind == "score":
        ctx = _score(req, res, ctx)
        question = _question(req)
        for level in _array(question["ordered_levels"]):
            row = _obj(level)
            severity = row["severity_order"]
            assert isinstance(severity, int)
            row["severity_order"] = float(severity)
        trusted_hash = fingerprint(
            {key: question[key] for key in ("rubric_id", "ordered_levels", "severe_level_ids")}
        )
        question["rubric_hash"] = trusted_hash
        ctx = replace(ctx, trusted_rubrics={"synthetic-rubric": trusted_hash})
    else:
        ctx = _typed(req, res, ctx, "boxes")
        ctx = _replace_anchor(ctx, media=True)
        _question(req)["max_regions"] = 2.0
    req["capability_receipt_hash"] = fingerprint(cap)
    res["capability_receipt_hash"] = req["capability_receipt_hash"]
    _obj(req["operation"])["deadline_monotonic_ns"] = 100.0
    ctx = replace(ctx, now_monotonic_ns=99)
    assert dm.validate_capability(cap) == []
    assert dm.validate_request(req, ctx, cap) == []
    assert dm.validate_result(res, req, ctx, cap) == []
    assert "operation.deadline_expired" in dm.validate_request(
        req, replace(ctx, now_monotonic_ns=100), cap
    )


@pytest.mark.parametrize("field", ["severe_subset", "description", "severity_order"])
def test_review_rubric_definition_cannot_change_under_trusted_hash(field: str) -> None:
    req, res, cap, ctx = _sample()
    ctx = _score(req, res, ctx)
    assert dm.validate_request(req, ctx, cap) == []
    question = _question(req)
    if field == "severe_subset":
        question["severe_level_ids"] = ["low"]
    elif field == "description":
        _obj(_array(question["ordered_levels"])[0])["description"] = "Synthetic altered"
    else:
        _obj(_array(question["ordered_levels"])[1])["severity_order"] = 2
    assert "score.rubric_hash" in dm.validate_request(req, ctx, cap)
    assert "score.rubric_hash" in dm.validate_result(res, req, ctx, cap)


@pytest.mark.parametrize("kind", ["choice", "score", "multilabel"])
def test_review_calibrated_mass_preserves_exclusive_and_multilabel_semantics(kind: str) -> None:
    req, res, cap, ctx = _sample()
    if kind == "score":
        ctx = _score(req, res, ctx)
        labels = ("high", "low")
    else:
        ctx = _choice(req, res, ctx, multiple=kind == "multilabel")
        labels = ("alpha", "beta")
    calibrator = _hash_bytes(b"synthetic-review-calibrator")
    ctx = replace(ctx, calibration_required=True, calibrator_hash=calibrator)
    calibration = _obj(_answer(res)["calibration"])
    calibration.update(
        {
            "calibrator_hash": calibrator,
            "calibrated_probabilities": {labels[0]: 0.3, labels[1]: 0.7},
        }
    )
    assert dm.validate_result(res, req, ctx, cap) == []
    calibration["calibrated_probabilities"] = {labels[0]: 0.9, labels[1]: 0.9}
    errors = dm.validate_result(res, req, ctx, cap)
    if kind == "multilabel":
        assert errors == []
    else:
        assert "calibration.exclusive_mass" in errors


def test_review_empty_exclusive_prediction_requires_explicit_abstention() -> None:
    req, res, cap, ctx = _sample()
    ctx = replace(_choice(req, res, ctx), eligible_continue=True)
    policy = _obj(res["policy"])
    policy["disposition"] = "continue_bounded_step"
    assert dm.validate_result(res, req, ctx, cap) == []
    _payload(res)["selected_ids"] = []
    assert "choice.exclusive_selection" in dm.validate_result(res, req, ctx, cap)
    _answer(res).update({"status": "abstained", "output": None})
    res["status"] = "abstained"
    policy["disposition"] = "abstain"
    assert dm.validate_result(res, req, ctx, cap) == []


def _explanation_context(
    context: dm.ContractContext,
    directory: Path,
    monkeypatch: pytest.MonkeyPatch,
    outputs: dict[str, bytes],
) -> tuple[dm.ContractContext, list[str]]:
    executable = directory / "synthetic-explanation-gate"
    executable.write_bytes(b"synthetic broker-selected identity")
    calls: list[str] = []

    def process(
        argv: list[str],
        *,
        capture_output: bool,
        check: bool,
        timeout: float,
        env: dict[str, str],
        stdin: int,
    ) -> subprocess.CompletedProcess[bytes]:
        assert argv[:2] == [str(executable), "rcagent-dm02-explain-v1"]
        assert len(argv) == 3
        assert len(argv[2]) == 8
        assert set(argv[2]) <= {"0", "1"}
        assert capture_output
        assert not check
        assert timeout == 2.0
        assert env == {}
        assert stdin == subprocess.DEVNULL
        calls.append(argv[2])
        return subprocess.CompletedProcess(argv, 0, outputs[argv[2]], b"")

    monkeypatch.setattr("tools.rust_decision_gate.subprocess.run", process)
    gate = RustGate(executable, sha256(executable.read_bytes()).hexdigest())
    return replace(context, rust_gate=gate), calls


def test_explanation_what_if_is_separate_bounded_and_read_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    req, res, cap, ctx = _sample()
    ctx = replace(ctx, source_conflict=True)
    _obj(res["policy"])["disposition"] = "escalate"
    ctx, calls = _explanation_context(
        ctx,
        tmp_path,
        monkeypatch,
        {
            "01001100": b"evidence-gate-explanation.v1\tescalate\tsource_conflict\n",
            "00001101": b"evidence-gate-explanation.v1\tcontinue_bounded_step\teligible_continue\n",
        },
    )
    original = deepcopy((req, res, cap))
    report = dm.explain_result(
        res,
        req,
        ctx,
        cap,
        hypothetical_changes={"eligible_continue": True, "source_conflict": False},
    )
    assert report["schema_version"] == "rcagent-dm02-explanation.v1"
    assert report["authorises_action"] is False
    assert report["hypothetical_applied"] is False
    assert report["validation_errors"] == []
    assert report["explanation_errors"] == []
    baseline = _obj(report["baseline"])
    hypothetical = _obj(report["hypothetical"])
    assert _obj(baseline["binding"]) == {
        "task_spec_hash": ctx.task_spec_hash,
        "view_hash": ctx.view_hash,
        "source_manifest_hash": ctx.source_manifest_hash,
        "policy_hash": ctx.policy_hash,
    }
    assert _obj(baseline["assessment"])["reasons"] == ["source_conflict"]
    assert _obj(hypothetical["assessment"])["disposition"] == "continue_bounded_step"
    assert hypothetical["changes"] == [
        {"field": "source_conflict", "before": True, "after": False},
        {"field": "eligible_continue", "before": False, "after": True},
    ]
    assert hypothetical["hypothetical"] is True
    assert calls == ["01001100", "00001101"]
    assert (req, res, cap) == original
    assert ctx.source_conflict
    assert not ctx.eligible_continue


def test_explanation_veto_reason_does_not_erase_other_conditions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    req, res, cap, ctx = _sample()
    ctx = replace(ctx, source_conflict=True)
    _obj(res["policy"])["disposition"] = "escalate"
    ctx, calls = _explanation_context(
        ctx,
        tmp_path,
        monkeypatch,
        {
            "01001100": b"evidence-gate-explanation.v1\tescalate\tsource_conflict\n",
            "01101100": b"evidence-gate-explanation.v1\tabstain\tprivacy_veto\n",
        },
    )
    report = dm.explain_result(res, req, ctx, cap, hypothetical_changes={"privacy_veto": True})
    hypothetical = _obj(report["hypothetical"])
    assert _obj(hypothetical["inputs"])["source_conflict"] is True
    assert _obj(hypothetical["assessment"])["reasons"] == ["privacy_veto"]
    assert _obj(hypothetical["assessment"])["reason_scope"] == "selected_precedence_tier"
    assert calls == ["01001100", "01101100"]


@pytest.mark.parametrize("veto", ["privacy_veto", "authority_veto"])
def test_explanation_actual_admission_veto_never_executes_or_runs_hypotheses(
    veto: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    req, res, cap, ctx = _sample()
    ctx = replace(ctx, privacy_veto=veto == "privacy_veto", authority_veto=veto == "authority_veto")
    ctx, calls = _explanation_context(ctx, tmp_path, monkeypatch, {})
    report = dm.explain_result(res, req, ctx, cap, hypothetical_changes={veto: False})
    assert "authority.hard_veto" in _array(report["validation_errors"])
    assert report["baseline"] is None
    assert report["hypothetical"] is None
    assert calls == []


def test_explanation_preserves_unavailable_answer_as_invalid_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    req, res, cap, ctx = _sample()
    _answer(res).update({"status": "abstained", "output": None})
    res["status"] = "abstained"
    _obj(res["policy"])["disposition"] = "abstain"
    ctx, calls = _explanation_context(
        ctx,
        tmp_path,
        monkeypatch,
        {"00000100": b"evidence-gate-explanation.v1\tabstain\trequired_evidence_invalid\n"},
    )
    report = dm.explain_result(res, req, ctx, cap)
    baseline = _obj(report["baseline"])
    assert report["validation_errors"] == []
    assert _obj(baseline["inputs"])["all_required_valid"] is False
    assert _obj(baseline["assessment"])["reasons"] == ["required_evidence_invalid"]
    assert calls == ["00000100"]


@pytest.mark.parametrize(
    "changes",
    [
        [],
        {"unknown": True},
        {"privacy_veto": 0},
        {"uncertain": None},
        {str(i): False for i in range(9)},
    ],
)
def test_explanation_rejects_unbounded_or_non_boolean_hypotheses_before_execution(
    changes: object, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    req, res, cap, ctx = _sample()
    ctx, calls = _explanation_context(ctx, tmp_path, monkeypatch, {})
    report = dm.explain_result(res, req, ctx, cap, hypothetical_changes=changes)
    assert report["explanation_errors"] == ["policy.hypothetical_input"]
    assert report["baseline"] is None
    assert report["hypothetical"] is None
    assert calls == []


def test_explanation_missing_gate_is_explicit_without_changing_default_validation() -> None:
    req, res, cap, ctx = _sample()
    assert dm.validate_result(res, req, ctx, cap) == []
    report = dm.explain_result(res, req, ctx, cap)
    assert report["explanation_errors"] == ["policy.rust_gate_required"]
    assert report["baseline"] is None


def test_explanation_invalid_binding_never_executes_or_echoes_provider_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    req, _, cap, ctx = _sample()
    ctx, calls = _explanation_context(ctx, tmp_path, monkeypatch, {})
    report = dm.explain_result({"SYNTHETIC_PRIVATE_CANARY": "private"}, req, ctx, cap)
    assert report["validation_errors"]
    assert report["baseline"] is None
    assert calls == []
    assert "SYNTHETIC_PRIVATE_CANARY" not in str(report)


def test_explanation_noop_reuses_assessment_without_mutable_aliases(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    req, res, cap, ctx = _sample()
    ctx, calls = _explanation_context(
        ctx,
        tmp_path,
        monkeypatch,
        {"00001100": b"evidence-gate-explanation.v1\tcandidate_for_review\treview_candidate\n"},
    )
    report = dm.explain_result(res, req, ctx, cap, hypothetical_changes={})
    baseline = _obj(report["baseline"])
    hypothetical = _obj(report["hypothetical"])
    assert calls == ["00001100"]
    assert hypothetical["changes"] == []
    _array(_obj(hypothetical["assessment"])["reasons"]).append("synthetic mutation")
    assert _obj(baseline["assessment"])["reasons"] == ["review_candidate"]


def test_explanation_hypothetical_disagreement_does_not_replace_baseline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    req, res, cap, ctx = _sample()
    ctx, calls = _explanation_context(
        ctx,
        tmp_path,
        monkeypatch,
        {
            "00001100": b"evidence-gate-explanation.v1\tcandidate_for_review\treview_candidate\n",
            "00001101": b"evidence-gate-explanation.v1\tabstain\tuncertain\n",
        },
    )
    report = dm.explain_result(res, req, ctx, cap, hypothetical_changes={"eligible_continue": True})
    assert report["explanation_errors"] == ["hypothetical.policy.rust_gate_disagreement"]
    assert _obj(_obj(report["baseline"])["assessment"])["disposition"] == "candidate_for_review"
    assert report["hypothetical"] is None
    assert calls == ["00001100", "00001101"]


def test_explanation_native_failure_does_not_acquire_a_python_explanation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    req, res, cap, ctx = _sample()
    ctx, calls = _explanation_context(ctx, tmp_path, monkeypatch, {"00001100": b"garbage\n"})
    report = dm.explain_result(res, req, ctx, cap, hypothetical_changes={"eligible_continue": True})
    assert report["explanation_errors"] == ["policy.rust_gate_output"]
    assert report["baseline"] is None
    assert report["hypothetical"] is None
    assert calls == ["00001100"]


# Public aliases share the existing authored fixture definitions with the
# advisory composition tests and native caller smoke without copying them.
sample_decision = _sample
choice_decision = _choice
decision_payload = _payload
score_decision = _score
typed_decision = _typed
