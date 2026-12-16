"""Replay every frozen case from bound raw worker receipts without output repair."""

import argparse
import json
import os
import shutil
from pathlib import Path

from study import (
    EOS_IDS,
    GENERATION_REFERENCE,
    HERE,
    PROFILE,
    REVISION,
    digest,
    historical_replay,
    write,
)

from tools.cognitive_autopsy_comparison import cognitive_autopsy_inputs, compare_cognitive_autopsy
from tools.cognitive_autopsy_generation import (
    ARM,
    prepare_generation_inputs,
    validate_prepared_generation,
)
from tools.document_run import inspect_document_run
from tools.evidence_core import fingerprint

REPLAY = historical_replay()
EXPECTED_GENERATION_CONFIG = json.loads(GENERATION_REFERENCE.read_text())["generation_config"]


def model_matches(model, native, native_sha, acquisition, settings, settings_sha):
    """Compare identity receipts with the frozen loader inputs."""
    try:
        profile = json.loads(PROFILE.read_text())
        expected = {row["name"]: row["shape"] for row in profile["native_parameters"]}
        parameters = native["parameters"]
        actual = {row["name"]: row["shape"] for row in parameters}
        return (
            model["model_fingerprint"]
            == fingerprint(
                {key: value for key, value in model.items() if key != "model_fingerprint"}
            )
            and model["arm_id"] == ARM
            and model["revision"] == REVISION
            and model["repo_id"] == "Qwen/Qwen3.5-0.8B"
            and model["class"] == "Qwen3_5ForConditionalGeneration"
            and model["runtime"] == settings["runtime"]
            and fingerprint(model["generation_config"]) == fingerprint(EXPECTED_GENERATION_CONFIG)
            and model["device"] == "cpu"
            and model["quantisation"] == "none"
            and model["training_performed"] is False
            and model["vision_input"] is False
            and model["use_kernels"] is False
            and model["attn_implementation"] == "eager"
            and model["settings_sha256"] == settings_sha
            and model["native_profile_sha256"] == digest(PROFILE)
            and model["native_load_observation_sha256"] == native_sha
            and model["parameter_count"] == native["observed_parameter_count"] == 852985920
            and native["observed_unique_parameter_tensors"] == len(parameters) == len(actual) == 473
            and native["profile_sha256"] == digest(PROFILE)
            and actual == expected
            and all(
                row["device"] == "cpu" and row["dtype"] in ("torch.bfloat16", "torch.float32")
                for row in parameters
            )
            and native["tied_alias_matches"]
            == dict.fromkeys(profile["tied_parameter_aliases"], True)
            and native["native_ignored_checkpoint_patterns"] == ["^mtp.*"]
            and model["artifacts"]
            == [
                {key: row[key] for key in ("filename", "bytes", "sha256")}
                for row in acquisition["artifacts"]
            ]
        )
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def call_matches(call, view, prompt, model, *, execution_verified, model_valid):
    try:
        return (
            execution_verified
            and model_valid
            and call["case_id"] == view["case_id"]
            and call["view_fingerprint"] == view["view_fingerprint"]
            and call["harness_fingerprint"] == view["harness_fingerprint"]
            and call["model_fingerprint"] == model["model_fingerprint"]
            and call["messages_fingerprint"] == prompt["messages_fingerprint"]
            and call["input_tokens"] == prompt["input_tokens"]
            and call["maximum_new_tokens"] == 192
        )
    except (KeyError, TypeError):
        return False


def return_replays(record, prompt, tokenizer, *, call):
    """Count retained generation only when raw bytes match retained token decoding."""
    try:
        if any(
            record[key] != call[key]
            for key in (
                "case_id",
                "view_fingerprint",
                "harness_fingerprint",
                "model_fingerprint",
                "messages_fingerprint",
            )
        ):
            return False
        ids = record["generated_token_ids"]
        if (
            record.get("generation_returned") is not True
            or type(ids) is not list
            or not 1 <= len(ids) <= 192
            or any(type(item) is not int or item < 0 for item in ids)
            or record["generated_tokens"] != len(ids)
            or record["input_tokens"] != prompt["input_tokens"]
        ):
            return False
        ended = ids[-1] in EOS_IDS
        kwargs = {"skip_special_tokens": False, "clean_up_tokenization_spaces": False}
        return (
            tokenizer.decode(ids, **kwargs) == record["raw_response"]
            and tokenizer.decode(ids[:-1] if ended else ids, **kwargs) == record["json_response"]
            and record["generation_completed"] is ended
            and record["stop_reason"] == ("eos" if ended else "token_budget")
        )
    except (KeyError, TypeError, ValueError, OverflowError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", type=Path, default=HERE / "frozen")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    frozen = args.freeze.resolve()
    plan = json.loads((frozen / "run-plan.json").read_text())
    pin = (frozen / "run-plan.fingerprint").read_text().strip()
    if fingerprint(plan) != pin:
        raise ValueError("the frozen plan changed")
    for row in plan["artifacts"]:
        path = Path(row["path"])
        if path.stat().st_size != row["bytes"] or digest(path) != row["sha256"]:
            raise ValueError("frozen artifact changed before evaluation: " + path.name)
    protocol = json.loads((frozen / "protocol.json").read_text())
    settings = json.loads((frozen / "settings.json").read_text())
    inputs = json.loads((frozen / "inputs.json").read_text())
    messages = json.loads((frozen / "messages.json").read_text())
    validate_prepared_generation(inputs, messages, settings)
    manifest = json.loads(Path(protocol["manifest_path"]).read_text())
    manifest_pin = protocol["manifest_fingerprint"]
    originals = cognitive_autopsy_inputs(manifest, expected_fingerprint=manifest_pin)
    if inputs != prepare_generation_inputs(originals):
        raise ValueError("worker views differ from the frozen scorer projection")
    work = Path(protocol["work_path"])
    run = work / "runs" / plan["run_id"]
    inspection = inspect_document_run(run, expected_plan_fingerprint=pin)
    inspected = {row["attempt_id"]: row for row in inspection["attempts"]}
    model_path = Path(protocol["model_path"])
    argv = plan["attempts"][0]["argv"]
    acquisition = json.loads(Path(argv[argv.index("--acquisition") + 1]).read_text())
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    import sys

    from study import ROOT

    sys.path.insert(0, str(ROOT / "evaluation/results/granite-docling-500m-20261202"))
    from experiment import deny_new_network_sockets

    deny_new_network_sockets()
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        str(model_path), local_files_only=True, trust_remote_code=False
    )
    views = {row["case_id"]: row for row in inputs["test_views"]}
    prompts = {row["case_id"]: row for row in messages["cases"]}
    attempts, ledger, batches = [], [], []
    for index, identities in enumerate(settings["batches"]):
        folder = work / "outputs" / f"batch-{index}"
        supervisor = inspected[f"cognitive-generator-{index}"]
        process_path = run / f"cognitive-generator-{index}.result.json"
        process, process_error = REPLAY.read_receipt(process_path)
        execution_verified = (
            supervisor["execution_observed"] is True
            and supervisor["disposition"] in ("captured", "failed", "timed_out", "output_limited")
            and supervisor["result_sha256"] is not None
            and process is not None
            and process.get("result_fingerprint") == supervisor["result_sha256"]
            and fingerprint(
                {key: value for key, value in process.items() if key != "result_fingerprint"}
            )
            == supervisor["result_sha256"]
        )
        model, model_error = REPLAY.read_receipt(folder / "model.json")
        native, native_error = REPLAY.read_receipt(folder / "native-load-observation.json")
        native_sha = REPLAY.receipt_hash(folder / "native-load-observation.json")
        model_valid = model_matches(
            model, native, native_sha, acquisition, settings, digest(frozen / "settings.json")
        )
        summary, summary_error = REPLAY.read_receipt(folder / "summary.json")
        batches.append(
            {
                "batch": index,
                "supervisor": supervisor,
                "execution_verified": execution_verified,
                "model_identity_valid": model_valid,
                "model_identity": model,
                "summary": summary,
                "native_load_observation_sha256": native_sha,
                "receipt_errors": {
                    "process": process_error,
                    "model": model_error,
                    "native": native_error,
                    "summary": summary_error,
                },
            }
        )
        for case_id in identities:
            view, prompt = views[case_id], prompts[case_id]
            path, call_path = (
                folder / (case_id + ".json"),
                folder / (case_id + ".generation-started.json"),
            )
            record, record_error = REPLAY.read_receipt(path)
            call, call_error = REPLAY.read_receipt(call_path)
            call_verified = call_matches(
                call,
                view,
                prompt,
                model,
                execution_verified=execution_verified,
                model_valid=model_valid,
            )
            return_verified = bool(
                call_verified and return_replays(record, prompt, tokenizer, call=call)
            )
            state = (
                "timeout"
                if execution_verified and supervisor["disposition"] == "timed_out"
                else "failed"
            )
            answers, reason = [], "missing_worker_case_receipt"
            if record_error not in (None, "missing"):
                state, reason = "invalid", record_error
            elif supervisor["disposition"] == "invalid_record":
                state, reason = "invalid", "supervisor_record_invalid"
            if record is not None:
                state, answers, reason = REPLAY.admit_case(
                    record,
                    view,
                    prompt,
                    model,
                    tokenizer,
                    model_valid=model_valid,
                    execution_verified=execution_verified,
                )
                if state == "completed" and not (call_verified and return_verified):
                    state, answers, reason = (
                        "invalid",
                        [],
                        "generation call start or return is unverified",
                    )
            attempts.append(
                {
                    "case_id": case_id,
                    "view_fingerprint": view["view_fingerprint"],
                    "status": state,
                    "answers": answers,
                }
            )
            ledger.append(
                {
                    "batch": index,
                    "case_id": case_id,
                    "status": state,
                    "reason": reason,
                    "worker_case_sha256": REPLAY.receipt_hash(path),
                    "generation_call_started": call_verified,
                    "generation_start_sha256": REPLAY.receipt_hash(call_path),
                    "generation_start_error": call_error,
                    "generate_return_retained": return_verified,
                    "generation_seconds": record.get("generation_seconds") if record else None,
                    "generated_tokens": record.get("generated_tokens") if record else None,
                    "process_peak_rss_bytes": record.get("process_peak_rss_bytes")
                    if record
                    else None,
                }
            )
    if len(attempts) != 14 or len({row["case_id"] for row in attempts}) != 14:
        raise ValueError("complete frozen case denominators changed")
    execution_evidence = {
        "run_plan_fingerprint": pin,
        "case_ledger": ledger,
        "batch_ledger": batches,
        "run_inspection": inspection,
    }
    observations = {
        "schema_version": "cognitive-autopsy-observations-1.0",
        "provenance": {"kind": "supplied", "source_fingerprint": fingerprint(execution_evidence)},
        "attempts": attempts,
    }
    comparison = compare_cognitive_autopsy(
        manifest, observations, expected_fingerprint=manifest_pin
    )
    receipt = {
        "schema_version": "cognitive-autopsy-neural-execution-1.0",
        "manifest_fingerprint": manifest_pin,
        "execution_evidence_fingerprint": fingerprint(execution_evidence),
        "observations_fingerprint": fingerprint(observations),
        "evaluation_fingerprint": fingerprint(comparison),
        "planned_case_slots": 14,
        "authored_template_families": 1,
        "planned_worker_processes": len(settings["batches"]),
        "observed_process_invocations": sum(
            row["execution_observed"] is True for row in inspection["attempts"]
        ),
        "generation_calls_started": sum(row["generation_call_started"] for row in ledger),
        "generate_returns_retained": sum(row["generate_return_retained"] for row in ledger),
        "case_states": {
            state: sum(row["status"] == state for row in ledger)
            for state in ("completed", "invalid", "failed", "timeout", "abstained")
        },
        "clinical_cases": 0,
        "qualified_models": [],
        "clinical_qualification": "none",
        "limitations": protocol["limitations"],
    }
    args.output.mkdir(parents=True, exist_ok=False)
    for name, value in (
        ("execution-evidence.json", execution_evidence),
        ("observations.json", observations),
        ("evaluation.json", comparison),
        ("receipt.json", receipt),
    ):
        write(args.output / name, value)
    shutil.copytree(work / "runs", args.output / "runs")
    shutil.copytree(work / "outputs", args.output / "outputs")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
