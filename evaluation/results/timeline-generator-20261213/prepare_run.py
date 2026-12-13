"""Prepare a distinct exploratory extension without changing historical inputs."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import shutil
import sys
from copy import deepcopy
from pathlib import Path

from common import ARM, EOS_IDS, PAD_ID, PROMPT, REVISION, digest, messages_for_view, write

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent
PREVIOUS = ROOT / "evaluation/results/timeline-learning-20261213"
FIXTURE = ROOT / "tests/fixtures/timeline-learning"
RUNTIME = ROOT.parent / "timeline-pilot-work-20261213/venv"


def main() -> None:
    from tools.evidence_core import fingerprint
    from tools.timeline_comparison import comparison_inputs

    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve()
    original = json.loads((FIXTURE / "manifest.json").read_text())
    original_fp = (FIXTURE / "manifest.fingerprint").read_text().strip()
    original_views = comparison_inputs(original, expected_fingerprint=original_fp)
    manifest = deepcopy(original)
    manifest["arms"].append(ARM)
    views = comparison_inputs(manifest, expected_fingerprint=fingerprint(manifest))
    if views != original_views:
        raise ValueError("exploratory extension changed original test views")
    write(HERE / "manifest.json", manifest)
    with (HERE / "manifest.fingerprint").open("x") as stream:
        stream.write(fingerprint(manifest) + "\n")
    inputs = json.loads((PREVIOUS / "inputs/test-views.json").read_text())
    stripped = [
        {key: value for key, value in row.items() if key != "candidates"}
        for row in inputs["test_views"]
    ]
    if stripped != original_views or len(stripped) != 12:
        raise ValueError("supplied clock candidate views differ from historical views")
    (HERE / "inputs").mkdir(exist_ok=False)
    shutil.copyfile(PREVIOUS / "inputs/test-views.json", HERE / "inputs/test-views.json")
    for name in ("acquisition-start.json", "acquisition.json", "publisher-api.json"):
        shutil.copyfile(work / name, HERE / "setup" / name)
    runtime = {
        name: importlib.metadata.version(name)
        for name in ("torch", "transformers", "tokenizers", "safetensors", "psutil")
    }
    settings = {
        "schema_version": "timeline-generator-settings-1.0",
        "repo_id": "Qwen/Qwen3.5-0.8B",
        "revision": REVISION,
        "arm_id": ARM,
        "prompt": PROMPT,
        "dtype": "bfloat16",
        "device": "cpu",
        "attention": "eager",
        "quantisation": "none",
        "training_performed": False,
        "vision_input": False,
        "enable_thinking": False,
        "do_sample": False,
        "num_beams": 1,
        "max_new_tokens": 192,
        "maximum_input_tokens": 2048,
        "terminal_eos_required": True,
        "terminal_eos_ids": list(EOS_IDS),
        "tokenizer_eos_token_id": 248046,
        "tokenizer_pad_token_id": PAD_ID,
        "batches": [
            [row["case_id"] for row in inputs["test_views"][index : index + 3]]
            for index in range(0, 12, 3)
        ],
        "runtime": runtime,
        "resource_limits": {
            "threads": 4,
            "worker_timeout_seconds": 120,
            "rss_bytes": 4_831_838_208,
            "rss_sampling_seconds": 0.05,
            "minimum_host_available_bytes": 4 * 1024**3,
            "hard_memory_containment": False,
        },
    }
    write(HERE / "settings.json", settings)
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        str(work / "model"), local_files_only=True, trust_remote_code=False
    )
    prompts = []
    for view in inputs["test_views"]:
        messages = messages_for_view(view)
        encoded = tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            enable_thinking=False,
            return_dict=True,
        )
        ids = encoded["input_ids"]
        if type(ids) is not list or any(type(item) is not int for item in ids) or len(ids) > 2048:
            raise ValueError("prepared prompt exceeds frozen input budget")
        prompts.append(
            {
                "case_id": view["case_id"],
                "view_fingerprint": view["view_fingerprint"],
                "messages": messages,
                "messages_fingerprint": fingerprint(messages),
                "input_token_ids_fingerprint": fingerprint(ids),
                "input_tokens": len(ids),
            }
        )
    write(HERE / "inputs/messages.json", {"cases": prompts, "model_inference_performed": False})
    site = RUNTIME / "lib/python3.12/site-packages"
    reviewed = (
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
    write(
        HERE / "setup/loader-review.json",
        {
            "scope": "Targeted native loader, CPU fallback and generation configuration source review; not full upstream security qualification.",
            "native_architecture": "Qwen3_5ForConditionalGeneration",
            "no_custom_model_repository_code": True,
            "no_new_runtime_framework": True,
            "hub_kernels": "Explicitly disabled. Installed hub wrapper falls back to torch implementations when optional FLA/causal-conv1d packages are absent.",
            "network": "Reuses reviewed libseccomp denial of socket/socketpair/connect before model import, with local_files_only and offline flags.",
            "model_inputs": "Text-only prompts; full native multimodal checkpoint loaded. No image/video inference.",
            "parameter_count_publisher": 873_438_784,
            "runtime": runtime,
            "source_files": [{"path": name, "sha256": digest(site / name)} for name in reviewed],
        },
    )
    write(
        HERE / "setup/runtime-inventory.json",
        {
            "python": sys.version,
            "executable": str(Path(sys.executable).resolve()),
            "packages": sorted(
                [
                    {"name": row.metadata["Name"], "version": row.version}
                    for row in importlib.metadata.distributions()
                ],
                key=lambda row: row["name"].lower(),
            ),
            "cpu_bfloat16_flag_observed": "avx512_bf16" in Path("/proc/cpuinfo").read_text(),
            "cpu_model": next(
                line.split(":", 1)[1].strip()
                for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")
            ),
            "required_lock": str(PREVIOUS / "requirements.lock"),
            "required_lock_sha256": digest(PREVIOUS / "requirements.lock"),
        },
    )
    acquisition = json.loads((work / "acquisition.json").read_text())
    paths = [
        Path(sys.executable).resolve(),
        *(
            HERE / name
            for name in (
                "worker.py",
                "common.py",
                "prepare_run.py",
                "execute_run.py",
                "evaluate.py",
                "settings.json",
                "manifest.json",
                "manifest.fingerprint",
                "inputs/test-views.json",
                "inputs/messages.json",
                "setup/loader-review.json",
                "setup/runtime-inventory.json",
                "setup/acquisition.json",
                "setup/publisher-api.json",
            )
        ),
        PREVIOUS / "requirements.lock",
        PREVIOUS / "observed/evaluation.json",
        FIXTURE / "manifest.json",
        work / "acquisition.json",
        ROOT / "evaluation/results/granite-docling-500m-20261202/experiment.py",
        *(site / name for name in reviewed),
        *(work / "model" / row["filename"] for row in acquisition["artifacts"]),
        *(
            ROOT / "tools" / name
            for name in (
                "document_run.py",
                "server_process.py",
                "evidence_core.py",
                "timeline_comparison.py",
                "faw07_d0_demo.py",
                "json_shapes.py",
            )
        ),
    ]
    paths = list(dict.fromkeys(path.resolve() for path in paths))
    artifacts = [
        {
            "id": f"artifact-{index:02d}",
            "path": str(path),
            "bytes": path.stat().st_size,
            "sha256": digest(path),
        }
        for index, path in enumerate(paths)
    ]
    for name in ("outputs", "tmp", "hf-empty", "torch-empty"):
        (work / name).mkdir(exist_ok=True)
    environment = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "PYTHONPATH": str(site),
        "PYTHONNOUSERSITE": "1",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "DO_NOT_TRACK": "1",
        "TOKENIZERS_PARALLELISM": "false",
        "OMP_NUM_THREADS": "4",
        "MKL_NUM_THREADS": "4",
        "OPENBLAS_NUM_THREADS": "4",
        "PYTHONHASHSEED": "0",
        "HF_HOME": str(work / "hf-empty"),
        "TORCH_HOME": str(work / "torch-empty"),
        "TMPDIR": str(work / "tmp"),
    }
    attempts = [
        {
            "id": f"generator-{index}",
            "argv": [
                str(Path(sys.executable).resolve()),
                str(HERE / "worker.py"),
                "--batch",
                str(index),
                "--inputs",
                str(HERE / "inputs/test-views.json"),
                "--messages",
                str(HERE / "inputs/messages.json"),
                "--settings",
                str(HERE / "settings.json"),
                "--model",
                str(work / "model"),
                "--acquisition",
                str(work / "acquisition.json"),
                "--output",
                str(work / "outputs" / f"batch-{index}"),
            ],
            "environment": environment,
            "timeout_seconds": 120,
            "output_limit_bytes": 262144,
        }
        for index in range(4)
    ]
    plan = {
        "schema_version": "document-run-plan-1.0",
        "privacy_mode": "generated-synthetic-only",
        "run_id": "timeline-generator-pilot-20261213",
        "artifacts": artifacts,
        "attempts": attempts,
    }
    write(HERE / "run-plan.json", plan)
    with (HERE / "run-plan.fingerprint").open("x") as stream:
        stream.write(fingerprint(plan) + "\n")
    write(
        HERE / "protocol.json",
        {
            "schema_version": "timeline-generator-protocol-1.0",
            "status": "prepared_before_generator_execution",
            "exploratory_extension": True,
            "reason": "The historical four-arm development result already exists; this is an explicitly new fifth generator arm, not a preregistered five-arm superiority test.",
            "original_manifest_fingerprint": original_fp,
            "extended_manifest_fingerprint": fingerprint(manifest),
            "run_plan_fingerprint": fingerprint(plan),
            "original_views_identical": True,
            "historical_four_arm_result_sha256": digest(PREVIOUS / "observed/evaluation.json"),
            "new_worker_processes": 4,
            "new_case_arm_attempts": 12,
            "combined_case_arm_attempts": 60,
            "trial_count": 1,
            "no_retry_or_tuning_after_outcomes": True,
            "admission": "Require terminal EOS and strict JSON shape, duplicate-key rejection and supplied clock witness IDs. Remove only terminal EOS for decoding, never repair malformed output. Existing scorer judges values and evidence correctness.",
            "failure_accounting": "Every case retained; missing cases inherit timeout when the supervisor reports a deadline, otherwise failure. Invalid raw output remains visible and receives no repaired predictions.",
            "decode_policy": "Greedy, nonthinking, 192 maximum output tokens; this is not a reproduction of publisher sampling-based benchmarks.",
            "resource_limits": settings["resource_limits"],
            "limitations": [
                "Visible synthetic development only; supplied clock witnesses, not event discovery.",
                "Authored templates and fixed 09/10/11 role-hour values can confound results.",
                "Negated/planned timestamps are assertion attributes, not proof of occurrence.",
                "A single untuned generator and four sequential three-case worker processes; no calibration or tuning.",
                "No clinical, independent-family, frontier, consumer-laptop or hosted-Actions qualification.",
            ],
        },
    )
    print(
        json.dumps(
            {
                "plan_fingerprint": fingerprint(plan),
                "manifest_fingerprint": fingerprint(manifest),
                "artifacts": len(artifacts),
                "input_tokens": [row["input_tokens"] for row in prompts],
            }
        )
    )


if __name__ == "__main__":
    main()
