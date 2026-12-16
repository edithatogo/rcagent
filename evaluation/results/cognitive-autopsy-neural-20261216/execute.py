"""Execute the pre-reviewed frozen plan once through the existing local runner."""

import argparse
import json
from pathlib import Path

from study import HERE, write

from tools.document_run import run_document_batch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", type=Path, default=HERE / "frozen")
    args = parser.parse_args()
    plan = json.loads((args.freeze / "run-plan.json").read_text())
    pin = (args.freeze / "run-plan.fingerprint").read_text().strip()
    protocol = json.loads((args.freeze / "protocol.json").read_text())
    work = Path(protocol["work_path"])
    inspection = run_document_batch(plan, expected_plan_fingerprint=pin, output_root=work / "runs")
    write(work / "execution.json", inspection)
    print(json.dumps(inspection, indent=2))


if __name__ == "__main__":
    main()
