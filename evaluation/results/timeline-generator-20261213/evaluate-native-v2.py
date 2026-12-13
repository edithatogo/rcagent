"""Extend the original ledger with every frozen generator case, including failures."""

from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from pathlib import Path

from common import (
    EOS_IDS,
    REVISION,
    digest,
    parse_predictions,
    reject_constant,
    unique_object,
    write,
)

ARM = "qwen35-08b-generator-native-v2"
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent / "repair-01"
PREVIOUS = ROOT / "evaluation/results/timeline-generator-20261213"
FIXTURE = PREVIOUS


def read_receipt(path: Path) -> tuple[dict | None, str | None]:
    """Keep missing, partial and malformed worker records in the denominator."""
    try:
        if not path.exists():
            return None, "missing"
        if path.stat().st_size > 1_048_576:
            raise ValueError("receipt exceeds byte bound")
        value = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
        if type(value) is not dict:
            raise ValueError("receipt must be an object")
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
        return value, None
    except (OSError, ValueError, UnicodeError, RecursionError) as exc:
        return None, f"malformed: {type(exc).__name__}: {str(exc)[:512]}"


def receipt_hash(path: Path) -> str | None:
    try:
        return digest(path)
    except OSError:
        return None


def admit_case(
    record: dict,
    view: dict,
    prompt: dict,
    model: dict | None,
    tokenizer: object,
    *,
    model_valid: bool,
    execution_verified: bool,
) -> tuple[str, list[dict], str | None]:
    """Bind supplied output to validated execution, identity and exact decoding."""
    try:
        if (
            not execution_verified
            or not model_valid
            or model is None
            or record["case_id"] != view["case_id"]
            or record["view_fingerprint"] != view["view_fingerprint"]
            or record["harness_fingerprint"] != view["harness_fingerprint"]
            or record["model_fingerprint"] != model["model_fingerprint"]
            or record["messages_fingerprint"] != prompt["messages_fingerprint"]
        ):
            raise ValueError("supervisor execution or case/model/message identity is unverified")
        state = record["status"]
        if state not in ("completed", "invalid", "failed"):
            raise ValueError("unexpected worker case state")
        reason = record.get("error")
        if state == "completed" or record.get("generation_returned") is True:
            token_ids = record["generated_token_ids"]
            if (
                type(token_ids) is not list
                or not 1 <= len(token_ids) <= 192
                or any(type(item) is not int or item < 0 for item in token_ids)
                or record["generated_tokens"] != len(token_ids)
                or record["input_tokens"] != prompt["input_tokens"]
            ):
                raise ValueError("generated token or input length identity differs")
            ended = token_ids[-1] in EOS_IDS
            raw = tokenizer.decode(
                token_ids, skip_special_tokens=False, clean_up_tokenization_spaces=False
            )
            payload = tokenizer.decode(
                token_ids[:-1] if ended else token_ids,
                skip_special_tokens=False,
                clean_up_tokenization_spaces=False,
            )
            if (
                raw != record["raw_response"]
                or payload != record["json_response"]
                or record["generation_completed"] is not ended
                or record["stop_reason"] != ("eos" if ended else "token_budget")
            ):
                raise ValueError("recorded response differs from exact retained-token decoding")
        if state == "completed":
            if not ended:
                raise ValueError("generator did not finish with terminal EOS")
            predictions = parse_predictions(payload, view)
            if predictions != record["predictions"]:
                raise ValueError("worker parser output differs from exact replay")
            return state, predictions, reason
        if record["predictions"] != []:
            raise ValueError("noncompleted worker record contains predictions")
        return state, [], reason
    except (ValueError, KeyError, TypeError, OverflowError) as exc:
        return "invalid", [], f"{type(exc).__name__}: {exc}"


def main() -> None:
    from tools.document_run import inspect_document_run
    from tools.evidence_core import fingerprint
    from tools.timeline_comparison import compare_timeline_attempts, comparison_inputs

    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    protocol = json.loads((HERE / "protocol.json").read_text())
    plan = json.loads((HERE / "run-plan.json").read_text())
    settings = json.loads((HERE / "settings.json").read_text())
    plan_fp = (HERE / "run-plan.fingerprint").read_text().strip()
    if fingerprint(plan) != plan_fp or protocol["run_plan_fingerprint"] != plan_fp:
        raise ValueError("plan identity changed")
    for artifact in plan["artifacts"]:
        path = Path(artifact["path"])
        if path.stat().st_size != artifact["bytes"] or digest(path) != artifact["sha256"]:
            raise ValueError("frozen artifact changed before scoring")
    run = args.work / "runs" / plan["run_id"]
    inspection = inspect_document_run(run, expected_plan_fingerprint=plan_fp)
    inspected = {row["attempt_id"]: row for row in inspection["attempts"]}
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        str(args.work.parent / "model"), local_files_only=True, trust_remote_code=False
    )
    original = json.loads((FIXTURE / "manifest.json").read_text())
    manifest = json.loads((HERE / "manifest.json").read_text())
    frozen = (HERE / "manifest.fingerprint").read_text().strip()
    previous = json.loads((PREVIOUS / "observed/evaluation.json").read_text())
    if digest(PREVIOUS / "observed/evaluation.json") != protocol["prior_five_arm_result_sha256"]:
        raise ValueError("historical result changed")
    original_fp = protocol["original_manifest_fingerprint"]
    original_views = comparison_inputs(original, expected_fingerprint=original_fp)
    if comparison_inputs(manifest, expected_fingerprint=frozen) != original_views:
        raise ValueError("extended input views changed")
    expected_extension = deepcopy(original)
    expected_extension["arms"].append(ARM)
    if expected_extension != manifest:
        raise ValueError("manifest differs beyond adding the declared generator arm")
    old_attempts = previous["attempt_ledger"]
    if (
        previous["manifest_fingerprint"] != original_fp
        or len(old_attempts) != 60
        or compare_timeline_attempts(original, old_attempts, expected_fingerprint=original_fp)
        != previous["comparison"]
    ):
        raise ValueError("historical ledger failed exact score reproduction")
    inputs = json.loads((HERE / "inputs/test-views.json").read_text())
    prompts = {
        row["case_id"]: row
        for row in json.loads((HERE / "inputs/messages.json").read_text())["cases"]
    }
    views = {row["case_id"]: row for row in inputs["test_views"]}
    attempts = list(old_attempts)
    case_ledger = []
    batches = []
    for index, identities in enumerate(settings["batches"]):
        folder = args.work / "outputs" / f"batch-{index}"
        process_path = run / f"native-generator-{index}.result.json"
        process, process_error = read_receipt(process_path)
        supervisor = inspected[f"native-generator-{index}"]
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
        summary_path = folder / "summary.json"
        summary, summary_error = read_receipt(summary_path)
        model_path = folder / "model.json"
        model, model_error = read_receipt(model_path)
        native_path = folder / "native-load-observation.json"
        native_observation, native_error = read_receipt(native_path)
        model_valid = (
            type(model) is dict
            and model.get("model_fingerprint")
            == fingerprint(
                {key: value for key, value in model.items() if key != "model_fingerprint"}
            )
            and model.get("revision") == REVISION
            and model.get("settings_sha256") == digest(HERE / "settings.json")
            and model.get("repo_id") == "Qwen/Qwen3.5-0.8B"
            and model.get("native_profile_sha256") == settings["native_load_profile_sha256"]
            and native_observation is not None
            and model.get("native_load_observation_sha256") == receipt_hash(native_path)
            and native_observation.get("observed_parameter_count") == 852_985_920
            and native_observation.get("observed_unique_parameter_tensors") == 473
        )
        batches.append(
            {
                "batch": index,
                "process_result_sha256": receipt_hash(process_path),
                "summary": summary,
                "model_identity": model,
                "model_identity_valid": model_valid,
                "supervisor": supervisor,
                "execution_verified": execution_verified,
                "native_load_observation_sha256": receipt_hash(native_path),
                "native_observation_error": native_error,
                "receipt_errors": {
                    "process": process_error,
                    "summary": summary_error,
                    "model": model_error,
                },
            }
        )
        for case_id in identities:
            view = views[case_id]
            path = folder / (case_id + ".json")
            record, record_error = read_receipt(path)
            call_path = folder / (case_id + ".generation-started.json")
            call, call_error = read_receipt(call_path)
            call_verified = (
                execution_verified
                and model_valid
                and call is not None
                and call.get("case_id") == case_id
                and call.get("view_fingerprint") == view["view_fingerprint"]
                and call.get("harness_fingerprint") == view["harness_fingerprint"]
                and call.get("model_fingerprint") == model["model_fingerprint"]
                and call.get("messages_fingerprint") == prompts[case_id]["messages_fingerprint"]
                and call.get("input_tokens") == prompts[case_id]["input_tokens"]
                and call.get("maximum_new_tokens") == 192
            )
            capture = process.get("capture") if type(process) is dict else None
            capture_error = capture.get("error") if type(capture) is dict else None
            state = (
                "timeout"
                if execution_verified and supervisor["disposition"] == "timed_out"
                else "failed"
            )
            predictions = []
            reason = "missing_worker_case_receipt"
            if record_error not in (None, "missing"):
                state, reason = "invalid", record_error
            elif supervisor["disposition"] == "invalid_record":
                state, reason = "invalid", "supervisor_record_invalid"
            if record is not None:
                state, predictions, reason = admit_case(
                    record,
                    view,
                    prompts[case_id],
                    model,
                    tokenizer,
                    model_valid=model_valid,
                    execution_verified=execution_verified,
                )
                if state == "completed" and not call_verified:
                    state, predictions, reason = (
                        "invalid",
                        [],
                        "generation call start is unverified",
                    )
            attempt = {
                "arm_id": ARM,
                "case_id": case_id,
                "view_fingerprint": view["view_fingerprint"],
                "harness_fingerprint": view["harness_fingerprint"],
                "status": state,
                "predictions": predictions,
            }
            attempts.append(attempt)
            case_ledger.append(
                {
                    "batch": index,
                    "case_id": case_id,
                    "status": state,
                    "reason": reason,
                    "capture_error": capture_error,
                    "worker_case_sha256": receipt_hash(path),
                    "generation_call_started": call_verified,
                    "generation_start_sha256": receipt_hash(call_path),
                    "generation_start_error": call_error,
                    "generate_return_retained": bool(
                        call_verified and record and record.get("generation_returned") is True
                    ),
                    "generation_seconds": record.get("generation_seconds") if record else None,
                    "generated_tokens": record.get("generated_tokens") if record else None,
                    "process_peak_rss_bytes": record.get("process_peak_rss_bytes")
                    if record
                    else None,
                }
            )
    if (
        len(attempts) != 72
        or len(case_ledger) != 12
        or len({row["case_id"] for row in case_ledger}) != 12
    ):
        raise ValueError("frozen case/arm denominators changed")
    comparison = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    result = {
        "schema_version": "timeline-generator-native-repair-result-1.0",
        "exploratory_extension": True,
        "manifest_fingerprint": frozen,
        "run_plan_fingerprint": plan_fp,
        "historical_result_sha256": protocol["prior_five_arm_result_sha256"],
        "historical_attempts_reused_without_rerun": 60,
        "new_case_arm_attempts": 12,
        "original_generator_failed_case_slots": 12,
        "generator_case_slots_across_runs": 24,
        "planned_generator_worker_processes_across_runs": 8,
        "observed_generator_process_invocations_across_runs": sum(
            row["execution_observed"] is True for row in previous["run_inspection"]["attempts"]
        )
        + sum(row["execution_observed"] is True for row in inspection["attempts"]),
        "new_generation_calls_started": sum(row["generation_call_started"] for row in case_ledger),
        "new_generate_returns_retained": sum(
            row["generate_return_retained"] for row in case_ledger
        ),
        "actual_case_arm_attempts": len(attempts),
        "attempt_ledger": attempts,
        "generator_case_ledger": case_ledger,
        "generator_batches": batches,
        "run_inspection": inspection,
        "comparison": comparison,
        "limitations": protocol["limitations"]
        + [
            "Malformed or token-capped generator outputs are invalid, not successful abstentions. Their raw output remains available; a zero scored overclaim count in invalid cases does not establish safe abstention.",
            "The original four methods and all twelve generator native-load guard failures are retained as distinct arms; only the evidenced native MTP identity guard and setup handling were repaired. Prompt, model and decoding did not change.",
        ],
    }
    write(args.output, result)
    print(
        json.dumps(
            {
                "attempts": len(attempts),
                "new_case_states": {
                    state: sum(row["status"] == state for row in case_ledger)
                    for state in ("completed", "invalid", "failed", "timeout")
                },
                "comparison": comparison,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
