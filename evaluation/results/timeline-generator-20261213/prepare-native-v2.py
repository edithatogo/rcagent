"""Freeze the exact native-loader repair while retaining every original failure."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from copy import deepcopy
from pathlib import Path

from common import digest, write

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent
REPAIR = HERE / "repair-01"
ARM = "qwen35-08b-generator-native-v2"


def main() -> None:
    from tools.evidence_core import fingerprint
    from tools.timeline_comparison import comparison_inputs

    parser = argparse.ArgumentParser()
    parser.add_argument("--original-work", type=Path, required=True)
    args = parser.parse_args()
    original_work = args.original_work.resolve()
    work = original_work / "repair-01"
    original_plan = json.loads((HERE / "run-plan.json").read_text())
    original_plan_fp = (HERE / "run-plan.fingerprint").read_text().strip()
    if fingerprint(original_plan) != original_plan_fp:
        raise ValueError("original consumed plan changed")
    for row in original_plan["artifacts"]:
        path = Path(row["path"])
        if path.stat().st_size != row["bytes"] or digest(path) != row["sha256"]:
            raise ValueError("original frozen artifact changed")
    original_manifest = json.loads((HERE / "manifest.json").read_text())
    original_manifest_fp = (HERE / "manifest.fingerprint").read_text().strip()
    prior = json.loads((HERE / "observed/evaluation.json").read_text())
    if len(prior["attempt_ledger"]) != 60 or any(
        row["status"] != "failed" for row in prior["generator_case_ledger"]
    ):
        raise ValueError("original twelve generator failures were not retained")
    manifest = deepcopy(original_manifest)
    manifest["arms"].append(ARM)
    if comparison_inputs(manifest, expected_fingerprint=fingerprint(manifest)) != comparison_inputs(
        original_manifest, expected_fingerprint=original_manifest_fp
    ):
        raise ValueError("repair changed source views or case queries")
    write(REPAIR / "manifest.json", manifest)
    with (REPAIR / "manifest.fingerprint").open("x") as stream:
        stream.write(fingerprint(manifest) + "\n")
    (REPAIR / "inputs").mkdir(exist_ok=False)
    for name in ("test-views.json", "messages.json"):
        shutil.copyfile(HERE / "inputs" / name, REPAIR / "inputs" / name)
    settings = json.loads((HERE / "settings.json").read_text())
    original_settings = deepcopy(settings)
    settings["arm_id"] = ARM
    settings["native_load_profile_sha256"] = digest(REPAIR / "native-load-profile.json")
    settings["repair_of_plan_fingerprint"] = original_plan_fp
    if any(settings[key] != value for key, value in original_settings.items() if key != "arm_id"):
        raise ValueError("repair changed prompt, decoding, model or resource settings")
    write(REPAIR / "settings.json", settings)
    replacements = {
        HERE / "worker.py": HERE / "worker-native-v2.py",
        HERE / "prepare_run.py": HERE / "prepare-native-v2.py",
        HERE / "execute_run.py": HERE / "execute-native-v2.py",
        HERE / "evaluate.py": HERE / "evaluate-native-v2.py",
        HERE / "settings.json": REPAIR / "settings.json",
        HERE / "manifest.json": REPAIR / "manifest.json",
        HERE / "manifest.fingerprint": REPAIR / "manifest.fingerprint",
        HERE / "inputs/test-views.json": REPAIR / "inputs/test-views.json",
        HERE / "inputs/messages.json": REPAIR / "inputs/messages.json",
        ROOT / "evaluation/results/timeline-learning-20261213/observed/evaluation.json": HERE
        / "observed/evaluation.json",
        ROOT / "tests/fixtures/timeline-learning/manifest.json": HERE / "manifest.json",
    }
    paths = [
        replacements.get(Path(row["path"]), Path(row["path"])) for row in original_plan["artifacts"]
    ]
    paths += [
        REPAIR / "native-load-profile.json",
        REPAIR / "meta-architecture-review.json",
        HERE / "run-plan.json",
        HERE / "run-plan.fingerprint",
        HERE / "review-initial-failures.json",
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
    work.mkdir(exist_ok=False)
    for name in ("runs", "outputs", "tmp", "hf-empty", "torch-empty"):
        (work / name).mkdir(mode=0o700)
    attempts = []
    for index, original in enumerate(original_plan["attempts"]):
        attempt = deepcopy(original)
        attempt["id"] = f"native-generator-{index}"
        attempt["argv"] = [
            str(replacements.get(Path(value), Path(value)))
            if value.startswith("/") and Path(value) in replacements
            else value
            for value in original["argv"]
        ]
        output_index = attempt["argv"].index("--output") + 1
        attempt["argv"][output_index] = str(work / "outputs" / f"batch-{index}")
        attempt["argv"].extend(["--native-profile", str(REPAIR / "native-load-profile.json")])
        for key in ("HF_HOME", "TORCH_HOME", "TMPDIR"):
            attempt["environment"][key] = str(work / Path(attempt["environment"][key]).name)
        attempts.append(attempt)
    plan = {
        "schema_version": "document-run-plan-1.0",
        "privacy_mode": "generated-synthetic-only",
        "run_id": "timeline-generator-native-v2-20261213",
        "artifacts": artifacts,
        "attempts": attempts,
    }
    write(REPAIR / "run-plan.json", plan)
    with (REPAIR / "run-plan.fingerprint").open("x") as stream:
        stream.write(fingerprint(plan) + "\n")
    original_protocol = json.loads((HERE / "protocol.json").read_text())
    write(
        REPAIR / "protocol.json",
        {
            "schema_version": "timeline-generator-runtime-repair-protocol-1.0",
            "status": "prepared_before_repaired_case_execution",
            "exploratory_extension": True,
            "repair_of_consumed_plan": original_plan_fp,
            "original_manifest_fingerprint": original_manifest_fp,
            "extended_manifest_fingerprint": fingerprint(manifest),
            "run_plan_fingerprint": fingerprint(plan),
            "prior_five_arm_result_sha256": digest(HERE / "observed/evaluation.json"),
            "native_load_profile_sha256": settings["native_load_profile_sha256"],
            "repair_reason": "Original publisher-total guard counted15 MTP checkpoint tensors omitted by the pinned native runtime. Admit only the separately audited473 exact names/shapes totaling852985920 elements, with unchanged CPU/dtype checks and verified tied LM-head alias. Native MTP/speculative decoding is not used.",
            "unchanged": [
                "model checkpoint and revision",
                "source views and evidence IDs",
                "prompt messages and token IDs",
                "greedy nonthinking decoding and accepted EOS tokens",
                "input/output token caps",
                "threads, timeout and sampled RSS guard",
                "strict JSON parser and exact scorer",
            ],
            "setup_correction": "Create private external runs directory before invoking the existing exclusive runner; preserve the initial controller setup error separately.",
            "new_arm": ARM,
            "new_worker_processes": 4,
            "generator_worker_processes_across_run_plans": 8,
            "new_case_arm_slots": 12,
            "generator_case_arm_slots_across_run_plans": 24,
            "prior_ledger_rows_reused": 60,
            "combined_case_arm_rows": 72,
            "earlier_generated_case_outputs": 0,
            "no_prompt_model_or_decoding_tuning": True,
            "attempt_policy": "Each of four new sequential process identities is executed once. Earlier four process and twelve case failures remain in the six-arm ledger. Retain missing, invalid and timed-out outcomes; no retry in this repaired plan.",
            "call_accounting": "Persist a case-specific generation-started receipt immediately before generate; retain returned tokens and responses separately. Planned slots, observed process invocation and observed generate calls are different counts.",
            "resource_limits": settings["resource_limits"],
            "limitations": original_protocol["limitations"]
            + [
                "Two distinct executable plans are retained, including four original native-load failures; this is an engineering runtime repair before any generator case outputs existed.",
                "The public checkpoint includes MTP tensors ignored by this native loader; only the exact ordinary autoregressive parameter set is used.",
            ],
        },
    )
    print(
        json.dumps(
            {
                "repair_plan_fingerprint": fingerprint(plan),
                "manifest_fingerprint": fingerprint(manifest),
                "artifacts": len(artifacts),
                "combined_case_arm_rows": 72,
                "work": str(work),
            }
        )
    )


if __name__ == "__main__":
    main()
