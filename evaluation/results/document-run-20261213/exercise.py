"""Exercise four invented child outcomes in one new, private evidence root.

No model is loaded. The resulting plan contains absolute runtime paths; regenerate
it for a new local root instead of treating archived paths as portable commands.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def main() -> None:
    from tools.document_run import generation_measurement, run_document_batch
    from tools.evidence_core import fingerprint

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    args.output_root.mkdir(mode=0o700, parents=False, exist_ok=False)
    executable = Path(sys.executable).resolve()
    commands = [
        ("completed", "print('[Case ID] synthetic output')", 5, 4096),
        (
            "nonzero",
            "import sys; print('synthetic failure', file=sys.stderr); sys.exit(3)",
            5,
            4096,
        ),
        ("timeout", "import time; print('started', flush=True); time.sleep(2)", 0.1, 4096),
        ("output-limit", "print('x' * 16384)", 5, 256),
    ]
    plan = {
        "schema_version": "document-run-plan-1.0",
        "privacy_mode": "generated-synthetic-only",
        "run_id": "synthetic-run-20261213-01",
        "artifacts": [
            {
                "id": "python",
                "path": str(executable),
                "sha256": sha256(executable.read_bytes()).hexdigest(),
                "bytes": executable.stat().st_size,
            }
        ],
        "attempts": [
            {
                "id": name,
                "argv": [str(executable), "-c", script],
                "environment": {},
                "timeout_seconds": timeout,
                "output_limit_bytes": limit,
            }
            for name, script, timeout, limit in commands
        ],
    }
    plan_pin = fingerprint(plan)
    result = run_document_batch(
        plan,
        expected_plan_fingerprint=plan_pin,
        output_root=args.output_root,
    )
    repeat_refused = False
    try:
        run_document_batch(plan, expected_plan_fingerprint=plan_pin, output_root=args.output_root)
    except FileExistsError:
        repeat_refused = True
    timing = [
        {
            "input_class": name,
            "observation": generation_measurement(
                b"retained synthetic completion",
                generated_tokens=4,
                duration_seconds=value,
            ),
        }
        for name, value in (
            ("valid", 2.0),
            ("zero", 0),
            ("negative", -1),
            ("infinity", float("inf")),
            ("nan", float("nan")),
            ("rate_overflow", 5e-324),
        )
    ]
    summary = {
        "schema_version": "synthetic-document-run-exercise-1.0",
        "completed_at_utc": datetime.now(UTC).isoformat(),
        "inspection": result,
        "repeat_refused": repeat_refused,
        "timing_examples": timing,
        "new_model_runs": 0,
        "source_sha256": {
            relative: sha256((ROOT / relative).read_bytes()).hexdigest()
            for relative in (
                "tools/document_run.py",
                "tools/server_process.py",
                "tools/prospective_study_controller.py",
                "tools/prospective_server_session.py",
                "tools/prospective_observation_admission.py",
                "tools/evidence_core.py",
                "tools/json_shapes.py",
                "evaluation/results/document-run-20261213/exercise.py",
            )
        },
    }
    with (args.output_root / "exercise.json").open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(json.dumps({"attempts": result["attempts"], "repeat_refused": repeat_refused}))
    if not repeat_refused or not result["all_results_retained"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
