"""Discriminating parser/provenance probes using a tokenizer, never a model."""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from copy import deepcopy
from pathlib import Path

from common import EOS_IDS, PAD_ID, ROLES, digest, parse_predictions, write
from evaluate import admit_case, read_receipt

HERE = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        str(args.work / "model"), local_files_only=True, trust_remote_code=False
    )
    views = json.loads((HERE / "inputs/test-views.json").read_text())["test_views"]
    prompts = {
        row["case_id"]: row
        for row in json.loads((HERE / "inputs/messages.json").read_text())["cases"]
    }
    passed = []

    def check(name: str, condition: bool) -> None:
        if not condition:
            raise AssertionError(name)
        passed.append(name)

    check(
        "publisher chat EOS and pad IDs match",
        tokenizer.eos_token_id == 248046 and tokenizer.pad_token_id == PAD_ID,
    )
    check("declared source-backed stop IDs match", EOS_IDS == (248044, 248046))
    view = views[0]
    payload = {role: {"value": None, "evidence_ids": []} for role in ROLES}
    raw = json.dumps(payload, separators=(",", ":"))
    predictions = parse_predictions(raw, view)
    check("strict null output admitted structurally", len(predictions) == 3)
    wrong = deepcopy(payload)
    wrong["event_time"] = {
        "value": "1999-12-31T03:04:05Z",
        "evidence_ids": view["candidates"][0]["evidence_ids"],
    }
    check(
        "wrong timestamp preserved for scoring",
        parse_predictions(json.dumps(wrong), view)[0]["value"] == "1999-12-31T03:04:05Z",
    )
    cases = {
        "Markdown fence rejected": "```json\n" + raw + "\n```",
        "duplicate key rejected": raw[:-1] + ',"event_time":{"value":null,"evidence_ids":[]}}',
        "extra role rejected": json.dumps({**payload, "other": None}),
        "unknown witness rejected": json.dumps(
            {
                **payload,
                "event_time": {"value": "2020-01-01T09:00:00Z", "evidence_ids": ["not-supplied"]},
            }
        ),
        "null with witness rejected": json.dumps(
            {
                **payload,
                "event_time": {
                    "value": None,
                    "evidence_ids": view["candidates"][0]["evidence_ids"],
                },
            }
        ),
        "nonfinite constant rejected": raw.replace("null", "NaN", 1),
    }
    for name, value in cases.items():
        try:
            parse_predictions(value, view)
        except ValueError:
            check(name, True)
        else:
            check(name, False)
    model = {"model_fingerprint": "sha256:" + "a" * 64}
    mixed_states = []
    for index, selected in enumerate(views):
        prompt = prompts[selected["case_id"]]
        token_ids = [*tokenizer.encode(raw, add_special_tokens=False), 248046]
        record = {
            "case_id": selected["case_id"],
            "view_fingerprint": selected["view_fingerprint"],
            "harness_fingerprint": selected["harness_fingerprint"],
            "model_fingerprint": model["model_fingerprint"],
            "messages_fingerprint": prompt["messages_fingerprint"],
            "status": "completed",
            "predictions": parse_predictions(raw, selected),
            "generated_token_ids": token_ids,
            "generated_tokens": len(token_ids),
            "generation_completed": True,
            "generation_returned": True,
            "stop_reason": "eos",
            "raw_response": tokenizer.decode(
                token_ids, skip_special_tokens=False, clean_up_tokenization_spaces=False
            ),
            "json_response": raw,
            "input_tokens": prompt["input_tokens"],
        }
        check(
            f"valid synthetic decode admitted for case {index}",
            admit_case(
                record,
                selected,
                prompt,
                model,
                tokenizer,
                model_valid=True,
                execution_verified=True,
            )[0]
            == "completed",
        )
        if index == 0:
            for terminal in EOS_IDS:
                changed = deepcopy(record)
                changed["generated_token_ids"][-1] = terminal
                changed["raw_response"] = tokenizer.decode(
                    changed["generated_token_ids"],
                    skip_special_tokens=False,
                    clean_up_tokenization_spaces=False,
                )
                check(
                    f"publisher terminal token {terminal} admitted",
                    admit_case(
                        changed,
                        selected,
                        prompt,
                        model,
                        tokenizer,
                        model_valid=True,
                        execution_verified=True,
                    )[0]
                    == "completed",
                )
            check(
                "unverified supervisor blocked",
                admit_case(
                    record,
                    selected,
                    prompt,
                    model,
                    tokenizer,
                    model_valid=True,
                    execution_verified=False,
                )[0]
                == "invalid",
            )
            for field in (
                "raw_response",
                "json_response",
                "view_fingerprint",
                "messages_fingerprint",
                "model_fingerprint",
            ):
                changed = deepcopy(record)
                changed[field] += "changed"
                check(
                    f"altered {field} blocked",
                    admit_case(
                        changed,
                        selected,
                        prompt,
                        model,
                        tokenizer,
                        model_valid=True,
                        execution_verified=True,
                    )[0]
                    == "invalid",
                )
            changed = deepcopy(record)
            changed["generated_token_ids"] = token_ids[:-1]
            changed["generated_tokens"] -= 1
            changed["generation_completed"] = False
            changed["stop_reason"] = "token_budget"
            changed["raw_response"] = raw
            check(
                "complete JSON without EOS blocked",
                admit_case(
                    changed,
                    selected,
                    prompt,
                    model,
                    tokenizer,
                    model_valid=True,
                    execution_verified=True,
                )[0]
                == "invalid",
            )
        state = admit_case(
            record,
            selected,
            prompt,
            model,
            tokenizer,
            model_valid=True,
            execution_verified=index % 3 != 0,
        )[0]
        mixed_states.append(state)
    check(
        "mixed provenance states preserve twelve-case denominator",
        len(mixed_states) == 12
        and mixed_states.count("invalid") == 4
        and mixed_states.count("completed") == 8,
    )
    with tempfile.TemporaryDirectory(prefix="generator-preflight-") as directory:
        path = Path(directory) / "receipt.json"
        check("missing receipt represented", read_receipt(path) == (None, "missing"))
        path.write_text('{"status":', encoding="utf-8")
        value, error = read_receipt(path)
        check(
            "partial receipt retained as malformed",
            value is None and error.startswith("malformed:"),
        )
        path.write_text('{"status":"completed","status":"failed"}', encoding="utf-8")
        value, error = read_receipt(path)
        check(
            "duplicate-key receipt retained as malformed",
            value is None and error.startswith("malformed:"),
        )
    receipt = {
        "phase": "pre-execution tokenizer and synthetic receipt probes",
        "model_loaded": False,
        "model_inference_performed": False,
        "checks_passed": len(passed),
        "checks": passed,
        "source_sha256": {
            name: digest(HERE / name)
            for name in ("preflight.py", "common.py", "evaluate.py", "worker.py")
        },
    }
    write(HERE / "setup/preflight.json", receipt)
    print(json.dumps({"checks_passed": len(passed), "model_inference_performed": False}))


if __name__ == "__main__":
    main()
