"""Reproduce the selected public training-shard inventory in its optional runtime.

This is the frozen acquisition script, not a core or clinical-data entry point.
The externally held plan SHA binds the exact shard, source files and runtime.
All output paths are new; an interrupted directory must be retained separately.
"""

from __future__ import annotations

import argparse
import csv
import importlib.metadata
import io
import json
import os
import platform
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

import pyarrow.parquet as pq
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

COLUMNS = ["metadata", "bboxes", "category_id", "image", "pdf"]
INVENTORY_FIELDS = [
    "row_index",
    "status",
    "error",
    "image_id",
    "publisher_page_no",
    "publisher_num_pages",
    "publisher_page_hash",
    "family_fingerprint",
    "document_category",
    "image_sha256",
    "image_bytes",
    "pdf_sha256",
    "pdf_bytes",
    "annotation_fingerprint",
    "annotation_count",
    "eligible_annotations",
    "excluded_annotations",
    "category_counts",
    "page_inspection_fingerprint",
    "image_dimensions_verified",
    "pdf_signature_verified",
]


def file_hash(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        while block := stream.read(1_048_576):
            digest.update(block)
    return digest.hexdigest()


def write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def verify_image(payload: bytes) -> None:
    with Image.open(io.BytesIO(payload)) as image:
        if image.format != "PNG" or image.size != (1025, 1025):
            raise ValueError("unexpected image format/frame")
        image.load()


def main() -> int:
    from tools.doclaynet_admission import inspect_doclaynet_page

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shard", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--expected-plan-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    plan_bytes = args.plan.read_bytes()
    if sha256(plan_bytes).hexdigest() != args.expected_plan_sha256:
        raise ValueError("plan SHA256 mismatch")
    plan = json.loads(plan_bytes)
    if plan["schema_version"] != "doclaynet-development-inspection-plan-1.0":
        raise ValueError("unsupported plan")
    if platform.python_version() != plan["runtime"]["python"]:
        raise ValueError("Python version mismatch")
    versions = {name: importlib.metadata.version(name) for name in plan["runtime"]["distributions"]}
    if versions != plan["runtime"]["distributions"]:
        raise ValueError("distribution version mismatch")
    for relative, expected in plan["source_sha256"].items():
        source = (ROOT / relative).resolve()
        if not source.is_relative_to(ROOT) or file_hash(source) != expected:
            raise ValueError("source SHA256 mismatch")
    shard = args.shard.resolve(strict=True)
    if (
        shard.stat().st_size != plan["input"]["bytes"]
        or file_hash(shard) != plan["input"]["sha256"]
    ):
        raise ValueError("shard size/SHA256 mismatch")
    parquet = pq.ParquetFile(shard)
    if parquet.metadata.num_rows != plan["input"]["rows"]:
        raise ValueError("row denominator mismatch")
    args.output.mkdir(mode=0o700, parents=False, exist_ok=False)
    started_at = datetime.now(UTC).isoformat()
    started = time.monotonic()
    write_json(
        args.output / "start.json",
        {
            "schema_version": "doclaynet-development-inspection-start-1.0",
            "started_at_utc": started_at,
            "plan_sha256": args.expected_plan_sha256,
            "input_sha256": plan["input"]["sha256"],
            "expected_rows": parquet.metadata.num_rows,
            "runtime": {"python": platform.python_version(), "distributions": versions},
        },
    )
    row_count = accepted = raw_annotations = eligible_annotations = 0
    category_counts: Counter[str] = Counter()
    document_categories: Counter[str] = Counter()
    exclusions: Counter[str] = Counter()
    families: Counter[str] = Counter()
    image_ids: Counter[int] = Counter()
    image_hashes: Counter[str] = Counter()
    pdf_hashes: Counter[str] = Counter()
    failed_rows: list[int] = []
    fatal_error: str | None = None
    inventory = args.output / "inventory.csv"
    try:
        with inventory.open("x", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=INVENTORY_FIELDS)
            writer.writeheader()
            batches = parquet.iter_batches(
                batch_size=1,
                columns=COLUMNS,
                use_threads=False,
            )
            for batch in batches:
                for raw in batch.to_pylist():
                    index = row_count
                    row_count += 1
                    try:
                        page = inspect_doclaynet_page(
                            {
                                "metadata": raw["metadata"],
                                "bboxes": raw["bboxes"],
                                "category_id": raw["category_id"],
                                "image_bytes": raw["image"]["bytes"],
                                "pdf_bytes": raw["pdf"],
                            }
                        )
                        verify_image(raw["image"]["bytes"])
                        if not raw["pdf"].startswith(b"%PDF-"):
                            raise ValueError("missing PDF signature")
                    except (ValueError, KeyError, TypeError, OSError):
                        failed_rows.append(index)
                        writer.writerow(
                            {
                                "row_index": index,
                                "status": "rejected",
                                "error": "row_schema_payload_or_frame_invalid",
                            }
                        )
                        continue
                    accepted += 1
                    raw_annotations += page["annotation_count"]
                    eligible_annotations += len(page["eligible_annotation_indices"])
                    category_counts.update(page["category_counts"])
                    document_categories[page["document_category"]] += 1
                    families[page["family_fingerprint"]] += 1
                    image_ids[page["image_id"]] += 1
                    image_hashes[page["image_sha256"]] += 1
                    pdf_hashes[page["pdf_sha256"]] += 1
                    exclusions.update(item["reason"] for item in page["excluded_annotations"])
                    selected = {
                        key: value for key, value in page.items() if key in INVENTORY_FIELDS
                    }
                    selected.update(
                        {
                            "row_index": index,
                            "status": "inspected",
                            "error": "",
                            "eligible_annotations": len(page["eligible_annotation_indices"]),
                            "excluded_annotations": json.dumps(
                                page["excluded_annotations"], separators=(",", ":")
                            ),
                            "category_counts": json.dumps(
                                page["category_counts"], sort_keys=True, separators=(",", ":")
                            ),
                            "page_inspection_fingerprint": page["result_fingerprint"],
                            "image_dimensions_verified": True,
                            "pdf_signature_verified": True,
                        }
                    )
                    writer.writerow(selected)
            stream.flush()
            os.fsync(stream.fileno())
    except (ValueError, OSError, RuntimeError, TypeError):
        fatal_error = "reader_or_output_failure"
    unchanged = file_hash(shard) == plan["input"]["sha256"]
    complete = (
        fatal_error is None
        and not failed_rows
        and unchanged
        and row_count == parquet.metadata.num_rows
    )
    summary = {
        "schema_version": "doclaynet-development-inspection-1.0",
        "status": "completed" if complete else "incomplete_or_rejected",
        "started_at_utc": started_at,
        "completed_at_utc": datetime.now(UTC).isoformat(),
        "elapsed_seconds": time.monotonic() - started,
        "plan_sha256": args.expected_plan_sha256,
        "source_sha256": plan["source_sha256"],
        "input": plan["input"],
        "input_unchanged_after_read": unchanged,
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "distributions": versions,
            "parquet_created_by": parquet.metadata.created_by,
        },
        "inventory_sha256": file_hash(inventory),
        "inventory_bytes": inventory.stat().st_size,
        "expected_rows": parquet.metadata.num_rows,
        "observed_rows": row_count,
        "accepted_rows": accepted,
        "rejected_row_indices": failed_rows,
        "fatal_error": fatal_error,
        "raw_annotations_in_accepted_rows": raw_annotations,
        "eligible_annotations_in_accepted_rows": eligible_annotations,
        "geometry_exclusions": dict(sorted(exclusions.items())),
        "category_counts": dict(sorted(category_counts.items(), key=lambda pair: int(pair[0]))),
        "observed_categories": len(category_counts),
        "absent_category_ids": [item for item in range(1, 12) if str(item) not in category_counts],
        "document_category_rows": dict(sorted(document_categories.items())),
        "original_filename_groups": len(families),
        "group_page_count_range": [min(families.values()), max(families.values())]
        if families
        else [],
        "unique_image_ids": len(image_ids),
        "duplicate_image_id_rows": sum(count - 1 for count in image_ids.values()),
        "duplicate_image_byte_rows": sum(count - 1 for count in image_hashes.values()),
        "duplicate_pdf_byte_rows": sum(count - 1 for count in pdf_hashes.values()),
        "image_decoding_and_dimensions_verified_rows": accepted,
        "pdf_signature_verified_rows": accepted,
        "pdf_structure_or_rendering_verified": False,
        "independent_document_families_verified": False,
        "cross_shard_duplicate_audit_performed": False,
        "pdf_text_is_human_reference": False,
        "reading_order_or_temporal_labels_verified": False,
        "new_model_runs": 0,
        "clinical_cases_processed": 0,
        "admission_scope": "selected_train_shard_layout_development_only",
        "unseen_test_eligible": False,
        "training_overlap": "DocLayNet material is used by Granite Docling; no novelty claim",
    }
    write_json(args.output / "summary.json", summary)
    print(
        json.dumps(
            {
                "status": summary["status"],
                "rows": row_count,
                "accepted": accepted,
                "raw_annotations": raw_annotations,
                "excluded_annotations": sum(exclusions.values()),
            }
        )
    )
    return 0 if complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
