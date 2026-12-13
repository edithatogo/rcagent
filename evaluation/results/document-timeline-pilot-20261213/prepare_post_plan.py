"""Bind retained raw model outputs to the already declared strict parser settings.

Missing inference output is listed separately and never silently omitted from
the six-case denominator. No parsing or model invocation occurs in preparation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.evidence_core import fingerprint

HERE = Path(__file__).resolve().parent


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            value.update(chunk)
    return value.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve()
    prior = json.loads((HERE / "run-plan.json").read_text())
    if fingerprint(prior) != (HERE / "run-plan.fingerprint").read_text().strip():
        raise RuntimeError("original run plan changed")
    prior_models = [entry for entry in prior["attempts"] if entry["id"].startswith("infer-")]
    interpreter = (work / ".post-venv/bin/python").resolve()
    files = [
        interpreter,
        HERE / "produce.py",
        HERE / "execute_plan.py",
        HERE / "prepare_post_plan.py",
        HERE / "run-plan.json",
        HERE / "protocol.json",
        ROOT / "evaluation/results/granite-docling-500m-20261202/experiment.py",
        work / "requirements-post.lock",
        work / "receipts/post-runtime-inventory.json",
    ]
    attempts = []
    missing = []
    for model in prior_models:
        case_id = model["id"].removeprefix("infer-")
        raw = work / "outputs" / model["id"] / "raw-doclang.txt"
        receipt = work / "outputs" / model["id"] / "receipt.json"
        if not raw.is_file() or not receipt.is_file():
            missing.append(
                {
                    "case_id": case_id,
                    "status": "not_invoked",
                    "reason": "missing_inference_raw_output_or_receipt",
                    "remains_in_case_denominator": True,
                }
            )
            continue
        files += [raw, receipt]
        env = dict(model["environment"])
        env["PYTHONPATH"] = str(work / ".post-venv/lib/python3.12/site-packages")
        attempts.append(
            {
                "id": "post-" + case_id,
                "argv": [
                    str(interpreter),
                    str(HERE / "produce.py"),
                    "post",
                    "--input",
                    str(raw),
                    "--input-sha256",
                    digest(raw),
                    "--output",
                    str(work / "outputs" / ("post-" + case_id)),
                ],
                "environment": env,
                "timeout_seconds": 30,
                "output_limit_bytes": 262_144,
            }
        )
    eligibility = {
        "schema_version": "document-pilot-post-eligibility-1.0",
        "planned_model_cases": len(prior_models),
        "post_attempts": len(attempts),
        "missing": missing,
        "model_rerun": False,
        "parser_settings_changed": False,
    }
    with (HERE / "post-eligibility.json").open("x") as stream:
        json.dump(eligibility, stream, indent=2)
        stream.write("\n")
    if not attempts:
        print(json.dumps(eligibility))
        return
    artifacts = [
        {
            "id": f"artifact-{index:02d}",
            "path": str(path),
            "sha256": digest(path),
            "bytes": path.stat().st_size,
        }
        for index, path in enumerate(files, 1)
    ]
    plan = {
        "schema_version": "document-run-plan-1.0",
        "privacy_mode": "generated-synthetic-only",
        "run_id": "document-timeline-post-20261213",
        "artifacts": artifacts,
        "attempts": attempts,
    }
    with (HERE / "post-run-plan.json").open("x") as stream:
        json.dump(plan, stream, indent=2)
        stream.write("\n")
    with (HERE / "post-run-plan.fingerprint").open("x") as stream:
        stream.write(fingerprint(plan) + "\n")
    print(json.dumps({**eligibility, "run_plan_fingerprint": fingerprint(plan)}))


if __name__ == "__main__":
    main()
