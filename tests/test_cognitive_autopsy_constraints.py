"""Discriminate frozen-language, duplicate-prompt and native-step receipt faults."""

from __future__ import annotations

import json
from copy import deepcopy
from functools import cache
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.cognitive_autopsy_comparison import ORDERS, cognitive_autopsy_inputs
from tools.cognitive_autopsy_constraints import (
    ERROR,
    RECEIPT_SCHEMA,
    DecodingCase,
    allowed_next,
    build_policy,
    call_binding,
    canonical_answers,
    replay_receipt,
    validate_policy,
)
from tools.cognitive_autopsy_generation import (
    EOS_IDS,
    MAX_NEW_TOKENS,
    generation_settings,
    messages_for_view,
    parse_predictions,
    prepare_generation_inputs,
)
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

ROOT = Path(__file__).resolve().parents[1]
MATCH = "^" + ERROR + "$"
VOCABULARY = 248320


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def array(value: object) -> list[object]:
    assert is_array(value)
    return value


def text(value: object) -> str:
    assert type(value) is str
    return value


def encode(value: str) -> list[int]:
    return list(value.encode("utf-8"))


def decode(value: list[int]) -> str:
    return bytes(value).decode("utf-8")


def wrong_decode(_value: list[int]) -> str:
    return "wrong"


def empty_encode(_value: str) -> list[int]:
    return []


@cache
def fixture() -> tuple[JsonObject, JsonObject, JsonObject, JsonObject]:
    manifest: object = json.loads(
        (
            ROOT / "evaluation/results/cognitive-autopsy-neurosymbolic-20261216/manifest.json"
        ).read_text()
    )
    views = cognitive_autopsy_inputs(manifest, expected_fingerprint=fingerprint(manifest))
    inputs, settings = prepare_generation_inputs(views), generation_settings(views)
    prompts: list[JsonObject] = []
    for view in views:
        message_rows = messages_for_view(view)
        prompts.append(
            {
                "case_id": view["case_id"],
                "view_fingerprint": view["view_fingerprint"],
                "messages": message_rows,
                "messages_fingerprint": fingerprint(message_rows),
                "input_token_ids": [101, 102],
                "input_token_ids_fingerprint": fingerprint([101, 102]),
                "input_tokens": 2,
            }
        )
    messages: JsonObject = {"cases": prompts, "model_inference_performed": False}
    reference: object = json.loads(
        (
            ROOT
            / "evaluation/results/timeline-generator-20261213/repair-01/observed/outputs/batch-0/model.json"
        ).read_text()
    )
    config = obj(obj(reference)["generation_config"])
    return inputs, messages, settings, config


def policy() -> JsonObject:
    inputs, messages, settings, config = fixture()
    return build_policy(
        inputs,
        messages,
        settings,
        encode=encode,
        decode=decode,
        special_token_ids=list(EOS_IDS),
        vocabulary_size=VOCABULARY,
        generation_config=config,
    )


def cases(value: object) -> dict[str, DecodingCase]:
    inputs, messages, settings, _ = fixture()
    return validate_policy(value, inputs, messages, settings)


def rebound(value: JsonObject, key: str) -> JsonObject:
    value[key] = fingerprint({name: item for name, item in value.items() if name != key})
    return value


def start(case: DecodingCase) -> JsonObject:
    return {
        "case_id": case.case_id,
        "view_fingerprint": case.view_fingerprint,
        "harness_fingerprint": case.harness_fingerprint,
        "messages_fingerprint": case.messages_fingerprint,
        "model_fingerprint": "sha256:" + "a" * 64,
        "input_tokens": len(case.input_ids),
        "maximum_new_tokens": MAX_NEW_TOKENS,
    }


def receipt(
    case: DecodingCase, order: str = "before", *, arm: str = "constrained", eos: int = EOS_IDS[-1]
) -> JsonObject:
    answer = next(answer for answer in case.answers if answer.order == order)
    tokens = [*answer.token_ids, eos]
    steps: list[JsonObject] = []
    if arm == "constrained":
        for index, selected in enumerate(tokens):
            allowed = allowed_next(case, tokens[:index])
            steps.append(
                {
                    "prefix_token_ids": tokens[:index],
                    "allowed_token_ids": allowed,
                    "allowed_scores": [1.0 if token == selected else 0.0 for token in allowed],
                    "global_incoming_scores_finite": True,
                    "native_mask_verified": True,
                }
            )
    return rebound(
        {
            "schema_version": RECEIPT_SCHEMA,
            "call": call_binding(
                arm=arm,
                policy_fingerprint=case.policy_fingerprint,
                case=case,
                generation_started=start(case),
                generation_config=fixture()[3],
            ),
            "status": "returned",
            "steps": steps,
            "generated_token_ids": tokens,
            "return_unmodified": True,
        },
        "receipt_fingerprint",
    )


def replay(value: object, case: DecodingCase, *, arm: str = "constrained") -> None:
    replay_receipt(
        value,
        arm=arm,
        policy_fingerprint=case.policy_fingerprint,
        case=case,
        generation_started=start(case),
        generation_config=fixture()[3],
        generated_ids=obj(value)["generated_token_ids"],
    )


def test_all_fourteen_cases_admit_every_order_without_references() -> None:
    prepared = policy()
    checked = cases(prepared)
    views = array(fixture()[0]["test_views"])
    assert len(checked) == 14
    assert len({case.answers for case in checked.values()}) == 1
    for case, view in zip(checked.values(), views, strict=True):
        assert tuple(answer.order for answer in case.answers) == ORDERS
        for answer in case.answers:
            assert parse_predictions(answer.text, view) == [
                {"query_id": "q1", "order": answer.order}
            ]
            assert decode(list(answer.token_ids)) == answer.text
            for index, token in enumerate(answer.token_ids):
                allowed = allowed_next(case, list(answer.token_ids[:index]))
                assert token in allowed
                assert not set(EOS_IDS) & set(allowed)
            assert allowed_next(case, list(answer.token_ids)) == list(EOS_IDS)
    assert "reference" not in json.dumps(prepared)
    assert prepared["generation_config"] == fixture()[3]


@given(st.text(alphabet=st.characters(blacklist_categories=("Cs",)), min_size=1, max_size=24))
def test_query_ids_are_json_data_in_all_five_canonical_answers(identity: str) -> None:
    for order, answer in zip(ORDERS, canonical_answers(identity), strict=True):
        decoded: object = json.loads(text(answer["text"]))
        assert decoded == {"answers": [{"query_id": identity, "order": order}]}


@pytest.mark.parametrize("identity", [None, True, 1, "", "a" * 129, "\ud800", [], {}])
def test_query_id_boundary(identity: object) -> None:
    with pytest.raises(ValueError, match=MATCH):
        canonical_answers(identity)


@pytest.mark.parametrize("order", ORDERS)
@pytest.mark.parametrize("eos", EOS_IDS)
def test_complete_native_greedy_trace_replays_for_each_answer(order: str, eos: int) -> None:
    case = cases(policy())["c001"]
    replay(receipt(case, order, eos=eos), case)


def test_duplicate_prompt_pair_keeps_distinct_case_call_bindings() -> None:
    checked = cases(policy())
    left, right = checked["c007"], checked["c008"]
    assert left.input_ids == right.input_ids
    assert left.messages_fingerprint == right.messages_fingerprint
    assert left.answers == right.answers
    bad = receipt(left)
    with pytest.raises(ValueError, match=MATCH):
        replay(bad, right)
    with pytest.raises(ValueError, match=MATCH):
        call_binding(
            arm="constrained",
            policy_fingerprint=right.policy_fingerprint,
            case=right,
            generation_started=start(left),
            generation_config=fixture()[3],
        )


def test_free_receipt_preserves_incomplete_output_without_granting_parser_validity() -> None:
    case = cases(policy())["c001"]
    value = receipt(case, arm="free")
    value["generated_token_ids"] = [*encode('{"query_id":"q1"}'), EOS_IDS[-1]]
    rebound(value, "receipt_fingerprint")
    replay(value, case, arm="free")
    with pytest.raises(ValueError, match=r"^invalid or unbound cognitive autopsy generation$"):
        parse_predictions('{"query_id":"q1"}', array(fixture()[0]["test_views"])[0])
    value["steps"] = [obj(array(receipt(case)["steps"])[0])]
    rebound(value, "receipt_fingerprint")
    with pytest.raises(ValueError, match=MATCH):
        replay(value, case, arm="free")


@pytest.mark.parametrize(
    "mutation",
    [
        "case",
        "schema",
        "source",
        "method",
        "inputs",
        "config",
        "specials",
        "query",
        "answer-text",
        "answer-order",
        "missing-order",
        "duplicate-path",
        "prefix-path",
        "special-token",
        "empty-path",
        "overlong-path",
        "boolean-token",
        "negative-token",
        "large-token",
        "foreign-view",
        "foreign-messages",
        "missing-case",
        "extra-key",
        "digest",
    ],
)
def test_policy_mutations_fail_even_after_rehash(mutation: str) -> None:
    value = policy()
    row = obj(array(value["cases"])[0])
    answers = array(row["answers"])
    answer = obj(answers[0])
    if mutation == "case":
        row["case_id"] = "c002"
    elif mutation == "schema":
        value["schema_version"] = "other"
    elif mutation == "source":
        value["native_logits_process_sha256"] = "0" * 64
    elif mutation == "method":
        value["method"] = "repair"
    elif mutation == "inputs":
        value["inputs_fingerprint"] = "sha256:" + "0" * 64
    elif mutation == "config":
        value["generation_config"] = {**obj(value["generation_config"]), "suppress_tokens": [1]}
    elif mutation == "specials":
        value["special_token_ids"] = [*EOS_IDS, EOS_IDS[0]]
    elif mutation == "query":
        row["query_id"] = "other"
    elif mutation == "answer-text":
        answer["text"] = '{"query_id":"q1"}'
    elif mutation == "answer-order":
        answer["order"] = "unknown"
    elif mutation == "missing-order":
        row["answers"] = answers[:-1]
    elif mutation == "duplicate-path":
        answer["token_ids"] = obj(answers[1])["token_ids"]
    elif mutation == "prefix-path":
        answer["token_ids"] = array(obj(answers[1])["token_ids"])[:1]
    elif mutation == "special-token":
        answer["token_ids"] = [EOS_IDS[0]]
    elif mutation == "empty-path":
        answer["token_ids"] = []
    elif mutation == "overlong-path":
        answer["token_ids"] = [1] * MAX_NEW_TOKENS
    elif mutation == "boolean-token":
        answer["token_ids"] = [True]
    elif mutation == "negative-token":
        answer["token_ids"] = [-1]
    elif mutation == "large-token":
        answer["token_ids"] = [VOCABULARY]
    elif mutation == "foreign-view":
        row["view_fingerprint"] = "sha256:" + "b" * 64
    elif mutation == "foreign-messages":
        row["messages_fingerprint"] = "sha256:" + "b" * 64
    elif mutation == "missing-case":
        value["cases"] = array(value["cases"])[1:]
    elif mutation == "extra-key":
        value["answer_from_rules"] = "before"
    else:
        value["policy_fingerprint"] = "sha256:" + "0" * 64
    if mutation != "digest":
        rebound(value, "policy_fingerprint")
    with pytest.raises(ValueError, match=MATCH):
        cases(value)


@pytest.mark.parametrize(
    "prefix", [[True], [-1], [VOCABULARY], [EOS_IDS[0]], [1] * MAX_NEW_TOKENS, None, {}, ""]
)
def test_dead_or_invalid_prefix_never_produces_a_fallback(prefix: object) -> None:
    with pytest.raises(ValueError, match=MATCH):
        allowed_next(cases(policy())["c001"], prefix)


def test_completed_path_cannot_emit_after_eos() -> None:
    case = cases(policy())["c001"]
    with pytest.raises(ValueError, match=MATCH):
        allowed_next(case, [*case.answers[0].token_ids, EOS_IDS[-1]])


@pytest.mark.parametrize(
    "mutation",
    [
        "missing-step",
        "extra-step",
        "prefix",
        "mask",
        "finite-claim",
        "allowed-set",
        "scores-count",
        "non-greedy",
        "early-eos",
        "no-eos",
        "other-case",
        "other-model",
        "other-config",
        "modified-return",
        "failed",
        "schema",
        "processor",
        "integer-score",
        "boolean-prefix",
        "boolean-output",
        "hash",
    ],
)
def test_receipt_faults_are_not_rescued_by_rehash(mutation: str) -> None:
    case = cases(policy())["c001"]
    value = receipt(case)
    steps = array(value["steps"])
    first = obj(steps[0])
    call = obj(value["call"])
    tokens = array(value["generated_token_ids"])
    if mutation == "missing-step":
        value["steps"] = steps[:-1]
    elif mutation == "extra-step":
        value["steps"] = [*steps, steps[-1]]
    elif mutation == "prefix":
        first["prefix_token_ids"] = [1]
    elif mutation == "mask":
        first["native_mask_verified"] = False
    elif mutation == "finite-claim":
        first["global_incoming_scores_finite"] = False
    elif mutation == "allowed-set":
        first["allowed_token_ids"] = [1]
    elif mutation == "scores-count":
        first["allowed_scores"] = []
    elif mutation == "non-greedy":
        branch = next(obj(step) for step in steps if len(array(obj(step)["allowed_token_ids"])) > 1)
        branch["allowed_scores"] = [
            -score for score in array(branch["allowed_scores"]) if isinstance(score, float)
        ]
    elif mutation == "early-eos":
        value["generated_token_ids"] = [EOS_IDS[-1]]
    elif mutation == "no-eos":
        value["generated_token_ids"] = tokens[:-1]
        value["steps"] = steps[:-1]
    elif mutation == "other-case":
        call["case_id"] = "c002"
    elif mutation == "other-model":
        call["model_fingerprint"] = "sha256:" + "b" * 64
    elif mutation == "other-config":
        call["generation_config_fingerprint"] = "sha256:" + "b" * 64
    elif mutation == "modified-return":
        value["return_unmodified"] = False
    elif mutation == "failed":
        value["status"] = "failed"
    elif mutation == "schema":
        value["schema_version"] = "other"
    elif mutation == "processor":
        call["injected_processor"] = None
    elif mutation == "integer-score":
        first["allowed_scores"] = [1]
    elif mutation == "boolean-prefix":
        obj(steps[1])["prefix_token_ids"] = [True]
    elif mutation == "boolean-output":
        value["generated_token_ids"] = [True, *tokens[1:]]
    else:
        value["receipt_fingerprint"] = "sha256:" + "0" * 64
    if mutation != "hash":
        rebound(value, "receipt_fingerprint")
    with pytest.raises(ValueError, match=MATCH):
        replay(value, case)


@pytest.mark.parametrize("score", [float("nan"), float("inf"), float("-inf")])
def test_nonfinite_receipt_is_rejected_before_it_can_count_as_a_native_choice(score: float) -> None:
    case = cases(policy())["c001"]
    value = receipt(case)
    obj(array(value["steps"])[0])["allowed_scores"] = [score]
    rebound(value, "receipt_fingerprint")
    with pytest.raises(ValueError, match=MATCH):
        replay(value, case)


def test_exact_ties_choose_smallest_vocabulary_index() -> None:
    case = cases(policy())["c001"]
    value = receipt(case, eos=min(EOS_IDS))
    obj(array(value["steps"])[-1])["allowed_scores"] = [1.0, 1.0]
    rebound(value, "receipt_fingerprint")
    replay(value, case)
    value = receipt(case, eos=max(EOS_IDS))
    obj(array(value["steps"])[-1])["allowed_scores"] = [1.0, 1.0]
    rebound(value, "receipt_fingerprint")
    with pytest.raises(ValueError, match=MATCH):
        replay(value, case)


@pytest.mark.parametrize(
    "kind", ["roundtrip", "empty", "specials", "vocabulary", "config", "two-queries"]
)
def test_preparation_rejects_an_unusable_language(kind: str) -> None:
    inputs, messages, settings, config = deepcopy(fixture())
    encoder = encode
    decoder = decode
    specials: object = list(EOS_IDS)
    size: object = VOCABULARY
    if kind == "roundtrip":
        decoder = wrong_decode
    elif kind == "empty":
        encoder = empty_encode
    elif kind == "specials":
        specials = [EOS_IDS[0]]
    elif kind == "vocabulary":
        size = 248044
    elif kind == "config":
        config["do_sample"] = True
    else:
        view = obj(array(inputs["test_views"])[0])
        query = obj(array(view["queries"])[0])
        view["queries"] = [query, {**query, "id": "q2"}]
        view.pop("harness_fingerprint")
        view["view_fingerprint"] = fingerprint(
            {key: item for key, item in view.items() if key != "view_fingerprint"}
        )
        selected = [view]
        inputs, settings = prepare_generation_inputs(selected), generation_settings(selected)
        prompt = obj(array(messages["cases"])[0])
        prompt["view_fingerprint"] = view["view_fingerprint"]
        prompt["messages"] = messages_for_view(view)
        prompt["messages_fingerprint"] = fingerprint(prompt["messages"])
        messages["cases"] = [prompt]
    with pytest.raises(ValueError, match=MATCH):
        build_policy(
            inputs,
            messages,
            settings,
            encode=encoder,
            decode=decoder,
            special_token_ids=specials,
            vocabulary_size=size,
            generation_config=config,
        )


def test_call_rejects_wrong_arm_policy_and_generation_settings() -> None:
    case = cases(policy())["c001"]
    for arm, policy_fp, config in (
        ("repaired", case.policy_fingerprint, fixture()[3]),
        ("free", "sha256:" + "b" * 64, fixture()[3]),
        ("free", case.policy_fingerprint, {**fixture()[3], "num_beams": 2}),
    ):
        with pytest.raises(ValueError, match=MATCH):
            call_binding(
                arm=arm,
                policy_fingerprint=policy_fp,
                case=case,
                generation_started=start(case),
                generation_config=config,
            )
