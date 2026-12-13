"""Local synthetic-only blood-gas extraction and receipt replay."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from adapters.blood_gas_evidence.adapter import extract_receipt, read_receipt
from adapters.blood_gas_evidence.contracts import Context, strict_json_loads


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    extract = commands.add_parser("extract", help="Extract a cropped synthetic image locally")
    extract.add_argument("image", type=Path)
    extract.add_argument("--context", required=True, type=Path)
    extract.add_argument("--output", required=True, type=Path)
    extract.add_argument(
        "--evidence-dir",
        type=Path,
        help="New directory for processed.png and original ocr.tsv; defaults beside the receipt",
    )
    validate = commands.add_parser("validate", help="Recompute a retained receipt")
    validate.add_argument("receipt", type=Path)
    validate.add_argument("--source-sha256", help="Independently retained original image SHA-256")
    args = parser.parse_args(argv)
    try:
        if args.command == "extract":
            context_path = Path(args.context)
            with context_path.open("rb") as stream:
                encoded = stream.read(16_385)
            if len(encoded) > 16_384:
                raise ValueError("context exceeds 16 KiB")
            context = Context.from_dict(strict_json_loads(encoded))
            output = Path(args.output)
            if output.exists():
                raise ValueError("output already exists; choose a new receipt path")
            evidence_directory = (
                Path(args.evidence_dir)
                if args.evidence_dir is not None
                else output.with_suffix(".evidence")
            )
            receipt = extract_receipt(
                Path(args.image), context, evidence_directory=evidence_directory
            )
            with output.open("x", encoding="utf-8") as stream:
                stream.write(
                    json.dumps(receipt, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
                )
        else:
            receipt = read_receipt(Path(args.receipt), expected_source_sha256=args.source_sha256)
        print(
            json.dumps(
                {
                    "receipt_sha256": receipt["receipt_sha256"],
                    "confidence": receipt["confidence"],
                    "review_required": True,
                    "timeline_status": receipt["timeline"]["status"],
                }
            )
        )
    except (OSError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
