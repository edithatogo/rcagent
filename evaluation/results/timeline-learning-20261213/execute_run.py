"""Execute one reviewed plan; existing run identity is never resumed."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.document_run import run_document_batch

HERE = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    run_root = args.work / 'runs'
    run_root.mkdir(mode=0o700, exist_ok=False)
    plan = json.loads((HERE / 'run-plan.json').read_text())
    expected = (HERE / 'run-plan.fingerprint').read_text().strip()
    receipt = run_document_batch(plan, expected_plan_fingerprint=expected, output_root=run_root)
    with (args.work / 'execution.json').open('x') as stream:
        json.dump(receipt, stream, indent=2)
        stream.write('\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
