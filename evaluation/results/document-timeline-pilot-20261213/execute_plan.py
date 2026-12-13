"""Run the externally pinned document-run plan once; retain each planned outcome."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.document_run import run_document_batch


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--expected-fingerprint", required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    result = run_document_batch(
        json.loads(args.plan.read_text()),
        expected_plan_fingerprint=args.expected_fingerprint,
        output_root=args.output_root,
    )
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
