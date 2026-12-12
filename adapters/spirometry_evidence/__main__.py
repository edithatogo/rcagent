"""Analyse an explicitly synthetic report using a declared layout; never diagnose."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .configuration import parse_layout, parse_ocr, read_configuration
from .pipeline import build_receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Generated-synthetic PNG or PDF")
    parser.add_argument("--layout", type=Path, required=True, help="Explicit versioned layout JSON")
    parser.add_argument(
        "--age-years", type=float, required=True, help="Invented age for quality rules"
    )
    parser.add_argument("--generated-synthetic", action="store_true", required=True)
    parser.add_argument(
        "--output", type=Path, required=True, help="New receipt JSON; existing files are refused"
    )
    parser.add_argument(
        "--ocr-config", type=Path, help="Optional pinned local Tesseract configuration JSON"
    )
    args = parser.parse_args(argv)
    try:
        layout = parse_layout(read_configuration(args.layout))
        ocr = parse_ocr(read_configuration(args.ocr_config)) if args.ocr_config else None
        receipt = build_receipt(
            args.input,
            layout,
            age_years=args.age_years,
            data_class="generated_synthetic",
            ocr=ocr,
        )
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(receipt.to_json())
    except (OSError, ValueError):
        # Source text, names and paths are excluded from ordinary error output.
        print(
            json.dumps(
                {
                    "status": "not_completed",
                    "reason": "invalid_or_unavailable_input_configuration_or_output",
                }
            )
        )
        return 2
    print(
        json.dumps(
            {
                "status": "synthetic_receipt_written",
                "receipt_sha256": receipt.receipt_sha256,
                "clinical_qualification": "none",
            }
        )
    )
    return 0


if __name__ == "__main__":  # pragma: no cover - thin entry point; main is exercised directly
    raise SystemExit(main())
