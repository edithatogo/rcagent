"""Run synthetic chart audits or inspect the pinned public blank reference locally."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Literal

from tools.json_shapes import is_array, is_object

from .audit import audit_columns, receipt_json
from .models import ChartContext, DocumentedEscalation, ObsChartReceipt, ResponseLevel
from .rules import QADDS_PROFILE, SAGO_PROFILE


def _string(value: object, label: str) -> str:
    if not isinstance(value, str) or not value or len(value) > 96:
        raise ValueError(f"{label} must be bounded non-empty text")
    return value


def _time(value: object) -> datetime | None:
    if value is None:
        return None
    raw = _string(value, "documented timestamp")
    try:
        result = datetime.fromisoformat(raw)
    except ValueError:
        raise ValueError("documented timestamp must be ISO 8601 with an explicit offset") from None
    if "T" not in raw or result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("documented timestamp must be ISO 8601 with an explicit offset")
    return result


def _response(value: object) -> ResponseLevel:
    if value in (
        "team_leader",
        "nurse_in_charge",
        "clinical_review",
        "senior_review",
        "rapid_response",
    ):
        # Explicit branches retain runtime validation without a schema cast.
        if value == "team_leader":
            return "team_leader"
        if value == "nurse_in_charge":
            return "nurse_in_charge"
        if value == "clinical_review":
            return "clinical_review"
        return "senior_review" if value == "senior_review" else "rapid_response"
    raise ValueError("unsupported documented response category")


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object keys are not admissible evidence")
        result[key] = value
    return result


def load_escalations(path: Path) -> tuple[DocumentedEscalation, ...]:
    """Bind every imported synthetic timestamp to the exact JSON bytes/record."""
    if not path.is_file():
        raise ValueError("escalation evidence must be a regular local JSON file")
    with path.open("rb") as handle:
        raw = handle.read(131073)
    if len(raw) > 131072:
        raise ValueError("synthetic escalation evidence exceeds the 128 KiB limit")
    value: object = json.loads(raw, object_pairs_hook=_unique_object)
    if not is_object(value) or set(value) != {"data_class", "records"}:
        raise ValueError("escalation document requires exactly data_class and records")
    if value["data_class"] != "generated_synthetic_only":
        raise ValueError("only declared generated synthetic escalation evidence is admitted")
    rows = value["records"]
    if not is_array(rows) or len(rows) > 128:
        raise ValueError("escalation records must be an array of at most 128 entries")
    source = hashlib.sha256(raw).hexdigest()
    documents: list[DocumentedEscalation] = []
    expected = {"evidence_id", "column_id", "response_level", "requested_at", "attended_at"}
    for index, row in enumerate(rows):
        if not is_object(row) or set(row) != expected:
            raise ValueError("escalation record fields do not match the strict input contract")
        documents.append(
            DocumentedEscalation(
                _string(row["evidence_id"], "evidence id"),
                _string(row["column_id"], "column id"),
                _response(row["response_level"]),
                source,
                _time(row["requested_at"]),
                _time(row["attended_at"]),
                f"json:records[{index}]",
            )
        )
    return tuple(documents)


def audit_image(
    image: Path,
    context: ChartContext,
    *,
    synthetic: bool,
    documents: tuple[DocumentedEscalation, ...] = (),
) -> ObsChartReceipt:
    # Optional native libraries are loaded only for explicit image execution.
    from .vision import extract_chart

    extracted = extract_chart(image, synthetic=synthetic)
    return audit_columns(
        extracted.columns,
        context,
        source_sha256=extracted.image_sha256,
        template_id=extracted.template_id,
        width=extracted.width,
        height=extracted.height,
        documented_escalations=documents,
        extraction_gaps=extracted.gaps,
        engine_versions=extracted.engine_versions,
    )


def _demo(
    directory: Path, profile: Literal["qadds", "sago"], *, synthetic: bool
) -> ObsChartReceipt:
    if not synthetic:
        raise ValueError("the synthetic pathway requires explicit --synthetic acknowledgement")
    from tests.fixtures.synthetic_obs_chart import generate_chart

    directory.mkdir(parents=True, exist_ok=True)
    image = directory / "synthetic-observation-chart.png"
    documents = directory / "synthetic-escalations.json"
    output = directory / "obs-chart-receipt.json"
    if any(path.exists() for path in (image, documents, output)):
        raise ValueError("demo outputs already exist; choose a fresh output directory")
    generate_chart(image)
    # These invented call records are independent inputs, not labels fed to OCR.
    documents.write_text(
        json.dumps(
            {
                "data_class": "generated_synthetic_only",
                "records": [
                    {
                        "evidence_id": "synthetic-review-c2",
                        "column_id": "c2",
                        "response_level": "clinical_review",
                        "requested_at": "2000-01-01T08:27:00+10:00",
                        "attended_at": "2000-01-01T08:50:00+10:00",
                    },
                    {
                        "evidence_id": "synthetic-rapid-c3",
                        "column_id": "c3",
                        "response_level": "rapid_response",
                        "requested_at": "2000-01-01T08:36:00+10:00",
                        "attended_at": "2000-01-01T08:40:00+10:00",
                    },
                ],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    context = ChartContext(
        QADDS_PROFILE if profile == "qadds" else SAGO_PROFILE,
        True,
        True,
        "default120" if profile == "qadds" else None,
    )
    receipt = audit_image(image, context, synthetic=True, documents=load_escalations(documents))
    output.write_text(receipt_json(receipt), encoding="utf-8")
    return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    demo = subparsers.add_parser("demo", help="generate and audit an original synthetic chart")
    demo.add_argument("--output-dir", type=Path, required=True)
    demo.add_argument("--profile", choices=("qadds", "sago"), default="qadds")
    demo.add_argument("--synthetic", action="store_true")
    audit = subparsers.add_parser(
        "audit", help="read the supported original synthetic PNG template"
    )
    audit.add_argument("--image", type=Path, required=True)
    audit.add_argument("--profile", choices=(QADDS_PROFILE, SAGO_PROFILE), required=True)
    audit.add_argument("--standard-adult-unmodified", action="store_true")
    audit.add_argument("--bp-reference", choices=("default120",))
    audit.add_argument("--escalations", type=Path)
    audit.add_argument("--output", type=Path)
    audit.add_argument("--synthetic", action="store_true")
    reference = subparsers.add_parser(
        "inspect-reference", help="verify the pinned public SAGO blank form's structure"
    )
    reference.add_argument("--pdf", type=Path, required=True)
    reference.add_argument("--output", type=Path, required=True)
    reference.add_argument("--public-reference", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            receipt = _demo(args.output_dir, args.profile, synthetic=args.synthetic)
            print(receipt_json(receipt), end="")
        elif args.command == "inspect-reference":
            if not args.public_reference:
                raise ValueError(
                    "the public-reference pathway requires explicit --public-reference acknowledgement"
                )
            from .sago_reference import inspect_sago_reference

            layout_receipt = inspect_sago_reference(args.pdf, public_reference=True)
            rendered_layout = layout_receipt.to_json()
            # This receipt describes a known blank source, with no clinical observations.
            with args.output.open("x", encoding="utf-8") as handle:
                handle.write(rendered_layout)
        else:
            if not args.synthetic:
                raise ValueError(
                    "the synthetic pathway requires explicit --synthetic acknowledgement"
                )
            documents = () if args.escalations is None else load_escalations(args.escalations)
            context = ChartContext(
                args.profile,
                args.standard_adult_unmodified,
                args.standard_adult_unmodified,
                args.bp_reference,
            )
            receipt = audit_image(args.image, context, synthetic=True, documents=documents)
            rendered = receipt_json(receipt)
            if args.output is None:
                print(rendered, end="")
            else:
                # Refuse to overwrite either evidence or an earlier receipt.
                with args.output.open("x", encoding="utf-8") as handle:
                    handle.write(rendered)
        return 0
    except ImportError:
        extra = "obs-chart-reference" if args.command == "inspect-reference" else "obs-chart"
        print(
            f"Optional runtime dependencies are unavailable; install the locked {extra} extra.",
            file=sys.stderr,
        )
    except OSError:
        print(
            "Local evidence could not be read or a new output could not be written.",
            file=sys.stderr,
        )
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
