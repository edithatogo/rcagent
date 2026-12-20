"""Tokenizer/native-tensor and stub-delegation checks; never load or call a model."""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

from worker import GenerationBridge, checked_processor, load_legacy

from tools.cognitive_autopsy_comparison import cognitive_autopsy_inputs
from tools.cognitive_autopsy_constraints import (
    ERROR,
    allowed_next,
    build_policy,
    replay_receipt,
    validate_policy,
)
from tools.cognitive_autopsy_generation import (
    EOS_IDS,
    generation_settings,
    messages_for_view,
    parse_predictions,
    prepare_generation_inputs,
)
from tools.evidence_core import fingerprint

ROOT = Path(__file__).resolve().parents[3]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rejected(action):
    try:
        action()
    except ValueError as exc:
        require(str(exc) == ERROR, "unexpected guard rejection")
    else:
        raise ValueError("a decoding boundary fault was accepted")


def start(case):
    return {
        "case_id": case.case_id,
        "view_fingerprint": case.view_fingerprint,
        "harness_fingerprint": case.harness_fingerprint,
        "messages_fingerprint": case.messages_fingerprint,
        "model_fingerprint": "sha256:" + "a" * 64,
        "input_tokens": len(case.input_ids),
        "maximum_new_tokens": 192,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model", type=Path, required=True, help="metadata/tokenizer directory only"
    )
    args = parser.parse_args()
    legacy = load_legacy()
    require(
        len(list(Path("/proc/self/task").iterdir())) == 1, "preflight must start single-threaded"
    )
    experiment = legacy.load_pinned("experiment")
    network = experiment.deny_new_network_sockets()
    import torch
    from transformers import AutoTokenizer, GenerationConfig, Qwen3_5ForConditionalGeneration
    from transformers.generation.logits_process import PrefixConstrainedLogitsProcessor
    from transformers.generation.utils import GenerationMixin

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    tokenizer = AutoTokenizer.from_pretrained(
        str(args.model), local_files_only=True, trust_remote_code=False
    )
    model_config = legacy.read(args.model / "config.json")
    manifest = legacy.read(
        ROOT / "evaluation/results/cognitive-autopsy-neurosymbolic-20261216/manifest.json"
    )
    views = cognitive_autopsy_inputs(manifest, expected_fingerprint=fingerprint(manifest))
    inputs, settings = prepare_generation_inputs(views), generation_settings(views)
    records = []
    for view in views:
        messages = messages_for_view(view)
        encoded = tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            enable_thinking=False,
            return_dict=True,
        )
        require(
            set(encoded) == {"input_ids", "attention_mask"}, "tokenizer call key contract changed"
        )
        ids = encoded["input_ids"]
        records.append(
            {
                "case_id": view["case_id"],
                "view_fingerprint": view["view_fingerprint"],
                "messages": messages,
                "messages_fingerprint": fingerprint(messages),
                "input_tokens": len(ids),
                "input_token_ids": ids,
                "input_token_ids_fingerprint": fingerprint(ids),
            }
        )
    messages = {"cases": records, "model_inference_performed": False}
    reference = legacy.read(
        ROOT
        / "evaluation/results/timeline-generator-20261213/repair-01/observed/outputs/batch-0/model.json"
    )
    config = reference["generation_config"]
    policy = build_policy(
        inputs,
        messages,
        settings,
        encode=lambda text: tokenizer.encode(text, add_special_tokens=False),
        decode=lambda ids: tokenizer.decode(
            ids, skip_special_tokens=False, clean_up_tokenization_spaces=False
        ),
        special_token_ids=tokenizer.all_special_ids,
        vocabulary_size=model_config["text_config"]["vocab_size"],
        generation_config=config,
    )
    cases = validate_policy(policy, inputs, messages, settings)
    for case, view in zip(cases.values(), views, strict=True):
        for answer in case.answers:
            require(
                parse_predictions(answer.text, view)
                == [{"query_id": case.query_id, "order": answer.order}],
                "canonical answer failed unchanged parser",
            )
    case = cases["c001"]
    tensor = torch.tensor([list(case.input_ids)], dtype=torch.int64)
    native_steps = 0
    for answer in case.answers:
        processor = checked_processor(case, torch, PrefixConstrainedLogitsProcessor)
        prefix = tensor
        for chosen in [*answer.token_ids, EOS_IDS[-1]]:
            scores = torch.zeros((1, case.vocabulary_size), dtype=torch.float32)
            allowed = allowed_next(case, prefix[0, len(case.input_ids) :].tolist())
            forbidden = next(token for token in range(case.vocabulary_size) if token not in allowed)
            scores[0, forbidden] = 100.0
            scores[0, chosen] = 1.0
            masked = processor(prefix, scores)
            require(
                torch.argmax(masked, dim=-1).item() == chosen, "native mask failed authored choice"
            )
            prefix = torch.cat((prefix, torch.tensor([[chosen]], dtype=torch.int64)), dim=-1)
            native_steps += 1
    allowed = allowed_next(case, [])
    forbidden = next(token for token in range(case.vocabulary_size) if token not in allowed)
    finite_faults = 0
    for token in (allowed[0], forbidden):
        for value in (float("nan"), float("inf"), float("-inf")):
            scores = torch.zeros((1, case.vocabulary_size), dtype=torch.float32)
            scores[0, token] = value
            processor = checked_processor(case, torch, PrefixConstrainedLogitsProcessor)
            rejected(lambda: processor(tensor, scores))
            require(not processor.steps, "nonfinite input was recorded as a native step")
            finite_faults += 1
    raw = torch.full((1, case.vocabulary_size), -torch.inf)
    native = PrefixConstrainedLogitsProcessor(lambda _batch, _ids: allowed, num_beams=1)
    require(
        torch.eq(native(tensor, raw)[0, allowed], 0).all().item(),
        "expected native fallback changed",
    )
    rejected(lambda: checked_processor(case, torch, PrefixConstrainedLogitsProcessor)(tensor, raw))

    class BadMask:
        def __init__(self, _callback, *, num_beams):
            require(num_beams == 1, "test fixture beam contract")

        def __call__(self, _input_ids, scores):
            return scores

    rejected(
        lambda: checked_processor(case, torch, BadMask)(
            tensor, torch.zeros((1, case.vocabulary_size))
        )
    )
    processor = checked_processor(case, torch, PrefixConstrainedLogitsProcessor)
    rejected(lambda: processor.allowed(1, tensor[0]))
    rejected(lambda: processor.prefix(tensor[0].float()))
    rejected(lambda: processor(tensor, torch.zeros((2, case.vocabulary_size))))
    processor(tensor, torch.zeros((1, case.vocabulary_size)))
    rejected(lambda: processor(tensor, torch.zeros((1, case.vocabulary_size))))

    # Exercise the real bridge with an authored stand-in for the original
    # callable. No model constructor, native generate implementation or forward
    # is invoked. An uninitialized class shell satisfies the bridge's type gate.
    native_generate = GenerationMixin.generate
    shell = object.__new__(Qwen3_5ForConditionalGeneration)
    generation = GenerationConfig(
        do_sample=False,
        num_beams=1,
        num_return_sequences=1,
        max_new_tokens=192,
        use_cache=True,
        disable_compile=True,
        eos_token_id=list(EOS_IDS),
        pad_token_id=EOS_IDS[0],
        bos_token_id=None,
    )
    require(generation.to_dict() == config, "explicit GenerationConfig changed")
    delegation_count = 0
    constrained_count = 0
    incomplete_return = False
    delegated_result = None

    def authored_delegate(_shell, **kwargs):
        nonlocal delegation_count, constrained_count, delegated_result
        delegation_count += 1
        constrained = "logits_processor" in kwargs
        require(
            set(kwargs)
            == (
                {"input_ids", "attention_mask", "generation_config", "logits_processor"}
                if constrained
                else {"input_ids", "attention_mask", "generation_config"}
            ),
            "bridge changed unrelated generation kwargs",
        )
        require(kwargs["generation_config"] is generation, "bridge replaced GenerationConfig")
        ids = kwargs["input_ids"]
        chosen_case = cases["c007"]
        completion = list(chosen_case.answers[0].token_ids)
        if not incomplete_return:
            completion.append(EOS_IDS[-1])
        for chosen in completion:
            if constrained:
                scores = torch.zeros((1, chosen_case.vocabulary_size), dtype=torch.float32)
                scores[0, chosen] = 1.0
                masked = kwargs["logits_processor"](ids, scores)
                require(torch.argmax(masked, dim=-1).item() == chosen, "bridge masking failed")
                constrained_count += 1
            ids = torch.cat((ids, torch.tensor([[chosen]], dtype=torch.int64)), dim=-1)
        delegated_result = ids
        return ids

    GenerationMixin.generate = authored_delegate
    try:
        with tempfile.TemporaryDirectory(prefix="cognitive-decoder-stub-") as folder:
            for arm, incomplete_return in (
                ("free", False),
                ("constrained", False),
                ("constrained", True),
            ):
                output = Path(folder) / (arm + ("-incomplete" if incomplete_return else ""))
                output.mkdir()
                selected_ids = ["c007"] if incomplete_return else ["c007", "c008"]

                def write(path, value):
                    path.write_text(json.dumps(value, allow_nan=False), encoding="utf-8")

                bridge = GenerationBridge(
                    arm=arm,
                    policy=policy,
                    cases=cases,
                    selected=selected_ids,
                    output=output,
                    native_worker=SimpleNamespace(write=write),
                )
                bridge.install()
                try:
                    bridge.observe_write(output / "model.json", reference)
                    for identity in selected_ids:
                        selected = cases[identity]
                        observed_start = {
                            **start(selected),
                            "model_fingerprint": reference["model_fingerprint"],
                        }
                        bridge.observe_write(
                            output / (identity + ".generation-started.json"), observed_start
                        )
                        ids = torch.tensor([list(selected.input_ids)], dtype=torch.int64)
                        mask = torch.ones_like(ids)
                        result = Qwen3_5ForConditionalGeneration.generate(
                            shell, input_ids=ids, attention_mask=mask, generation_config=generation
                        )
                        require(result is delegated_result, "bridge replaced the returned tensor")
                        receipt = legacy.read(output / (identity + ".decoding.json"))
                        require(
                            legacy.read(output / (identity + ".decoding-started.json"))
                            == receipt["call"],
                            "start/return binding changed",
                        )
                        require(
                            receipt["call"]["case_id"] == identity,
                            "identical prompt confused case identity",
                        )

                        def replay_observed():
                            replay_receipt(
                                receipt,
                                arm=arm,
                                policy_fingerprint=policy["policy_fingerprint"],
                                case=selected,
                                generation_started=observed_start,
                                generation_config=config,
                                generated_ids=result[0, len(selected.input_ids) :].tolist(),
                            )

                        if incomplete_return:
                            require(
                                receipt["status"] == "returned", "incomplete return was suppressed"
                            )
                            require(
                                receipt["generated_token_ids"]
                                == result[0, len(selected.input_ids) :].tolist(),
                                "incomplete raw token receipt changed",
                            )
                            rejected(replay_observed)
                        else:
                            replay_observed()
                        rejected(
                            lambda: Qwen3_5ForConditionalGeneration.generate(
                                shell,
                                input_ids=ids,
                                attention_mask=mask,
                                generation_config=generation,
                            )
                        )
                        bridge.observe_write(
                            output / (identity + ".json"), {"status": "authored-stub-only"}
                        )
                finally:
                    bridge.restore()
    finally:
        GenerationMixin.generate = native_generate
    require(
        Qwen3_5ForConditionalGeneration.generate is native_generate,
        "native callable was not restored",
    )
    print(
        json.dumps(
            {
                "model_calls": 0,
                "model_loads": 0,
                "fixture_origin": "authored tensors and stub delegates",
                "network_denial": network,
                "all_fourteen_cases_allow_five_orders": True,
                "native_mask_steps": native_steps,
                "nonfinite_faults_rejected": finite_faults,
                "native_nonfinite_fallback_rejected": True,
                "incorrect_mask_rejected": True,
                "stub_delegations": delegation_count,
                "stub_constrained_steps": constrained_count,
                "duplicate_prompt_case_binding_checked": True,
                "incomplete_return_preserved_and_replay_rejected": True,
                "native_callable_restored": True,
                "policy_fingerprint": policy["policy_fingerprint"],
                "canonical_token_counts": {
                    answer.order: len(answer.token_ids) for answer in case.answers
                },
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
