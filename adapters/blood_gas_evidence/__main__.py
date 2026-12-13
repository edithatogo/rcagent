"""Local synthetic-only blood-gas extraction, physical verification and evaluation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from adapters.blood_gas_evidence.adapter import extract_receipt, read_receipt
from adapters.blood_gas_evidence.clock_review import (
    ClockReviewReceipt,
    build_clock_review,
    read_clock_review,
    verify_clock_review,
)
from adapters.blood_gas_evidence.contracts import (
    BloodGasEvidenceReceipt,
    Context,
    strict_json_loads,
)
from adapters.blood_gas_evidence.document import extract_document_receipt, read_document_receipt
from adapters.blood_gas_evidence.evidence import verify_evidence_bundle


def _context(path: Path) -> Context:
    with path.open("rb") as stream:
        encoded = stream.read(16_385)
    if len(encoded) > 16_384:
        raise ValueError("context exceeds 16 KiB")
    return Context.from_dict(strict_json_loads(encoded))


def _write(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def _summary(receipt: BloodGasEvidenceReceipt) -> dict[str, object]:
    return {
        "receipt_sha256": receipt["receipt_sha256"],
        "confidence": receipt["confidence"],
        "review_required": True,
        "timeline_status": receipt["timeline"]["status"],
    }


def _clock_review_summary(receipt: ClockReviewReceipt) -> dict[str, object]:
    return {
        "receipt_sha256": receipt["receipt_sha256"],
        "parent_receipt_sha256": receipt["blood_gas"]["receipt_sha256"],
        "proposal_status": receipt["normalisation"]["status"],
        "comparison_basis": receipt["comparison_basis"],
        "confidence": receipt["blood_gas"]["confidence"],
        "review_required": True,
        "timeline_status": receipt["timeline"]["status"],
    }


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
    validate.add_argument(
        "--source", type=Path, help="Original image for physical bundle verification"
    )
    validate.add_argument(
        "--evidence-dir", type=Path, help="Retained processed.png and ocr.tsv directory"
    )
    review_clock = commands.add_parser(
        "review-clock", help="Create a separate lexical clock review around a retained receipt"
    )
    review_clock.add_argument("parent_receipt", type=Path)
    review_clock.add_argument("--output", required=True, type=Path)
    validate_clock = commands.add_parser(
        "validate-clock-review", help="Replay a clock review, optionally checking physical evidence"
    )
    validate_clock.add_argument("review", type=Path)
    validate_clock.add_argument(
        "--source-sha256", metavar="HEX", help="Independently retained original crop SHA-256"
    )
    validate_clock.add_argument(
        "--parent-receipt-sha256",
        metavar="HEX",
        help="Independently retained canonical parent receipt digest",
    )
    validate_clock.add_argument(
        "--source", type=Path, help="Original crop image for physical bundle verification"
    )
    validate_clock.add_argument(
        "--evidence-dir", type=Path, help="Retained processed.png and ocr.tsv directory"
    )
    document = commands.add_parser(
        "extract-document", help="Extract one explicitly selected PNG/PDF crop"
    )
    document.add_argument("document", type=Path)
    document.add_argument("--context", required=True, type=Path)
    document.add_argument("--page-index", required=True, type=int, help="Zero-based page index")
    document.add_argument("--render-scale", required=True, type=float)
    document.add_argument(
        "--crop", required=True, nargs=4, type=int, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM")
    )
    document.add_argument("--output", required=True, type=Path)
    document.add_argument(
        "--evidence-dir", type=Path, help="New directory for page, crop and OCR sidecars"
    )
    verify_document = commands.add_parser(
        "validate-document", help="Verify a document receipt against actual files"
    )
    verify_document.add_argument("receipt", type=Path)
    verify_document.add_argument("--source", required=True, type=Path)
    verify_document.add_argument("--evidence-dir", required=True, type=Path)
    verify_document.add_argument(
        "--source-sha256", help="Independently retained original document SHA-256"
    )
    evaluate = commands.add_parser(
        "evaluate", help="Execute every case in a frozen synthetic OCR manifest"
    )
    evaluate.add_argument("manifest", type=Path)
    evaluate.add_argument(
        "--output", required=True, type=Path, help="New directory for all executions and scores"
    )
    args = parser.parse_args(argv)
    try:
        if args.command == "review-clock":
            output = Path(args.output)
            if output.exists() or output.is_symlink():
                raise ValueError("output already exists; choose a new receipt path")
            parent_path = Path(args.parent_receipt)
            if parent_path.is_symlink() or not parent_path.is_file():
                raise ValueError("parent receipt must be an existing regular file, not a link")
            review = build_clock_review(read_receipt(parent_path))
            _write(output, review)
            summary = _clock_review_summary(review)
            summary["verification"] = "receipt_only"
        elif args.command == "validate-clock-review":
            if (args.source is None) != (args.evidence_dir is None):
                raise ValueError("physical verification requires both --source and --evidence-dir")
            review = read_clock_review(
                Path(args.review),
                expected_source_sha256=args.source_sha256,
                expected_parent_receipt_sha256=args.parent_receipt_sha256,
            )
            if args.source is not None:
                review = verify_clock_review(
                    review,
                    source_path=Path(args.source),
                    evidence_directory=Path(args.evidence_dir),
                    expected_source_sha256=args.source_sha256,
                    expected_parent_receipt_sha256=args.parent_receipt_sha256,
                )
            summary = _clock_review_summary(review)
            summary["verification"] = (
                "physical_bundle" if args.source is not None else "receipt_only"
            )
        elif args.command in ("extract", "extract-document"):
            context = _context(Path(args.context))
            output = Path(args.output)
            if output.exists() or output.is_symlink():
                raise ValueError("output already exists; choose a new receipt path")
            evidence_directory = (
                Path(args.evidence_dir)
                if args.evidence_dir is not None
                else output.with_suffix(".evidence")
            )
            if args.command == "extract-document":
                selected = extract_document_receipt(
                    Path(args.document),
                    context,
                    page_index=args.page_index,
                    render_scale=args.render_scale,
                    crop_bbox=(args.crop[0], args.crop[1], args.crop[2], args.crop[3]),
                    evidence_directory=evidence_directory,
                )
                _write(output, selected)
                summary = _summary(selected["blood_gas"])
                summary["document_receipt_sha256"] = selected["receipt_sha256"]
            else:
                receipt = extract_receipt(
                    Path(args.image), context, evidence_directory=evidence_directory
                )
                _write(output, receipt)
                summary = _summary(receipt)
        elif args.command == "validate":
            if (args.source is None) != (args.evidence_dir is None):
                raise ValueError("physical verification requires both --source and --evidence-dir")
            receipt = read_receipt(Path(args.receipt), expected_source_sha256=args.source_sha256)
            if args.source is not None:
                receipt = verify_evidence_bundle(
                    receipt,
                    source_path=Path(args.source),
                    evidence_directory=Path(args.evidence_dir),
                    expected_source_sha256=args.source_sha256,
                )
            summary = _summary(receipt)
            summary["verification"] = (
                "physical_bundle" if args.source is not None else "receipt_only"
            )
        elif args.command == "validate-document":
            selected = read_document_receipt(
                Path(args.receipt),
                source_path=Path(args.source),
                evidence_directory=Path(args.evidence_dir),
                expected_document_sha256=args.source_sha256,
            )
            summary = _summary(selected["blood_gas"])
            summary["document_receipt_sha256"] = selected["receipt_sha256"]
            summary["verification"] = "document_page_crop_and_ocr"
        else:
            from adapters.blood_gas_evidence.evaluation import run_evaluation

            report = run_evaluation(Path(args.manifest), Path(args.output))
            summary = {
                "output_directory": str(args.output),
                "evaluation_id": report["evaluation_id"],
                "evaluation_receipt_sha256": report["receipt_sha256"],
                "metrics": report["metrics"],
                "clinical_qualification": False,
            }
        print(json.dumps(summary, allow_nan=False))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
