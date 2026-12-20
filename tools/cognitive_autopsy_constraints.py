"""A five-answer decoding policy for the visible, single-query D3 fixture.

The language depends only on a query ID. Every temporal order remains available;
this module neither solves the temporal problem nor repairs a model response.
The dated worker uses native Transformers masking and retains its finite-score
checks. Replaying those source-bound receipts is not independent attestation.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite

from tools.cognitive_autopsy_comparison import ORDERS
from tools.cognitive_autopsy_generation import (
    EOS_IDS,
    MAX_INPUT_TOKENS,
    MAX_NEW_TOKENS,
    PAD_ID,
    validate_prepared_generation,
)
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, is_object

LOGITS_PROCESSOR_SHA256 = "5f8cbea6219b5be32994a1cedd96aba8a8f341b4d2df14a2df05fc48d3b89f5d"
NATIVE_PROCESSOR = "transformers.generation.logits_process.PrefixConstrainedLogitsProcessor"
NATIVE_GENERATE = "transformers.generation.utils.GenerationMixin.generate"
POLICY_SCHEMA = "cognitive-autopsy-decoding-policy-1.0"
CALL_SCHEMA = "cognitive-autopsy-decoding-call-1.0"
RECEIPT_SCHEMA = "cognitive-autopsy-decoding-receipt-1.0"
ERROR = "invalid or unbound cognitive autopsy decoding"


@dataclass(frozen=True)
class AnswerPath:
    order: str
    text: str
    token_ids: tuple[int, ...]


@dataclass(frozen=True)
class DecodingCase:
    case_id: str
    query_id: str
    view_fingerprint: str
    harness_fingerprint: str
    messages_fingerprint: str
    input_ids: tuple[int, ...]
    answers: tuple[AnswerPath, ...]
    vocabulary_size: int
    generation_config_fingerprint: str
    policy_fingerprint: str


def _object(value: object, keys: set[str] | None = None) -> JsonObject:
    if not is_object(value) or type(value) is not dict or (keys is not None and set(value) != keys):
        raise ValueError(ERROR)
    return value


def _array(value: object, *, maximum: int, minimum: int = 0) -> list[object]:
    if not is_array(value) or type(value) is not list or not minimum <= len(value) <= maximum:
        raise ValueError(ERROR)
    return value


def _text(value: object) -> str:
    try:
        if type(value) is str and value and len(value.encode("utf-8")) <= 128:
            return value
    except UnicodeError:
        pass
    raise ValueError(ERROR)


def _digest(value: object) -> str:
    result = _text(value)
    if re.fullmatch(r"sha256:[0-9a-f]{64}", result) is None:
        raise ValueError(ERROR)
    return result


def _integer(value: object, *, lower: int = 0, upper: int = 2**31) -> int:
    if type(value) is not int or not lower <= value < upper:
        raise ValueError(ERROR)
    return value


def _tokens(value: object, vocabulary_size: int, *, maximum: int, minimum: int = 0) -> list[int]:
    return [
        _integer(item, upper=vocabulary_size)
        for item in _array(value, maximum=maximum, minimum=minimum)
    ]


def canonical_answers(query_id: object) -> list[JsonObject]:
    """Return all five complete answers using only the supplied query ID."""
    identity = _text(query_id)
    return [
        {
            "order": order,
            "text": json.dumps(
                {"answers": [{"query_id": identity, "order": order}]},
                ensure_ascii=False,
                allow_nan=False,
                separators=(",", ":"),
            ),
        }
        for order in ORDERS
    ]


def _config(value: object) -> JsonObject:
    config = _object(value)
    specified: JsonObject = {
        "disable_compile": True,
        "do_sample": False,
        "eos_token_id": list(EOS_IDS),
        "max_new_tokens": MAX_NEW_TOKENS,
        "num_beams": 1,
        "num_return_sequences": 1,
        "pad_token_id": PAD_ID,
        "transformers_version": "5.23.0",
        "use_cache": True,
    }
    if (
        not set(specified) <= set(config)
        or fingerprint({key: config[key] for key in specified}) != fingerprint(specified)
        or any(item is not None for key, item in config.items() if key not in specified)
    ):
        raise ValueError(ERROR)
    return config


def _prepared(
    inputs: object, messages: object, settings: object
) -> tuple[list[JsonObject], list[JsonObject]]:
    validate_prepared_generation(inputs, messages, settings)
    views = [_object(row) for row in _array(_object(inputs)["test_views"], maximum=32, minimum=1)]
    prompts = [_object(row) for row in _array(_object(messages)["cases"], maximum=32, minimum=1)]
    return views, prompts


def build_policy(
    inputs: object,
    messages: object,
    settings: object,
    *,
    encode: Callable[[str], object],
    decode: Callable[[list[int]], object],
    special_token_ids: object,
    vocabulary_size: object,
    generation_config: object,
) -> JsonObject:
    """Freeze exact canonical token paths after caller-admitted tokenization.

    ``vocabulary_size`` is the model's logits vocabulary, including reserved
    positions, not the tokenizer's smaller base vocabulary. Callers freeze the
    tokenizer/model/source artifacts separately. No model call is made here.
    """
    views, prompts = _prepared(inputs, messages, settings)
    size = _integer(vocabulary_size, lower=max(EOS_IDS) + 1)
    specials = _tokens(special_token_ids, size, maximum=1024, minimum=1)
    if len(set(specials)) != len(specials) or not set(EOS_IDS) <= set(specials):
        raise ValueError(ERROR)
    cases: list[JsonObject] = []
    for view, prompt in zip(views, prompts, strict=True):
        query = _object(_array(view["queries"], maximum=1, minimum=1)[0])
        answers = canonical_answers(query["id"])
        for answer in answers:
            text = answer["text"]
            if type(text) is not str:
                raise ValueError(ERROR)
            ids = _tokens(encode(text), size, maximum=MAX_NEW_TOKENS - 1, minimum=1)
            if decode(ids) != text:
                raise ValueError(ERROR)
            answer["token_ids"] = ids
        cases.append(
            {
                "case_id": view["case_id"],
                "query_id": query["id"],
                "view_fingerprint": view["view_fingerprint"],
                "harness_fingerprint": view["harness_fingerprint"],
                "messages_fingerprint": prompt["messages_fingerprint"],
                "input_token_ids_fingerprint": prompt["input_token_ids_fingerprint"],
                "answers": answers,
            }
        )
    policy: JsonObject = {
        "schema_version": POLICY_SCHEMA,
        "method": "five-canonical-answers/native-prefix-greedy",
        "inputs_fingerprint": fingerprint(inputs),
        "messages_fingerprint": fingerprint(messages),
        "settings_fingerprint": fingerprint(settings),
        "generation_config": _config(generation_config),
        "vocabulary_size": size,
        "special_token_ids": sorted(specials),
        "terminal_eos_ids": list(EOS_IDS),
        "maximum_new_tokens": MAX_NEW_TOKENS,
        "native_processor": NATIVE_PROCESSOR,
        "native_logits_process_sha256": LOGITS_PROCESSOR_SHA256,
        "cases": cases,
    }
    policy["policy_fingerprint"] = fingerprint(policy)
    validate_policy(policy, inputs, messages, settings)
    return policy


def validate_policy(
    value: object, inputs: object, messages: object, settings: object
) -> dict[str, DecodingCase]:
    """Validate the frozen language and bind each case, including duplicate prompts."""
    policy = _object(
        value,
        {
            "schema_version",
            "method",
            "inputs_fingerprint",
            "messages_fingerprint",
            "settings_fingerprint",
            "generation_config",
            "vocabulary_size",
            "special_token_ids",
            "terminal_eos_ids",
            "maximum_new_tokens",
            "native_processor",
            "native_logits_process_sha256",
            "cases",
            "policy_fingerprint",
        },
    )
    policy_fp = _digest(policy["policy_fingerprint"])
    if (
        policy_fp
        != fingerprint({key: item for key, item in policy.items() if key != "policy_fingerprint"})
        or policy["schema_version"] != POLICY_SCHEMA
        or policy["method"] != "five-canonical-answers/native-prefix-greedy"
        or policy["inputs_fingerprint"] != fingerprint(inputs)
        or policy["messages_fingerprint"] != fingerprint(messages)
        or policy["settings_fingerprint"] != fingerprint(settings)
        or policy["terminal_eos_ids"] != list(EOS_IDS)
        or type(policy["maximum_new_tokens"]) is not int
        or policy["maximum_new_tokens"] != MAX_NEW_TOKENS
        or policy["native_processor"] != NATIVE_PROCESSOR
        or policy["native_logits_process_sha256"] != LOGITS_PROCESSOR_SHA256
    ):
        raise ValueError(ERROR)
    views, prompts = _prepared(inputs, messages, settings)
    size = _integer(policy["vocabulary_size"], lower=max(EOS_IDS) + 1)
    specials = _tokens(policy["special_token_ids"], size, maximum=1024, minimum=1)
    if specials != sorted(set(specials)) or not set(EOS_IDS) <= set(specials):
        raise ValueError(ERROR)
    config_fp = fingerprint(_config(policy["generation_config"]))
    rows = _array(policy["cases"], maximum=len(views), minimum=len(views))
    result: dict[str, DecodingCase] = {}
    for raw, view, prompt in zip(rows, views, prompts, strict=True):
        row = _object(
            raw,
            {
                "case_id",
                "query_id",
                "view_fingerprint",
                "harness_fingerprint",
                "messages_fingerprint",
                "input_token_ids_fingerprint",
                "answers",
            },
        )
        query_id = _text(_object(_array(view["queries"], maximum=1, minimum=1)[0])["id"])
        for key in ("case_id", "view_fingerprint", "harness_fingerprint"):
            if row[key] != view[key]:
                raise ValueError(ERROR)
        if (
            row["query_id"] != query_id
            or row["messages_fingerprint"] != prompt["messages_fingerprint"]
            or row["input_token_ids_fingerprint"] != prompt["input_token_ids_fingerprint"]
        ):
            raise ValueError(ERROR)
        answers: list[AnswerPath] = []
        for raw_answer, canonical in zip(
            _array(row["answers"], maximum=len(ORDERS), minimum=len(ORDERS)),
            canonical_answers(query_id),
            strict=True,
        ):
            answer = _object(raw_answer, {"order", "text", "token_ids"})
            ids = _tokens(answer["token_ids"], size, maximum=MAX_NEW_TOKENS - 1, minimum=1)
            if (
                answer["order"] != canonical["order"]
                or answer["text"] != canonical["text"]
                or set(ids) & set(specials)
            ):
                raise ValueError(ERROR)
            order, text = answer["order"], answer["text"]
            if type(order) is not str or type(text) is not str:
                raise ValueError(ERROR)
            answers.append(AnswerPath(order, text, tuple(ids)))
        paths = [answer.token_ids for answer in answers]
        if any(
            left == right[: len(left)] or right == left[: len(right)]
            for index, left in enumerate(paths)
            for right in paths[index + 1 :]
        ):
            raise ValueError(ERROR)
        case_id = _text(row["case_id"])
        result[case_id] = DecodingCase(
            case_id,
            query_id,
            _digest(row["view_fingerprint"]),
            _digest(row["harness_fingerprint"]),
            _digest(row["messages_fingerprint"]),
            tuple(_tokens(prompt["input_token_ids"], size, maximum=MAX_INPUT_TOKENS, minimum=1)),
            tuple(answers),
            size,
            config_fp,
            policy_fp,
        )
    return result


def allowed_next(case: DecodingCase, generated_prefix: object) -> list[int]:
    """Return the exact bounded next-token set; reject dead or terminal prefixes."""
    prefix = tuple(_tokens(generated_prefix, case.vocabulary_size, maximum=MAX_NEW_TOKENS - 1))
    allowed: set[int] = set()
    for answer in case.answers:
        if answer.token_ids[: len(prefix)] == prefix:
            if len(prefix) == len(answer.token_ids):
                allowed.update(EOS_IDS)
            else:
                allowed.add(answer.token_ids[len(prefix)])
    if not allowed:
        raise ValueError(ERROR)
    return sorted(allowed)


def call_binding(
    *,
    arm: str,
    policy_fingerprint: str,
    case: DecodingCase,
    generation_started: object,
    generation_config: object,
) -> JsonObject:
    """Bind a live public-generate call to the exact historical start event."""
    start = _object(
        generation_started,
        {
            "case_id",
            "view_fingerprint",
            "harness_fingerprint",
            "model_fingerprint",
            "messages_fingerprint",
            "input_tokens",
            "maximum_new_tokens",
        },
    )
    expected: JsonObject = {
        "case_id": case.case_id,
        "view_fingerprint": case.view_fingerprint,
        "harness_fingerprint": case.harness_fingerprint,
        "messages_fingerprint": case.messages_fingerprint,
        "model_fingerprint": _digest(start["model_fingerprint"]),
        "input_tokens": len(case.input_ids),
        "maximum_new_tokens": MAX_NEW_TOKENS,
    }
    if (
        arm not in ("free", "constrained")
        or policy_fingerprint != case.policy_fingerprint
        or fingerprint(start) != fingerprint(expected)
        or fingerprint(_config(generation_config)) != case.generation_config_fingerprint
    ):
        raise ValueError(ERROR)
    return {
        "schema_version": CALL_SCHEMA,
        **expected,
        "decoding_arm": arm,
        "policy_fingerprint": policy_fingerprint,
        "input_token_ids": list(case.input_ids),
        "input_token_ids_fingerprint": fingerprint(list(case.input_ids)),
        "generation_config_fingerprint": case.generation_config_fingerprint,
        "native_generate": NATIVE_GENERATE,
        "generate_keyword_names": ["attention_mask", "generation_config", "input_ids"],
        "injected_processor": NATIVE_PROCESSOR if arm == "constrained" else None,
        "native_generate_delegated": True,
    }


def replay_receipt(
    value: object,
    *,
    arm: str,
    policy_fingerprint: str,
    case: DecodingCase,
    generation_started: object,
    generation_config: object,
    generated_ids: object,
) -> None:
    """Replay binding, native-mask checks and greedy choices without running a model."""
    receipt = _object(
        value,
        {
            "schema_version",
            "call",
            "status",
            "steps",
            "generated_token_ids",
            "return_unmodified",
            "receipt_fingerprint",
        },
    )
    expected = call_binding(
        arm=arm,
        policy_fingerprint=policy_fingerprint,
        case=case,
        generation_started=generation_started,
        generation_config=generation_config,
    )
    tokens = _tokens(generated_ids, case.vocabulary_size, maximum=MAX_NEW_TOKENS, minimum=1)
    if (
        receipt["schema_version"] != RECEIPT_SCHEMA
        or fingerprint(receipt["call"]) != fingerprint(expected)
        or receipt["status"] != "returned"
        or receipt["return_unmodified"] is not True
        or _tokens(
            receipt["generated_token_ids"], case.vocabulary_size, maximum=MAX_NEW_TOKENS, minimum=1
        )
        != tokens
        or _digest(receipt["receipt_fingerprint"])
        != fingerprint({key: item for key, item in receipt.items() if key != "receipt_fingerprint"})
    ):
        raise ValueError(ERROR)
    steps = _array(receipt["steps"], maximum=MAX_NEW_TOKENS)
    if arm == "free":
        if steps:
            raise ValueError(ERROR)
        return
    if (
        len(steps) != len(tokens)
        or tokens[-1] not in EOS_IDS
        or tuple(tokens[:-1]) not in {answer.token_ids for answer in case.answers}
    ):
        raise ValueError(ERROR)
    for index, raw in enumerate(steps):
        step = _object(
            raw,
            {
                "prefix_token_ids",
                "allowed_token_ids",
                "allowed_scores",
                "global_incoming_scores_finite",
                "native_mask_verified",
            },
        )
        allowed = allowed_next(case, tokens[:index])
        scores: list[float] = []
        for score in _array(step["allowed_scores"], minimum=len(allowed), maximum=len(allowed)):
            if type(score) is not float or not isfinite(score):
                raise ValueError(ERROR)
            scores.append(score)
        if (
            _tokens(step["prefix_token_ids"], case.vocabulary_size, maximum=MAX_NEW_TOKENS - 1)
            != tokens[:index]
            or _tokens(step["allowed_token_ids"], case.vocabulary_size, maximum=len(ORDERS))
            != allowed
            or step["global_incoming_scores_finite"] is not True
            or step["native_mask_verified"] is not True
            or tokens[index]
            != min(
                token for token, score in zip(allowed, scores, strict=True) if score == max(scores)
            )
        ):
            raise ValueError(ERROR)
