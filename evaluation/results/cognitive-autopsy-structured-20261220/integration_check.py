"""Model-free regressions for the dated evaluator's actual adapter boundary."""

import argparse
from copy import deepcopy
from pathlib import Path

from evaluate import GENERATION_CONFIG, replay_decoding
from study import HERE, OLD, read, write

from tools.cognitive_autopsy_constraints import (
    RECEIPT_SCHEMA,
    allowed_next,
    call_binding,
    validate_policy,
)
from tools.cognitive_autopsy_generation import EOS_IDS, MAX_NEW_TOKENS
from tools.evidence_core import fingerprint


def authored_return(policy, case, arm, order):
    call = {
        "case_id": case.case_id,
        "view_fingerprint": case.view_fingerprint,
        "harness_fingerprint": case.harness_fingerprint,
        "messages_fingerprint": case.messages_fingerprint,
        "model_fingerprint": "sha256:" + "a" * 64,
        "input_tokens": len(case.input_ids),
        "maximum_new_tokens": MAX_NEW_TOKENS,
    }
    start = call_binding(
        arm=arm,
        policy_fingerprint=policy["policy_fingerprint"],
        case=case,
        generation_started=call,
        generation_config=GENERATION_CONFIG,
    )
    answer = next(item for item in case.answers if item.order == order)
    tokens = [*answer.token_ids, EOS_IDS[-1]]
    steps = []
    if arm == "constrained":
        for index, chosen in enumerate(tokens):
            allowed = allowed_next(case, tokens[:index])
            steps.append(
                {
                    "prefix_token_ids": tokens[:index],
                    "allowed_token_ids": allowed,
                    "allowed_scores": [1.0 if token == chosen else 0.0 for token in allowed],
                    "global_incoming_scores_finite": True,
                    "native_mask_verified": True,
                }
            )
    receipt = {
        "schema_version": RECEIPT_SCHEMA,
        "call": start,
        "status": "returned",
        "steps": steps,
        "generated_token_ids": tokens,
        "return_unmodified": True,
    }
    receipt["receipt_fingerprint"] = fingerprint(receipt)
    return call, start, receipt, tokens


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    policy = read(HERE / "setup/token-preflight.json")["policy"]
    inputs, messages, settings = [
        read(OLD / "frozen" / (name + ".json")) for name in ("inputs", "messages", "settings")
    ]
    cases = validate_policy(policy, inputs, messages, settings)
    passed = []
    for arm in ("free", "constrained"):
        for answer in cases["c007"].answers:
            case = cases["c007"]
            call, start, receipt, tokens = authored_return(policy, case, arm, answer.order)
            replay_decoding(
                start, receipt, arm=arm, policy=policy, case=case, call=call, generated_ids=tokens
            )
            passed.append(arm + "_" + answer.order + "_valid_return")
    call, start, receipt, tokens = authored_return(policy, cases["c007"], "constrained", "before")
    for fault in (
        "whole_envelope_hash",
        "duplicate_prompt_wrong_case",
        "wrong_start",
        "wrong_return",
    ):
        broken_policy, broken_start = deepcopy(policy), deepcopy(start)
        case, returned = cases["c007"], tokens
        if fault == "whole_envelope_hash":
            broken_policy["policy_fingerprint"] = fingerprint(policy)
        elif fault == "duplicate_prompt_wrong_case":
            case = cases["c008"]
        elif fault == "wrong_start":
            broken_start["model_fingerprint"] = "sha256:" + "b" * 64
        else:
            returned = tokens[:-1]
        try:
            replay_decoding(
                broken_start,
                receipt,
                arm="constrained",
                policy=broken_policy,
                case=case,
                call=call,
                generated_ids=returned,
            )
        except (ValueError, KeyError, TypeError):
            passed.append(fault + "_rejected")
        else:
            raise ValueError("evaluator admitted the injected fault: " + fault)
    result = {
        "schema_version": "cognitive-autopsy-structured-integration-check-1.0",
        "passed": passed,
        "passed_count": len(passed),
        "model_calls": 0,
        "model_weights_loaded": False,
        "fixture_origin": "Authored tokens/scores/receipts exercising the actual evaluator helper; not model observations.",
    }
    if args.output is not None:
        write(args.output, result)
    print(result)


if __name__ == "__main__":
    main()
