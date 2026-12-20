"""Replay both native arms, including the actual decoding adapter receipts."""

import argparse
import os
import shutil
import sys
from pathlib import Path

from study import (
    ARMS,
    GENERATION_REFERENCE,
    MANIFEST,
    ROOT,
    digest,
    previous_evaluator,
    read,
    reviewed_sources,
    write,
)

from tools.cognitive_autopsy_comparison import cognitive_autopsy_inputs, compare_cognitive_autopsy
from tools.cognitive_autopsy_constraints import (
    build_policy,
    call_binding,
    replay_receipt,
    validate_policy,
)
from tools.cognitive_autopsy_generation import (
    prepare_generation_inputs,
    validate_prepared_generation,
)
from tools.document_run import inspect_document_run
from tools.evidence_core import fingerprint

PREVIOUS = previous_evaluator()
REPLAY = PREVIOUS.REPLAY
GENERATION_CONFIG = read(GENERATION_REFERENCE)["generation_config"]


def replay_decoding(start, receipt, *, arm, policy, case, call, generated_ids):
    """Bind the separate adapter using its declared, self-field-free identity."""
    expected = call_binding(
        arm=arm,
        policy_fingerprint=policy["policy_fingerprint"],
        case=case,
        generation_started=call,
        generation_config=GENERATION_CONFIG,
    )
    if start != expected or receipt["call"] != start:
        raise ValueError("decoding start is not bound to the native call")
    replay_receipt(
        receipt,
        arm=arm,
        policy_fingerprint=policy["policy_fingerprint"],
        case=case,
        generation_started=call,
        generation_config=GENERATION_CONFIG,
        generated_ids=generated_ids,
    )


def evaluate_arm(frozen, output, tokenizer):
    plan, protocol = read(frozen / "run-plan.json"), read(frozen / "protocol.json")
    pin, arm = (frozen / "run-plan.fingerprint").read_text().strip(), protocol["decoding_arm"]
    if fingerprint(plan) != pin or arm not in ARMS:
        raise ValueError("frozen plan or arm changed")
    for row in plan["artifacts"]:
        path = Path(row["path"])
        if path.stat().st_size != row["bytes"] or digest(path) != row["sha256"]:
            raise ValueError("frozen artifact changed before evaluation: " + path.name)
    inputs, messages, settings, policy = [
        read(frozen / (name + ".json")) for name in ("inputs", "messages", "settings", "policy")
    ]
    validate_prepared_generation(inputs, messages, settings)
    cases = validate_policy(policy, inputs, messages, settings)
    replayed_policy = build_policy(
        inputs,
        messages,
        settings,
        encode=lambda text: tokenizer.encode(text, add_special_tokens=False),
        decode=lambda ids: tokenizer.decode(
            ids, skip_special_tokens=False, clean_up_tokenization_spaces=False
        ),
        special_token_ids=list(tokenizer.all_special_ids),
        vocabulary_size=read(Path(protocol["model_path"]) / "config.json")["text_config"][
            "vocab_size"
        ],
        generation_config=GENERATION_CONFIG,
    )
    if replayed_policy != policy:
        raise ValueError("the frozen answer language does not replay with the pinned tokenizer")
    manifest, manifest_pin = read(MANIFEST), protocol["manifest_fingerprint"]
    if inputs != prepare_generation_inputs(
        cognitive_autopsy_inputs(manifest, expected_fingerprint=manifest_pin)
    ):
        raise ValueError("worker views differ from the frozen scorer projection")
    work = Path(protocol["work_path"])
    run = work / "runs" / plan["run_id"]
    inspection = inspect_document_run(run, expected_plan_fingerprint=pin)
    inspected = {row["attempt_id"]: row for row in inspection["attempts"]}
    argv = plan["attempts"][0]["argv"]
    acquisition = read(Path(argv[argv.index("--acquisition") + 1]))
    views = {row["case_id"]: row for row in inputs["test_views"]}
    prompts = {row["case_id"]: row for row in messages["cases"]}
    attempts, ledger, batches = [], [], []
    for index, identities in enumerate(settings["batches"]):
        folder = work / "outputs" / f"batch-{index}"
        supervisor = inspected[f"cognitive-generator-{index}"]
        process, process_error = REPLAY.read_receipt(
            run / f"cognitive-generator-{index}.result.json"
        )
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
        model_valid = PREVIOUS.model_matches(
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
            path = folder / (case_id + ".json")
            call_path = folder / (case_id + ".generation-started.json")
            record, record_error = REPLAY.read_receipt(path)
            call, call_error = REPLAY.read_receipt(call_path)
            call_verified = PREVIOUS.call_matches(
                call,
                view,
                prompt,
                model,
                execution_verified=execution_verified,
                model_valid=model_valid,
            )
            return_verified = bool(
                call_verified and PREVIOUS.return_replays(record, prompt, tokenizer, call=call)
            )
            decoding_start, start_error = REPLAY.read_receipt(
                folder / (case_id + ".decoding-started.json")
            )
            decoding, decoding_error = REPLAY.read_receipt(folder / (case_id + ".decoding.json"))
            decoding_verified = False
            if return_verified:
                try:
                    replay_decoding(
                        decoding_start,
                        decoding,
                        arm=arm,
                        policy=policy,
                        case=cases[case_id],
                        call=call,
                        generated_ids=record["generated_token_ids"],
                    )
                    decoding_verified = True
                except (ValueError, KeyError, TypeError) as exc:
                    decoding_error = str(exc)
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
                if state == "completed" and not (
                    call_verified and return_verified and decoding_verified
                ):
                    state, answers, reason = (
                        "invalid",
                        [],
                        "native generation or decoding receipt is unverified",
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
                    "decoding_receipt_verified": decoding_verified,
                    "decoding_start_error": start_error,
                    "decoding_receipt_error": decoding_error,
                    "decoding_receipt_sha256": REPLAY.receipt_hash(
                        folder / (case_id + ".decoding.json")
                    ),
                    "generation_seconds": record.get("generation_seconds") if record else None,
                    "generated_tokens": record.get("generated_tokens") if record else None,
                    "process_peak_rss_bytes": record.get("process_peak_rss_bytes")
                    if record
                    else None,
                }
            )
    if len(attempts) != 14 or len({row["case_id"] for row in attempts}) != 14:
        raise ValueError("complete arm denominator changed")
    evidence = {
        "decoding_arm": arm,
        "run_plan_fingerprint": pin,
        "case_ledger": ledger,
        "batch_ledger": batches,
        "run_inspection": inspection,
    }
    observations = {
        "schema_version": "cognitive-autopsy-observations-1.0",
        "provenance": {"kind": "supplied", "source_fingerprint": fingerprint(evidence)},
        "attempts": attempts,
    }
    comparison = compare_cognitive_autopsy(
        manifest, observations, expected_fingerprint=manifest_pin
    )
    receipt = {
        "schema_version": "cognitive-autopsy-structured-execution-1.0",
        "decoding_arm": arm,
        "execution_evidence_fingerprint": fingerprint(evidence),
        "observations_fingerprint": fingerprint(observations),
        "evaluation_fingerprint": fingerprint(comparison),
        "planned_case_slots": 14,
        "authored_template_families": 1,
        "observed_process_invocations": sum(
            row["execution_observed"] is True for row in inspection["attempts"]
        ),
        "generation_calls_started": sum(row["generation_call_started"] for row in ledger),
        "generate_returns_retained": sum(row["generate_return_retained"] for row in ledger),
        "decoding_receipts_verified": sum(row["decoding_receipt_verified"] for row in ledger),
        "case_states": {
            state: sum(row["status"] == state for row in ledger)
            for state in ("completed", "invalid", "failed", "timeout", "abstained")
        },
        "clinical_cases": 0,
        "qualified_models": [],
        "clinical_qualification": "none",
        "limitations": protocol["limitations"],
    }
    output.mkdir(parents=True, exist_ok=False)
    for name, value in (
        ("execution-evidence", evidence),
        ("observations", observations),
        ("evaluation", comparison),
        ("receipt", receipt),
    ):
        write(output / (name + ".json"), value)
    shutil.copytree(work / "runs", output / "runs")
    shutil.copytree(work / "outputs", output / "outputs")
    return receipt, comparison, observations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    reviewed_sources()
    if args.output.exists():
        raise ValueError("evaluation output must have a new identity")
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    sys.path.insert(0, str(ROOT / "evaluation/results/granite-docling-500m-20261202"))
    from experiment import deny_new_network_sockets

    if len(list(Path("/proc/self/task").iterdir())) != 1:
        raise ValueError("replay requires an initially single-threaded process")
    deny_new_network_sockets()
    from transformers import AutoTokenizer

    protocol = read(args.freeze / "free/protocol.json")
    tokenizer = AutoTokenizer.from_pretrained(
        protocol["model_path"], local_files_only=True, trust_remote_code=False
    )
    results = {arm: evaluate_arm(args.freeze / arm, args.output / arm, tokenizer) for arm in ARMS}
    rules = results["free"][1]["scores"]["rules"]
    if rules != results["constrained"][1]["scores"]["rules"]:
        raise ValueError("the shared rules baseline changed between arms")
    paired = []
    for free, constrained in zip(
        results["free"][2]["attempts"], results["constrained"][2]["attempts"], strict=True
    ):
        if (
            free["case_id"] != constrained["case_id"]
            or free["view_fingerprint"] != constrained["view_fingerprint"]
        ):
            raise ValueError("matched candidate roster changed")
        paired.append(
            {
                "case_id": free["case_id"],
                "free_status": free["status"],
                "constrained_status": constrained["status"],
                "both_completed": free["status"] == constrained["status"] == "completed",
                "free_answers": free["answers"],
                "constrained_answers": constrained["answers"],
            }
        )
    summary = {
        "schema_version": "cognitive-autopsy-structured-matched-1.0",
        "planned_model_slots": 28,
        "distinct_authored_scenarios": 14,
        "authored_template_families": 1,
        "rules_baseline": rules,
        "arms": {
            arm: {
                "execution": row[0],
                "candidate": row[1]["scores"]["candidate"],
                "candidate_plus_symbolic": row[1]["scores"]["candidate_plus_symbolic"],
            }
            for arm, row in results.items()
        },
        "paired_cases": paired,
        "both_completed_pairs": sum(row["both_completed"] for row in paired),
        "qualified_models": [],
        "clinical_qualification": "none",
        "interpretation": "Validity is enforced by construction only in the constrained arm; semantic results remain a visible, one-family development measurement.",
    }
    write(args.output / "matched-summary.json", summary)
    print(summary)


if __name__ == "__main__":
    main()
