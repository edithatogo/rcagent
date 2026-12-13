"""Execute the single frozen generator run through the exclusive runner."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from common import write

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent / "repair-01"


def main() -> None:
    from tools.document_run import run_document_batch

    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads((HERE / "run-plan.json").read_text())
    frozen = (HERE / "run-plan.fingerprint").read_text().strip()
    inspection = run_document_batch(
        plan, expected_plan_fingerprint=frozen, output_root=args.work / "runs"
    )
    write(args.work / "execution.json", inspection)
    print(json.dumps(inspection, indent=2))


if __name__ == "__main__":
    main()
