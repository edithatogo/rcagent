"""Bind authored inputs, installed runtimes and pinned weights before execution.

This preparation never imports torch or invokes either extraction producer.
Use only in a new work directory; the caller reviews and commits the resulting
plan and separately held fingerprint before execute_plan.py is invoked.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.evidence_core import fingerprint

HERE = Path(__file__).resolve().parent
FIXTURE = ROOT / "tests/fixtures/document-timeline-pilot"
LEGACY = ROOT / "evaluation/results/granite-docling-500m-20261202"


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            result.update(chunk)
    return result.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve()
    authoring = json.loads((FIXTURE / "authoring.json").read_text())
    acquisition = json.loads((work / "receipts/artifacts.json").read_text())
    if acquisition["failure"] is not None or len(acquisition["files"]) != 7:
        raise RuntimeError("incomplete artifact acquisition")
    # Exact site-packages paths are explicit to avoid a symlink executable in
    # document_run's file-integrity contract. No user environment is inherited.
    native_python = (ROOT / ".venv/bin/python").resolve()
    model_python = (work / ".venv/bin/python").resolve()
    native_site = ROOT / ".venv/lib/python3.15/site-packages"
    model_site = work / ".venv/lib/python3.12/site-packages"
    files = [
        native_python,
        model_python,
        HERE / "produce.py",
        HERE / "evaluate.py",
        HERE / "setup/device.json",
        ROOT / "tools/doclang_projection.py",
        ROOT / "tools/document_grounding.py",
        ROOT / "tools/timeline_linkage.py",
        ROOT / "tools/faw07_d0_demo.py",
        ROOT / "tools/faw09_d2_clock.py",
        ROOT / "tools/faw09_d2_timeline.py",
        ROOT / "tools/evidence_core.py",
        ROOT / "tools/json_shapes.py",
        HERE / "inspect_runtime.py",
        HERE / "execute_plan.py",
        HERE / "prepare_plan.py",
        LEGACY / "experiment.py",
        work / "receipts/artifacts.json",
        work / "requirements.lock",
        work / "requirements-post.lock",
        ROOT / "uv.lock",
        FIXTURE / "reference.json",
        FIXTURE / "authoring.json",
        work / "receipts/runtime-inventory.json",
        work / "receipts/post-runtime-inventory.json",
        work / "receipts/native-runtime.json",
    ]
    files += [work / "model" / entry["filename"] for entry in acquisition["files"]]
    files += [FIXTURE / row[kind]["path"] for row in authoring["files"] for kind in ("pdf", "png")]
    artifacts = [
        {
            "id": f"artifact-{index:02d}",
            "path": str(path),
            "sha256": digest(path),
            "bytes": path.stat().st_size,
        }
        for index, path in enumerate(files, 1)
    ]
    common_env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "DO_NOT_TRACK": "1",
        "HF_HUB_DISABLE_XET": "1",
        "USE_HUB_KERNELS": "0",
        "TOKENIZERS_PARALLELISM": "false",
        "OMP_NUM_THREADS": "4",
        "MKL_NUM_THREADS": "4",
        "OPENBLAS_NUM_THREADS": "4",
        "NUMEXPR_NUM_THREADS": "4",
        "PYTHONHASHSEED": "0",
        "PYTHONNOUSERSITE": "1",
        "HF_HOME": str(work / "hf-empty"),
        "TORCH_HOME": str(work / "torch-empty"),
        "TMPDIR": str(work / "tmp"),
    }
    attempts = []
    for row in authoring["files"]:
        for mode, kind, python, site in (
            ("native", "pdf", native_python, native_site),
            ("infer", "png", model_python, model_site),
        ):
            identity = mode + "-" + row["case_id"]
            argv = [
                str(python),
                str(HERE / "produce.py"),
                mode,
                "--input",
                str(FIXTURE / row[kind]["path"]),
                "--input-sha256",
                row[kind]["sha256"],
                "--output",
                str(work / "outputs" / identity),
            ]
            if mode == "infer":
                argv += [
                    "--model",
                    str(work / "model"),
                    "--artifacts",
                    str(work / "receipts/artifacts.json"),
                ]
            attempts.append(
                {
                    "id": identity,
                    "argv": argv,
                    "environment": {**common_env, "PYTHONPATH": str(site)},
                    "timeout_seconds": 120,
                    "output_limit_bytes": 262_144,
                }
            )
    plan = {
        "schema_version": "document-run-plan-1.0",
        "privacy_mode": "generated-synthetic-only",
        "run_id": "document-timeline-pilot-20261213",
        "artifacts": artifacts,
        "attempts": attempts,
    }
    with (HERE / "run-plan.json").open("x") as stream:
        json.dump(plan, stream, indent=2)
        stream.write("\n")
    with (HERE / "run-plan.fingerprint").open("x") as stream:
        stream.write(fingerprint(plan) + "\n")
    protocol = {
        "schema_version": "document-timeline-pilot-protocol-1.0",
        "reference_sha256": authoring["reference_sha256"],
        "run_plan_fingerprint": fingerprint(plan),
        "attempts": 12,
        "cases": 6,
        "families": 1,
        "arms": ["native-pdfium", "granite-docling-v2-500m"],
        "model": {
            "id": acquisition["repo_id"],
            "revision": acquisition["revision"],
            "dtype": "float32",
            "quantisation": "none",
            "device": "cpu",
            "runtime": {"python": "3.12.16", "transformers": "5.23.0", "torch": "2.14.1+cpu"},
            "prompt": "<doclang>",
            "max_new_tokens": 512,
            "greedy": True,
            "processor": {
                "fine_route": False,
                "min_patches": 1,
                "max_patches": 1,
                "dense_max_patches": 0,
            },
            "input_frame": [1024, 1024],
            "model_tile": [512, 512],
            "transform": "full-page bicubic resize, no crop/padding/rotation",
            "threads": 4,
        },
        "postprocessor": {
            "docling-core": "2.109.0",
            "doclang": "0.10.1",
            "terminal_token_removal": "exactly one terminal <|end_of_text|>",
            "xml_repair": False,
            "byte_limit": 16384,
            "depth_limit": 16,
            "element_limit": 256,
        },
        "downstream_view": "Replace every run of Unicode whitespace with one ASCII space; strip ends; no other repair. Retain raw text and fresh view hashes/spans.",
        "evaluation": {
            "known_targets": "Exact actor, assertion and event/recording/availability clock literals in frozen reference; null targets remain unknown.",
            "loss": "Paired change in correctly recovered known target count, denominator fixed before execution; retain every missing/rejected/truncated/failed output.",
            "unknown": "Report answered unknown slots separately; never count abstention as recovered known information.",
            "transcription": "Exact paragraph-view equality and character edit distance, separately from target recovery.",
            "order": "Sixth page has left-column then right-column authored order; no post-output rearrangement or repair.",
            "not_scored": [
                "clinical truth",
                "policy applicability",
                "recipient reading/entitlement",
                "generalisation",
                "model ranking",
            ],
        },
        "resources": {
            "per_attempt_timeout_seconds": 120,
            "model_sampled_rss_ceiling_bytes": 5368709120,
            "available_memory_reserve_bytes": 1073741824,
            "memory_poll_seconds": 0.2,
            "memory_control": "in-process watchdog, not hard memory isolation",
            "peak_rss": "POSIX getrusage process maximum on this Linux container",
            "coldness": "new process for each attempt; model/page integrity hashing warms OS file cache",
            "repeated_trials": 1,
            "target_laptop_or_actions": False,
        },
        "source_authoring": "All visible invented pages share one style family. One source-authoring API failure was corrected before any extraction; retained separately.",
        "post_output_tuning": False,
        "model_executed_before_freeze": False,
        "environment": {
            "system": platform.system(),
            "machine": platform.machine(),
            "core_python": platform.python_version(),
        },
        "status": "awaiting_independent_review_and_git_freeze_before_execution",
    }
    with (HERE / "protocol.json").open("x") as stream:
        json.dump(protocol, stream, indent=2)
        stream.write("\n")
    print(
        json.dumps(
            {
                "run_plan_fingerprint": fingerprint(plan),
                "artifact_count": len(artifacts),
                "planned_attempts": len(attempts),
                "model_executed": False,
            }
        )
    )


if __name__ == "__main__":
    main()
