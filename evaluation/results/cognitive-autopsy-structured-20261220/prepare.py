"""Prepare two fresh source-bound plans before any generation, without tuning."""

import argparse
import importlib.metadata
import os
import sys
import sysconfig
from datetime import UTC, datetime
from pathlib import Path

from study import (
    ARMS,
    GENERATION_REFERENCE,
    HERE,
    HISTORICAL,
    MANIFEST,
    OLD,
    PROFILE,
    ROOT,
    digest,
    read,
    reviewed_sources,
    verify_historical_sources,
    write,
)

from tools.cognitive_autopsy_comparison import cognitive_autopsy_inputs
from tools.cognitive_autopsy_constraints import build_policy, validate_policy
from tools.cognitive_autopsy_generation import (
    generation_settings,
    messages_for_view,
    prepare_generation_inputs,
    validate_prepared_generation,
)
from tools.document_run import _plan
from tools.evidence_core import fingerprint


def prepared_inputs(model):
    """Replay previous reference-free inputs and independently tokenize them."""
    verify_historical_sources()
    inputs, messages, settings = [
        read(OLD / "frozen" / name) for name in ("inputs.json", "messages.json", "settings.json")
    ]
    pin = MANIFEST.with_suffix(".fingerprint").read_text().strip()
    views = cognitive_autopsy_inputs(read(MANIFEST), expected_fingerprint=pin)
    if inputs != prepare_generation_inputs(views) or settings != generation_settings(views):
        raise ValueError("the unchanged task projection/settings no longer replay")
    validate_prepared_generation(inputs, messages, settings)
    if len(views) != 14 or len({row["root_family_id"] for row in read(MANIFEST)["cases"]}) != 1:
        raise ValueError("the declared 14-slot, one-family fixture changed")
    if {name: importlib.metadata.version(name) for name in settings["runtime"]} != settings[
        "runtime"
    ]:
        raise ValueError("the pinned optional runtime changed")
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    sys.path.insert(0, str(ROOT / "evaluation/results/granite-docling-500m-20261202"))
    from experiment import deny_new_network_sockets

    if len(list(Path("/proc/self/task").iterdir())) != 1:
        raise ValueError("preparation requires an initially single-threaded process")
    deny_new_network_sockets()
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        str(model), local_files_only=True, trust_remote_code=False
    )
    for view, prompt in zip(inputs["test_views"], messages["cases"], strict=True):
        text = messages_for_view(view)
        ids = tokenizer.apply_chat_template(
            text, tokenize=True, add_generation_prompt=True, enable_thinking=False, return_dict=True
        )["input_ids"]
        if (
            prompt["case_id"] != view["case_id"]
            or prompt["messages"] != text
            or ids != prompt["input_token_ids"]
        ):
            raise ValueError("the complete prompt token sequence changed")
    policy = build_policy(
        inputs,
        messages,
        settings,
        encode=lambda text: tokenizer.encode(text, add_special_tokens=False),
        decode=lambda ids: tokenizer.decode(
            ids, skip_special_tokens=False, clean_up_tokenization_spaces=False
        ),
        special_token_ids=list(tokenizer.all_special_ids),
        vocabulary_size=read(model / "config.json")["text_config"]["vocab_size"],
        generation_config=read(GENERATION_REFERENCE)["generation_config"],
    )
    validate_policy(policy, inputs, messages, settings)
    return inputs, messages, settings, policy


def source_paths(frozen, acquisition, site):
    sources = [
        GENERATION_REFERENCE,
        PROFILE,
        MANIFEST,
        MANIFEST.with_suffix(".fingerprint"),
        HERE / "hosted.py",
        OLD / "setup/requirements.lock",
        acquisition,
        HERE / "setup/pre-execution-review.json",
        HERE / "setup/token-preflight.json",
        ROOT / ".github/workflows/cognitive-autopsy-structured.yml",
    ]
    sources += [
        HERE / name for name in ("study.py", "prepare.py", "execute.py", "evaluate.py", "worker.py")
    ]
    sources += [OLD / name for name in ("study.py", "evaluate.py", "worker.py")]
    sources += [
        HISTORICAL / name
        for name in (
            "common.py",
            "worker-native-v2.py",
            "evaluate-native-v2.py",
            "setup/acquisition.json",
        )
    ]
    sources += [ROOT / "evaluation/results/granite-docling-500m-20261202/experiment.py"]
    sources += [
        ROOT / "tools" / (name + ".py")
        for name in (
            "cognitive_autopsy_constraints",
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
        frozen / name
        for name in (
            "inputs.json",
            "messages.json",
            "settings.json",
            "policy.json",
            "protocol.json",
        )
    ]
    # The installed files must match the earlier runtime, plus the newly used
    # native logits processor; no inference from package version alone.
    runtime = {}
    for row in read(OLD / "frozen/run-plan.json")["artifacts"]:
        if "/site-packages/" in row["path"]:
            runtime[row["path"].split("/site-packages/", 1)[1]] = row["sha256"]
    runtime["transformers/generation/logits_process.py"] = (
        "5f8cbea6219b5be32994a1cedd96aba8a8f341b4d2df14a2df05fc48d3b89f5d"
    )
    for name, expected in runtime.items():
        path = site / name
        if digest(path) != expected:
            raise ValueError("installed native source differs: " + name)
        sources.append(path)
    return sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--preview", type=Path)
    parser.add_argument("--acquisition", type=Path)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--freeze", type=Path)
    args = parser.parse_args()
    model = args.model.resolve()
    if model.is_relative_to(ROOT):
        raise ValueError("model files must remain outside the repository")
    inputs, messages, settings, policy = prepared_inputs(model)
    preview = {
        "schema_version": "cognitive-autopsy-structured-token-preflight-1.0",
        "inputs_fingerprint": fingerprint(inputs),
        "messages_fingerprint": fingerprint(messages),
        "settings_fingerprint": fingerprint(settings),
        "policy_fingerprint": policy["policy_fingerprint"],
        "policy": policy,
        "case_slots_per_arm": 14,
        "decoding_arms": list(ARMS),
        "model_calls": 0,
        "model_weights_loaded": False,
    }
    if args.preview is not None:
        write(args.preview, preview)
        print("Token/policy preflight completed without model loading or calls.")
        return
    if args.acquisition is None or args.work is None or args.freeze is None:
        raise ValueError("full preparation requires acquisition, work and freeze")
    reviewed_sources()
    if preview != read(HERE / "setup/token-preflight.json"):
        raise ValueError("the independently reviewed token/policy preview changed")
    work, frozen = args.work.resolve(), args.freeze.resolve()
    if work.is_relative_to(ROOT) or work.exists() or frozen.exists():
        raise ValueError("execution and freeze identities must be new; work must be external")
    acquisition_path = args.acquisition.resolve()
    acquired, expected = read(acquisition_path), read(HISTORICAL / "setup/acquisition.json")
    keys = ("filename", "bytes", "sha256")
    if any(acquired[key] != expected[key] for key in ("repo_id", "revision", "license")) or [
        {key: row[key] for key in keys} for row in acquired["artifacts"]
    ] != [{key: row[key] for key in keys} for row in expected["artifacts"]]:
        raise ValueError("the acquired full model identity changed")
    if {path.name for path in model.iterdir()} != {
        row["filename"] for row in expected["artifacts"]
    }:
        raise ValueError("model directory must contain exactly the declared twelve artifacts")
    for row in expected["artifacts"]:
        path = model / row["filename"]
        if path.stat().st_size != row["bytes"] or digest(path) != row["sha256"]:
            raise ValueError("model artifact failed byte identity")
    frozen.mkdir(parents=True, mode=0o700)
    work.mkdir(parents=True, mode=0o700)
    # Keep fresh network acquisition observations separate from the stable
    # identity used by both hosted phases. No timestamps are rewritten.
    acquisition_path = frozen / "acquisition-identity.json"
    identity = {key: acquired[key] for key in ("repo_id", "revision", "license")}
    identity["artifacts"] = [{key: row[key] for key in keys} for row in acquired["artifacts"]]
    write(acquisition_path, identity)
    site, executable = Path(sysconfig.get_paths()["purelib"]), Path(sys.executable).resolve()
    plans = {}
    for arm in ARMS:
        arm_frozen, arm_work = frozen / arm, work / arm
        arm_frozen.mkdir(mode=0o700)
        arm_work.mkdir(mode=0o700)
        for name in ("runs", "outputs", "tmp", "hf-empty", "torch-empty"):
            (arm_work / name).mkdir(mode=0o700)
        for name, value in (
            ("inputs", inputs),
            ("messages", messages),
            ("settings", settings),
            ("policy", policy),
        ):
            write(arm_frozen / (name + ".json"), value)
        protocol = {
            "schema_version": "cognitive-autopsy-structured-protocol-1.0",
            "prepared_at_utc": datetime.now(UTC).isoformat(),
            "date": "2026-12-20",
            "date_basis": "Australia/Brisbane",
            "decoding_arm": arm,
            "source_base": "f303b46181f94a877c7814fdea365fee2c395801",
            "preparation_source_commit": os.environ.get("CA20_SOURCE_COMMIT"),
            "manifest_path": str(MANIFEST),
            "manifest_fingerprint": MANIFEST.with_suffix(".fingerprint").read_text().strip(),
            "work_path": str(arm_work),
            "model_path": str(model),
            "case_slots": 14,
            "authored_template_families": 1,
            "clinical_cases": 0,
            "held_out": False,
            "policy_fingerprint": policy["policy_fingerprint"],
            "attempt_policy": "Both plans frozen before calls; free then constrained; five sequential workers per arm, once each; no retry, repair, tuning or selection.",
            "model_execution_performed_at_freeze": False,
            "execution_location": "standard free public GitHub-hosted Ubuntu CPU runner",
            "limitations": [
                "One authored family with previously visible references; no independent-case or held-out estimate.",
                "Finite-language decoding enforces canonical multiple-choice syntax, not semantic correctness.",
                "D3-visible structured inputs are supplied; no raw-document extraction or clinical qualification.",
                "Fresh free baseline, fixed arm order and one run do not establish between-run variability.",
                "Source-bound receipts are not tamper-resistant attestation; sampled RSS is not hard containment.",
                "Unknown answers, invalid output and resource failures remain distinct; no output repair.",
            ],
        }
        write(arm_frozen / "protocol.json", protocol)
        paths = list(
            dict.fromkeys(
                [
                    executable,
                    *source_paths(arm_frozen, acquisition_path, site),
                    *(model / row["filename"] for row in acquired["artifacts"]),
                ]
            )
        )
        artifacts = [
            {
                "id": f"artifact-{i:02d}",
                "path": str(path),
                "bytes": path.stat().st_size,
                "sha256": digest(path),
            }
            for i, path in enumerate(paths)
        ]
        environment = {
            "DO_NOT_TRACK": "1",
            "HF_HOME": str(arm_work / "hf-empty"),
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
            "TMPDIR": str(arm_work / "tmp"),
            "TOKENIZERS_PARALLELISM": "false",
            "TORCH_HOME": str(arm_work / "torch-empty"),
            "TRANSFORMERS_OFFLINE": "1",
        }
        attempts = []
        for index in range(5):
            argv = [
                str(executable),
                str(HERE / "worker.py"),
                "--decoding-arm",
                arm,
                "--policy",
                str(arm_frozen / "policy.json"),
                "--batch",
                str(index),
            ]
            for name, path in (
                ("inputs", arm_frozen / "inputs.json"),
                ("messages", arm_frozen / "messages.json"),
                ("settings", arm_frozen / "settings.json"),
                ("model", model),
                ("acquisition", acquisition_path),
                ("native-profile", PROFILE),
                ("output", arm_work / "outputs" / f"batch-{index}"),
            ):
                argv.extend(["--" + name, str(path)])
            attempts.append(
                {
                    "id": f"cognitive-generator-{index}",
                    "argv": argv,
                    "environment": environment,
                    "timeout_seconds": 120,
                    "output_limit_bytes": 262144,
                }
            )
        plan = {
            "schema_version": "document-run-plan-1.0",
            "privacy_mode": "generated-synthetic-only",
            "run_id": "cognitive-autopsy-structured-20261220-" + arm,
            "artifacts": artifacts,
            "attempts": attempts,
        }
        _plan(plan, fingerprint(plan))
        write(arm_frozen / "run-plan.json", plan)
        with (arm_frozen / "run-plan.fingerprint").open("x") as stream:
            stream.write(fingerprint(plan) + "\n")
        plans[arm] = {
            "fingerprint": fingerprint(plan),
            "artifacts": len(artifacts),
            "case_slots": 14,
        }
    write(
        frozen / "matched-plans.json",
        {
            "plans": plans,
            "model_calls_at_freeze": 0,
            "total_planned_slots": 28,
            "independent_template_families": 1,
            "policy_fingerprint": policy["policy_fingerprint"],
        },
    )
    print(plans)


if __name__ == "__main__":
    main()
