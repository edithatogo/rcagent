"""Freeze one complete untuned D3 generation plan before model execution."""

import argparse
import importlib.metadata
import json
import os
import sys
import sysconfig
from datetime import UTC, datetime
from pathlib import Path

from study import GENERATION_REFERENCE, HERE, HISTORICAL, PREVIOUS, PROFILE, ROOT, digest, write

from tools.cognitive_autopsy_comparison import cognitive_autopsy_inputs
from tools.cognitive_autopsy_generation import (
    generation_settings,
    messages_for_view,
    prepare_generation_inputs,
    validate_prepared_generation,
)
from tools.evidence_core import fingerprint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "acquisition", "work"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--freeze", type=Path, default=HERE / "frozen")
    args = parser.parse_args()
    model, acquisition_path = args.model.resolve(), args.acquisition.resolve()
    work, frozen = args.work.resolve(), args.freeze.resolve()
    if work.is_relative_to(ROOT) or model.is_relative_to(ROOT):
        raise ValueError("model and execution workspace must remain outside the repository")
    if frozen.exists() or work.exists():
        raise ValueError("freeze and execution identities must be new")
    manifest = json.loads((PREVIOUS / "manifest.json").read_text())
    manifest_fp = (PREVIOUS / "manifest.fingerprint").read_text().strip()
    views = cognitive_autopsy_inputs(manifest, expected_fingerprint=manifest_fp)
    if len(views) != 14 or len({row["root_family_id"] for row in manifest["cases"]}) != 1:
        raise ValueError("the predeclared 14-slot, one-family fixture changed")
    inputs, settings = prepare_generation_inputs(views), generation_settings(views)
    runtime = {name: importlib.metadata.version(name) for name in settings["runtime"]}
    if runtime != settings["runtime"]:
        raise ValueError("the pinned optional CPU runtime is unavailable")
    acquisition = json.loads(acquisition_path.read_text())
    historical = json.loads((HISTORICAL / "setup/acquisition.json").read_text())
    if (acquisition["repo_id"], acquisition["revision"]) != (
        historical["repo_id"],
        historical["revision"],
    ):
        raise ValueError("the admitted public model identity changed")
    keys = ("filename", "bytes", "sha256")
    if [{key: row[key] for key in keys} for row in acquisition["artifacts"]] != [
        {key: row[key] for key in keys} for row in historical["artifacts"]
    ]:
        raise ValueError("model artifacts differ from the previously pinned public bundle")
    for row in acquisition["artifacts"]:
        path = model / row["filename"]
        if path.stat().st_size != row["bytes"] or digest(path) != row["sha256"]:
            raise ValueError("an acquired artifact failed byte identity")
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    sys.path.insert(0, str(ROOT / "evaluation/results/granite-docling-500m-20261202"))
    from experiment import deny_new_network_sockets

    deny_new_network_sockets()
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        str(model), local_files_only=True, trust_remote_code=False
    )
    prompts = []
    for view in inputs["test_views"]:
        messages = messages_for_view(view)
        ids = tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            enable_thinking=False,
            return_dict=True,
        )["input_ids"]
        if (
            type(ids) is not list
            or any(type(item) is not int for item in ids)
            or not 1 <= len(ids) <= settings["maximum_input_tokens"]
        ):
            raise ValueError("invalid or overlong complete token input; do not truncate")
        prompts.append(
            {
                "case_id": view["case_id"],
                "view_fingerprint": view["view_fingerprint"],
                "messages": messages,
                "messages_fingerprint": fingerprint(messages),
                "input_token_ids": ids,
                "input_token_ids_fingerprint": fingerprint(ids),
                "input_tokens": len(ids),
            }
        )
    messages = {"cases": prompts, "model_inference_performed": False}
    validate_prepared_generation(inputs, messages, settings)
    by_id = {row["case_id"]: row for row in prompts}
    hidden_same = by_id["c007"]["messages"] == by_id["c008"]["messages"]
    amendment_changes = by_id["c009"]["messages"] != by_id["c010"]["messages"]
    if not hidden_same or not amendment_changes:
        raise ValueError("hidden-outcome or visible-amendment input control failed")
    frozen.mkdir(parents=True, mode=0o700)
    work.mkdir(parents=True, mode=0o700)
    for name in ("runs", "outputs", "tmp", "hf-empty", "torch-empty"):
        (work / name).mkdir(mode=0o700)
    for name, value in (
        ("inputs.json", inputs),
        ("messages.json", messages),
        ("settings.json", settings),
    ):
        write(frozen / name, value)
    protocol = {
        "schema_version": "cognitive-autopsy-neural-protocol-1.0",
        "prepared_at_utc": datetime.now(UTC).isoformat(),
        "date": "2026-12-16",
        "date_basis": "Australia/Brisbane",
        "source_base": "4a75783e07dcca0cce030794386de2d88b5c92e4",
        "manifest_path": str(PREVIOUS / "manifest.json"),
        "manifest_fingerprint": manifest_fp,
        "case_slots": 14,
        "authored_template_families": 1,
        "clinical_cases": 0,
        "held_out": False,
        "reference_origin": "previously visible author-specified development fixture",
        "contrast": ["rules", "candidate", "candidate_plus_symbolic"],
        "attempt_policy": "Five sequential workers, at most three cases each, once per frozen plan; no retry, output repair, prompt tuning or outcome-based selection.",
        "fresh_case_status": "All14 slots use fresh observed status, including four formerly injected-failure slots.",
        "model_path": str(model),
        "work_path": str(work),
        "settings_sha256": digest(frozen / "settings.json"),
        "native_profile_sha256": digest(PROFILE),
        "token_counts": {row["case_id"]: row["input_tokens"] for row in prompts},
        "hidden_outcome_prompts_identical": hidden_same,
        "visible_amendment_changes_prompt": amendment_changes,
        "model_execution_performed_at_freeze": False,
        "limitations": [
            "One shared authored template family; no independent case or held-out accuracy estimate.",
            "Structured D3-visible evidence is supplied; no raw-document event discovery or clinical entailment.",
            "References were already visible during engineering; no prompt tuning after generation.",
            "Model hypotheses are not clinician reasoning, causality, findings or clinical qualification.",
            "Local source-bound receipts are not tamper-resistant attestation or a process sandbox.",
            "Memory is sampled, not hard-contained; target-device and packet-capture qualification are absent.",
            "Invalid/token-capped outputs are output-contract failures, not safe abstentions.",
        ],
    }
    write(frozen / "protocol.json", protocol)
    sources = [GENERATION_REFERENCE] + [
        HERE / name for name in ("study.py", "prepare.py", "execute.py", "evaluate.py", "worker.py")
    ]
    sources += [
        HISTORICAL / name for name in ("worker-native-v2.py", "common.py", "evaluate-native-v2.py")
    ]
    sources += [
        ROOT / "evaluation/results/granite-docling-500m-20261202/experiment.py",
        HISTORICAL / "setup/acquisition.json",
        HERE / "setup/requirements.lock",
        HERE / "replay_check.py",
        PROFILE,
        PREVIOUS / "manifest.json",
        PREVIOUS / "manifest.fingerprint",
        acquisition_path,
    ]
    sources += [
        ROOT / "tools" / (name + ".py")
        for name in (
            "cognitive_autopsy_generation",
            "cognitive_autopsy_comparison",
            "faw09_d2_timeline",
            "faw10_d3_decision_view",
            "faw07_d0_demo",
            "evidence_core",
            "json_shapes",
            "document_run",
            "server_process",
            "prospective_observation_admission",
            "prospective_server_session",
            "prospective_study_controller",
        )
    ]
    sources += [
        frozen / name for name in ("inputs.json", "messages.json", "settings.json", "protocol.json")
    ]
    site = Path(sysconfig.get_paths()["purelib"])
    sources += [
        site / name
        for name in (
            "transformers/models/qwen3_5/modeling_qwen3_5.py",
            "transformers/models/qwen3_5/configuration_qwen3_5.py",
            "transformers/integrations/hub_kernels.py",
            "transformers/modeling_utils.py",
            "transformers/generation/configuration_utils.py",
            "transformers/generation/utils.py",
            "transformers/tokenization_utils_base.py",
            "transformers/models/auto/tokenization_auto.py",
            "torch/__init__.py",
        )
    ]
    executable = Path(sys.executable).resolve()
    paths = list(
        dict.fromkeys(
            [executable, *sources, *(model / row["filename"] for row in acquisition["artifacts"])]
        )
    )
    artifacts = [
        {
            "id": f"artifact-{index:02d}",
            "path": str(path),
            "bytes": path.stat().st_size,
            "sha256": digest(path),
        }
        for index, path in enumerate(paths)
    ]
    environment = {
        "DO_NOT_TRACK": "1",
        "HF_HOME": str(work / "hf-empty"),
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "HF_HUB_OFFLINE": "1",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "MKL_NUM_THREADS": "4",
        "OMP_NUM_THREADS": "4",
        "OPENBLAS_NUM_THREADS": "4",
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": str(site),
        "TMPDIR": str(work / "tmp"),
        "TOKENIZERS_PARALLELISM": "false",
        "TORCH_HOME": str(work / "torch-empty"),
        "TRANSFORMERS_OFFLINE": "1",
    }
    attempts = [
        {
            "id": f"cognitive-generator-{index}",
            "argv": [
                str(executable),
                str(HERE / "worker.py"),
                "--batch",
                str(index),
                "--inputs",
                str(frozen / "inputs.json"),
                "--messages",
                str(frozen / "messages.json"),
                "--settings",
                str(frozen / "settings.json"),
                "--model",
                str(model),
                "--acquisition",
                str(acquisition_path),
                "--native-profile",
                str(PROFILE),
                "--output",
                str(work / "outputs" / f"batch-{index}"),
            ],
            "environment": environment,
            "timeout_seconds": 120,
            "output_limit_bytes": 262144,
        }
        for index, _ in enumerate(settings["batches"])
    ]
    plan = {
        "schema_version": "document-run-plan-1.0",
        "privacy_mode": "generated-synthetic-only",
        "run_id": "cognitive-autopsy-neural-20261216",
        "artifacts": artifacts,
        "attempts": attempts,
    }
    if len(artifacts) > 64 or len(attempts) != 5:
        raise ValueError("the source or process bounds differ from the declared study")
    write(frozen / "run-plan.json", plan)
    with (frozen / "run-plan.fingerprint").open("x") as stream:
        stream.write(fingerprint(plan) + "\n")
    print(
        json.dumps(
            {
                "run_plan_fingerprint": fingerprint(plan),
                "case_slots": 14,
                "maximum_input_tokens_observed": max(row["input_tokens"] for row in prompts),
                "artifact_count": len(artifacts),
                "model_calls": 0,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
