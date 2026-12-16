"""Model-free fault discrimination for historical replay and new receipt binding."""

import json
from copy import deepcopy

from evaluate import REPLAY, call_matches, model_matches, return_replays
from study import HISTORICAL, PREVIOUS, digest

from tools.cognitive_autopsy_comparison import cognitive_autopsy_inputs
from tools.cognitive_autopsy_generation import ARM, generation_settings, prepare_generation_inputs
from tools.evidence_core import fingerprint


class TokenizerFixture:
    def decode(self, ids, **kwargs):
        assert kwargs == {"skip_special_tokens": False, "clean_up_tokenization_spaces": False}
        return "".join(
            {42: '{"answers":[{"query_id":"q1","order":"before"}]}', 248046: "<|im_end|>"}[item]
            for item in ids
        )


def main():
    manifest = json.loads((PREVIOUS / "manifest.json").read_text())
    pin = (PREVIOUS / "manifest.fingerprint").read_text().strip()
    original = cognitive_autopsy_inputs(manifest, expected_fingerprint=pin)
    view = prepare_generation_inputs(original)["test_views"][0]
    settings = generation_settings(original)
    folder = HISTORICAL / "repair-01/observed/outputs/batch-0"
    model = json.loads((folder / "model.json").read_text())
    native = json.loads((folder / "native-load-observation.json").read_text())
    acquisition = json.loads((HISTORICAL / "setup/acquisition.json").read_text())
    model.update(arm_id=ARM, settings_sha256="a" * 64)
    model["model_fingerprint"] = fingerprint(
        {key: value for key, value in model.items() if key != "model_fingerprint"}
    )
    native_sha = digest(folder / "native-load-observation.json")
    assert model_matches(model, native, native_sha, acquisition, settings, "a" * 64)
    for key, value in (
        ("revision", "b" * 40),
        ("runtime", {}),
        ("artifacts", []),
        ("parameter_count", 1),
        ("use_kernels", True),
    ):
        bad = deepcopy(model)
        bad[key] = value
        bad["model_fingerprint"] = fingerprint(
            {k: v for k, v in bad.items() if k != "model_fingerprint"}
        )
        assert not model_matches(bad, native, native_sha, acquisition, settings, "a" * 64)
    altered_native = deepcopy(native)
    altered_native["parameters"][0]["shape"] = [1]
    assert not model_matches(model, altered_native, native_sha, acquisition, settings, "a" * 64)
    assert not model_matches(None, None, None, acquisition, settings, "a" * 64)
    for key, value in (("do_sample", True), ("max_new_tokens", 4096), ("eos_token_id", [1])):
        altered = deepcopy(model)
        altered["generation_config"][key] = value
        altered["model_fingerprint"] = fingerprint(
            {k: v for k, v in altered.items() if k != "model_fingerprint"}
        )
        assert not model_matches(altered, native, native_sha, acquisition, settings, "a" * 64)
    prompt = {"messages_fingerprint": "sha256:" + "c" * 64, "input_tokens": 100}
    identity = {
        "case_id": view["case_id"],
        "view_fingerprint": view["view_fingerprint"],
        "harness_fingerprint": view["harness_fingerprint"],
        "model_fingerprint": model["model_fingerprint"],
        "messages_fingerprint": prompt["messages_fingerprint"],
    }
    tokenizer = TokenizerFixture()
    raw = tokenizer.decode(
        [42, 248046], skip_special_tokens=False, clean_up_tokenization_spaces=False
    )
    payload = tokenizer.decode([42], skip_special_tokens=False, clean_up_tokenization_spaces=False)
    record = {
        **identity,
        "status": "completed",
        "generation_returned": True,
        "generation_completed": True,
        "generated_token_ids": [42, 248046],
        "generated_tokens": 2,
        "input_tokens": 100,
        "raw_response": raw,
        "json_response": payload,
        "stop_reason": "eos",
        "predictions": [{"query_id": "q1", "order": "before"}],
    }
    call = {**identity, "input_tokens": 100, "maximum_new_tokens": 192}
    assert call_matches(call, view, prompt, model, execution_verified=True, model_valid=True)
    assert not call_matches(call, view, prompt, model, execution_verified=False, model_valid=True)
    assert not call_matches(call, view, prompt, model, execution_verified=True, model_valid=False)
    assert not call_matches(
        {**call, "case_id": "wrong"}, view, prompt, model, execution_verified=True, model_valid=True
    )
    assert return_replays(record, prompt, tokenizer, call=call)
    state, answers, _ = REPLAY.admit_case(
        record, view, prompt, model, tokenizer, model_valid=True, execution_verified=True
    )
    assert state == "completed"
    assert answers == record["predictions"]
    for key, value in (
        ("raw_response", "forged"),
        ("json_response", "forged"),
        ("case_id", "wrong"),
        ("predictions", []),
        ("generated_token_ids", [True, 248046]),
        ("generated_tokens", 1),
        ("stop_reason", "token_budget"),
    ):
        bad = {**record, key: value}
        state, answers, _ = REPLAY.admit_case(
            bad, view, prompt, model, tokenizer, model_valid=True, execution_verified=True
        )
        assert state == "invalid"
        assert answers == []
    assert not return_replays({**record, "raw_response": "forged"}, prompt, tokenizer, call=call)
    assert not return_replays({**record, "case_id": "wrong-case"}, prompt, tokenizer, call=call)
    assert not return_replays(
        {**record, "view_fingerprint": "sha256:" + "0" * 64}, prompt, tokenizer, call=call
    )
    assert not return_replays(
        {**record, "generation_returned": False}, prompt, tokenizer, call=call
    )
    assert not return_replays(
        {k: v for k, v in record.items() if k != "generation_returned"},
        prompt,
        tokenizer,
        call=call,
    )
    assert not return_replays(None, prompt, tokenizer, call=call)
    failed = {**identity, "status": "failed", "predictions": [], "error": "authored-control"}
    assert (
        REPLAY.admit_case(
            failed, view, prompt, model, tokenizer, model_valid=True, execution_verified=True
        )[0]
        == "failed"
    )
    print(
        json.dumps(
            {
                "receipt_fault_checks_passed": True,
                "model_calls": 0,
                "fixture_origin": "authored receipts plus historical metadata; no new execution claim",
            }
        )
    )


if __name__ == "__main__":
    main()
