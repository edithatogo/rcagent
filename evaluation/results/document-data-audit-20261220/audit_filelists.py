"""Bounded public metadata audit; no extraction, image, model or clinical pipeline."""
import argparse
import datetime
import hashlib
import json
import platform
import re
import resource
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

REVISION = "35b1c097807e0b07ec5313879b85956b7b3890db"
INPUTS = {
    "detection": ("PubTables-1M-Detection_Filelists.tar.gz", 5864934, "6ce0dcee04c2231d3ecc24131d7df4b95f7f0c0b665a29b522410068a6627983"),
    "structure": ("PubTables-1M-Structure_Filelists.tar.gz", 9665473, "7d9d609b063c080209bc7c12625ccacb8e038b297cf02bdee83b89c1b5596273"),
}
SPLITS = ("train", "val", "test")


def identity(values: set[str]) -> str:
    return hashlib.sha256("\n".join(sorted(values)).encode()).hexdigest()


def overlap(left: set[str], right: set[str]) -> dict[str, object]:
    common = left & right
    return {"count": len(common), "all_ids_sha256": identity(common), "first_ten_ids": sorted(common)[:10]}


def summarize_rows(raw: bytes, task: str, split: str) -> tuple[dict[str, object], set[str], set[str]]:
    if task not in INPUTS or split not in (*SPLITS, "images"):
        raise ValueError("unsupported task or split")
    middle = "_table_" if task == "structure" else "_"
    suffix = "jpg" if split == "images" else "xml"
    pattern = re.compile(rf"{split}/((PMC[0-9]+){middle}[0-9]+)\.{suffix}")
    instances: set[str] = set()
    parents: set[str] = set()
    invalid: list[dict[str, object]] = []
    rows = raw.decode("utf-8").splitlines()
    duplicates = 0
    for index, row in enumerate(rows):
        match = pattern.fullmatch(row)
        if match is None:
            invalid.append({"row": index, "value": row})
            continue
        instance, parent = match.groups()
        duplicates += instance in instances
        instances.add(instance)
        parents.add(parent)
    return {
        "bytes": len(raw), "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "rows": len(rows), "valid_rows": len(rows) - len(invalid),
        "invalid_rows": len(invalid), "invalid_entries": invalid,
        "duplicate_rows": duplicates, "unique_instances": len(instances),
        "unique_parent_documents": len(parents),
        "instance_ids_sha256": identity(instances), "parent_ids_sha256": identity(parents),
    }, instances, parents


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def audit(source_dir: Path) -> dict[str, object]:
    started = time.perf_counter()
    tasks: dict[str, object] = {}
    all_parents: dict[str, dict[str, set[str]]] = {}
    for task, (filename, size, expected_hash) in INPUTS.items():
        path = source_dir / filename
        if path.stat().st_size != size or file_sha256(path) != expected_hash:
            raise ValueError(f"publisher identity mismatch: {filename}")
        summaries: dict[str, object] = {}
        instances: dict[str, set[str]] = {}
        parents: dict[str, set[str]] = {}
        with tarfile.open(path, "r:gz") as archive:
            members = archive.getmembers()
            expected_names = {f"{split}_filelist.txt" for split in (*SPLITS, "images")}
            if len(members) != 4 or {m.name for m in members} != expected_names:
                raise ValueError("unexpected archive member inventory")
            for member in members:
                if not member.isfile() or not 0 < member.size <= 64 * 1024 * 1024:
                    raise ValueError("unsupported archive member type or size")
                stream = archive.extractfile(member)
                if stream is None:
                    raise ValueError("missing regular archive member")
                with stream:
                    raw = stream.read(member.size + 1)
                if len(raw) != member.size:
                    raise ValueError("archive member length mismatch")
                split = member.name.removesuffix("_filelist.txt")
                summaries[split], instances[split], parents[split] = summarize_rows(raw, task, split)
        if file_sha256(path) != expected_hash:
            raise ValueError("source changed during traversal")
        combined = set().union(*(instances[split] for split in SPLITS))
        tasks[task] = {
            "source_file": filename, "source_bytes": size, "source_sha256": expected_hash,
            "filelists": summaries,
            "parent_split_overlap": {f"{a}_{b}": overlap(parents[a], parents[b]) for a, b in (("train", "val"), ("train", "test"), ("val", "test"))},
            "image_inventory": {
                "missing_from_images": overlap(combined, combined - instances["images"]),
                "images_not_in_splits": overlap(instances["images"], instances["images"] - combined),
            },
        }
        all_parents[task] = parents
    return {
        "schema_version": "pubtables-filelist-audit-1.0", "dataset_revision": REVISION,
        "scope": "complete_publisher_filelist_metadata_only", "tasks": tasks,
        "cross_task_parent_overlap": {f"detection_{a}__structure_{b}": overlap(all_parents["detection"][a], all_parents["structure"][b]) for a in SPLITS for b in SPLITS},
        "runtime": {"python": sys.version, "platform": platform.platform(), "machine": platform.machine(),
            "elapsed_seconds": time.perf_counter() - started,
            "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)},
        "model_calls": 0, "image_or_annotation_payloads_inspected": 0, "clinical_cases_processed": 0,
        "unseen_model_evaluation": False,
        "limits": ["PMC grouping is a source-ID audit, not semantic relatedness or duplicate-page auditing.",
            "Zero split overlap cannot establish absence from pretrained-model training.",
            "Filelists do not prove payload existence, rights, annotation validity or extraction accuracy.",
            "Metadata timing/RSS are not extraction or target-device measurements."],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.source_dir.mkdir(exist_ok=False)
    args.output_dir.mkdir(exist_ok=False)
    source_hash = file_sha256(Path(__file__))
    plan = {"schema_version": "document-data-audit-plan-1.0", "date": "2026-12-20", "date_basis": "Australia/Brisbane",
        "dataset": "bsmock/pubtables-1m", "revision": REVISION, "input_files": INPUTS,
        "selection": "Both complete author archives, every train/val/test/images row; exact PMC parent grouping; no sampling.",
        "licence": "CDLA-Permissive-2.0 declared by the author card linked by Microsoft table-transformer.",
        "source_sha256": source_hash, "model_calls": 0, "clinical_cases": 0,
        "prior_observation": "Archive member names and first 170 bytes per member inspected for format; no prior split counts or overlaps.",
        "previous_attempts": "Two acquisitions hash-verified then lost with executor resets before audit; this is the third bounded acquisition, first intended split audit."}
    (args.output_dir / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    receipts: list[dict[str, object]] = []
    for filename, size, expected_hash in INPUTS.values():
        url = f"https://huggingface.co/datasets/bsmock/pubtables-1m/resolve/{REVISION}/{filename}"
        started = time.perf_counter()
        with urllib.request.urlopen(url, timeout=45) as response:
            raw = response.read(size + 1)
            headers = {k: v for k, v in response.headers.items() if k.lower() in {"content-type", "content-length", "etag", "x-repo-commit", "x-linked-etag"}}
        digest = hashlib.sha256(raw).hexdigest()
        receipt = {"url": url, "bytes": len(raw), "sha256": digest, "headers": headers,
            "matches_publisher_identity": len(raw) == size and digest == expected_hash,
            "elapsed_seconds": time.perf_counter() - started,
            "observed_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
        receipts.append(receipt)
        (args.output_dir / "acquisition.json").write_text(json.dumps(receipts, indent=2) + "\n")
        if not receipt["matches_publisher_identity"]:
            raise ValueError("publisher download identity mismatch")
        (args.source_dir / filename).write_bytes(raw)
        print(json.dumps({"download_complete": filename, "sha256": digest}), flush=True)
    result = audit(args.source_dir)
    result["source_sha256"] = source_hash
    (args.output_dir / "summary.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
