"""Fixed eight-line IAM research run using existing bounded capture and OCR.

Public licensed handwriting is not sent through synthetic-only document_run or
the synthetic-only clinical-loss evaluator. This script adds no recognizer/parser.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import resource
import runpy
import site
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
BASELINE = ROOT / "evaluation/results/document-modalities-20261220"
sys.path.insert(0, str(ROOT))
from tools.server_process import capture_child

LINE_IDS = (
    "m01-049-00",
    "m01-060-00",
    "m01-079-00",
    "m01-084-00",
    "m01-090-00",
    "m01-095-00",
    "m01-104-00",
    "m01-110-00",
)
ADMISSION_SHA = "e97cbb95c9a588adecf943497e4f61139d33a832c16bc238aea4383eef892089"
WRAPPER_SHA = "fa0cd291a2df3a293adf44d9849a181b1680e816a2166107f655fba817025c6a"
RUNTIME_SHA = "6cb044b4bf393c97fcb96b77b5a63b7271a86947178571b8071542f8ac871462"
HELPERS = runpy.run_path(
    str(ROOT / "evaluation/results/document-timeline-pilot-20261213/evaluate.py"),
    run_name="existing_character_fidelity_only",
)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def identity(path: Path) -> dict:
    raw = path.read_bytes()
    return {
        "path": str(path.resolve()),
        "bytes": len(raw),
        "sha256": sha(raw),
        "git_blob_sha": hashlib.sha1(
            b"blob " + str(len(raw)).encode() + b"\0" + raw, usedforsecurity=False
        ).hexdigest(),
    }


def read_json(path: Path):
    return json.loads(path.read_bytes())


def write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def validate_slots(rows: list[dict]) -> None:
    if len(rows) != 8 or {row["line_id"] for row in rows} != set(LINE_IDS):
        raise ValueError("exact eight fixed line slots required")


def require_review(review: dict, plan_sha: str) -> None:
    if (
        review.get("decision") != "accept_bounded_noncommercial_eight_line_run"
        or review.get("reviewed_plan_sha256") != plan_sha
    ):
        raise ValueError("independent pre-execution review does not admit this exact plan")


def character_score(reference: bytes, derived: bytes | None, completed: bool) -> dict:
    gold = reference.decode("utf-8")
    result = {
        "reference_characters": len(gold),
        "reference_sha256": sha(reference),
        "derived_sha256": None if derived is None else sha(derived),
        "raw_exact": False,
        "observed_character_edits": None,
        "all_slots_edits": len(gold),
        "measurement_status": "unavailable",
        "normalisation": "none",
        "failure_policy": "Full reference length is the explicit failure-equivalent edit penalty; no observed fidelity is asserted for incomplete output.",
    }
    if completed and derived is not None:
        try:
            text = derived.decode("utf-8")
            edits = HELPERS["distance"](gold, text)
            result.update(
                raw_exact=reference == derived,
                observed_character_edits=edits,
                all_slots_edits=edits,
                derived_characters=len(text),
                measurement_status="scored",
            )
        except (UnicodeError, ValueError) as exc:
            result.update(
                measurement_status="unscorable_completed_output",
                error_type=type(exc).__name__,
                error=str(exc),
            )
    return result


def verify(inventory: list[dict]) -> None:
    for row in inventory:
        observed = identity(Path(row["path"]))
        if observed["sha256"] != row["sha256"] or observed["bytes"] != row["bytes"]:
            raise ValueError("frozen public experiment artifact changed: " + row["path"])


def prepare() -> None:
    if sha((HERE / "metadata-admission.json").read_bytes()) != ADMISSION_SHA:
        raise ValueError("fixed source admission changed")
    if sha((BASELINE / "ocr_produce.py").read_bytes()) != WRAPPER_SHA:
        raise ValueError("existing OCR wrapper changed")
    if sha((BASELINE / "runtime/identity.json").read_bytes()) != RUNTIME_SHA:
        raise ValueError("existing runtime receipt changed")
    acquisition = read_json(HERE / "line-acquisition.json")
    if (
        acquisition["status"] != "verified_selected_original_pngs"
        or acquisition["bytes_read"] != 683448320
        or acquisition["whole_or_partial_stream_md5"] != "c17111f4c5b685958a1d02e372b377b5"
    ):
        raise ValueError("whole official archive acquisition not verified")
    admission, runtime = (
        read_json(HERE / "metadata-admission.json"),
        read_json(BASELINE / "runtime/identity.json"),
    )
    verify(runtime["tesseract"]["artifacts"])
    selected = {row["line_id"]: row for row in admission["selected"]}
    images = {row["line_id"]: row for row in acquisition["selected_pngs"]}
    if set(selected) != set(LINE_IDS) or set(images) != set(LINE_IDS):
        raise ValueError("fixed eight-line acquisition mismatch")
    observed = HERE / "observed-v2"
    observed.mkdir(mode=0o700)
    for name in ("capture", "producer-output", "references", "tmp"):
        (observed / name).mkdir(mode=0o700)
    python = str(Path(sys.executable).resolve())
    environment = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "PYTHONPATH": ":".join([str(ROOT), *site.getsitepackages()]),
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONHASHSEED": "0",
        "TESSDATA_PREFIX": runtime["tesseract"]["tessdata_directory"],
        "OMP_THREAD_LIMIT": "1",
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "NUMEXPR_NUM_THREADS": "1",
        "TMPDIR": str(observed / "tmp"),
    }
    attempts = []
    for line_id in LINE_IDS:
        source = selected[line_id]
        image = images[line_id]
        reference = source["reference_text"].encode("utf-8")
        reference_path = observed / "references" / (line_id + ".txt")
        with reference_path.open("xb") as stream:
            stream.write(reference)
        input_path = HERE / "selected-images" / (line_id + ".png")
        if identity(input_path)["sha256"] != image["sha256"]:
            raise ValueError("selected original PNG changed")
        output = observed / "producer-output" / line_id
        argv = [
            python,
            str(BASELINE / "ocr_produce.py"),
            "--input",
            str(input_path),
            "--input-sha256",
            image["sha256"],
            "--runtime",
            str(BASELINE / "runtime/identity.json"),
            "--runtime-sha256",
            RUNTIME_SHA,
            "--output",
            str(output),
        ]
        attempts.append(
            {
                "line_id": line_id,
                "writer_id": source["writer_id"],
                "form_id": source["form_id"],
                "input": identity(input_path),
                "reference": identity(reference_path),
                "reference_characters": len(source["reference_text"]),
                "source_annotation_sha256": source["annotation_sha256"],
                "word_segmentation_flag": source["segmentation"],
                "publisher_line_bbox_xywh": [
                    source["x"],
                    source["y"],
                    source["width"],
                    source["height"],
                ],
                "source_image_size": [image["width"], image["height"]],
                "source_to_parent_pixel_alignment_verified": False,
                "argv": argv,
                "environment": environment,
                "timeout_seconds": 30.0,
                "output_limit_bytes": 262144,
                "output_directory": str(output),
            }
        )
    validate_slots(attempts)
    source_paths = [
        HERE / "public_run.py",
        HERE / "test_public_run.py",
        HERE / "metadata-admission.json",
        HERE / "line-acquisition.json",
        HERE / "DATA-LICENSE-NOTICE.md",
        HERE / "sources/zenodo-record-19003721.json",
        HERE / "sources/CC-BY-NC-4.0-legalcode.txt",
        BASELINE / "ocr_produce.py",
        BASELINE / "runtime/identity.json",
        BASELINE / "runtime/installed-runtime-verification.stdout.json",
        ROOT / "adapters/blood_gas_evidence/imaging.py",
        ROOT / "adapters/blood_gas_evidence/__init__.py",
        ROOT / "tools/server_process.py",
        ROOT / "tools/doclang_projection.py",
        ROOT / "tools/document_grounding.py",
        ROOT / "tools/timeline_linkage.py",
        ROOT / "tools/evidence_core.py",
        ROOT / "tools/json_shapes.py",
        ROOT / "tools/faw07_d0_demo.py",
        ROOT / "tools/faw09_d2_clock.py",
        ROOT / "tools/faw09_d2_timeline.py",
        ROOT / "evaluation/results/document-timeline-pilot-20261213/evaluate.py",
        ROOT / "evaluation/results/granite-docling-500m-20261202/experiment.py",
        ROOT / "pyproject.toml",
        ROOT / "uv.lock",
        Path(python),
    ]
    source_paths += [Path(row["input"]["path"]) for row in attempts]
    source_paths += [Path(row["reference"]["path"]) for row in attempts]
    inventory = [identity(path) for path in source_paths]
    plan = {
        "schema_version": "iam-eight-line-public-run-1.0",
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "privacy_mode": "public-licensed-nonclinical-research",
        "license": "CC-BY-NC-4.0",
        "purpose": "Bounded noncommercial whole-line handwriting character-fidelity measurement.",
        "capture_primitive": "Existing tools.server_process.capture_child; synthetic-only document_run is not used.",
        "ocr_producer": "Unchanged retained wrapper calling existing adapters.blood_gas_evidence.imaging.extract_image.",
        "reference_rule": admission["reference_convention"],
        "selection_rule": admission["selection_rule"],
        "planned_attempts": 8,
        "pretrained_ocr_recognizer_attempts": 8,
        "process_repeats": 1,
        "writers": 8,
        "forms": 8,
        "source_prefixes": ["m01"],
        "representative_sampling_claim": False,
        "attempts": attempts,
        "frozen_artifacts": inventory,
        "runtime_identity": identity(BASELINE / "runtime/identity.json"),
        "tesseract_runtime_artifacts_checked_before_freeze": len(runtime["tesseract"]["artifacts"]),
        "new_packages_or_model_architectures": 0,
        "new_docling_vlm_calls": 0,
        "synthetic_only_downstream_evaluator_calls": 0,
        "character_metric": "Retained pilot Levenshtein code-point distance on exact UTF-8 reference/output. No text normalisation or post-output tuning.",
        "failure_policy": "All eight reference denominators retained. Missing/failed/truncated/unscorable outputs receive full reference-length failure-equivalent edit penalty, distinct from observed edits.",
        "measurements": "Direct-child capture elapsed_seconds includes launch/capture; in-main producer wall_seconds excludes Python startup/top-level imports; existing_extract_image_call_seconds isolates that seam. Self/child peak RSS separate and non-additive.",
        "required_review_decision": "accept_bounded_noncommercial_eight_line_run",
        "supersedes_unexecuted_plan": {
            "plan_blob": "85d0cfcf41dc00060936f8a945cf43874f95d540",
            "plan_sha256": "516a2b4fa9a92550af45a44586708057410339bd922f82465c9bd5070b910335",
            "review_hold_blob": "f3342d552e41a92a81ee377f67fde6964e872470",
            "reason": "Independent no-OCR failure injection found unknown execution incorrectly labelled as uninvoked/unattempted. Corrected before any recognition; original plan/source retained.",
            "prior_recognizer_calls": 0,
        },
        "required_review_plan_binding": "reviewed_plan_sha256 must equal externally held SHA256 of these plan bytes; no execution before independent repository-agent review.",
        "limitations": [
            "Public original IAM lines, not generated synthetic pages or clinical material.",
            "Eight forms/writers from one corpus and one m01 prefix; no random or representative general handwriting qualification.",
            "Installed recognizer training membership unknown; official split audit does not prove pretrained cleanliness.",
            "Original parent form pixels not acquired; annotation-to-form/image correspondence is declared but exact pixel inverse alignment unproven.",
            "Fixed thermal preprocessing and PSM6 are the existing experimental baseline, not general document support.",
            "No D1/D2 or clinical-information-loss score on this public text.",
            "Capture primitive does not authenticate runtime, dataset rights, network isolation or descendant containment.",
            "Local container only; no laptop/free-runner or commercial/product qualification.",
        ],
    }
    write_json(HERE / "plan-v2.json", plan)
    print(
        json.dumps(
            {
                "plan": identity(HERE / "plan-v2.json"),
                "planned_attempts": 8,
                "reference_characters": sum(row["reference_characters"] for row in attempts),
                "source_images": acquisition["selected_pngs"],
            },
            indent=2,
        )
    )


def load_plan(expected: str) -> dict:
    if sha((HERE / "plan-v2.json").read_bytes()) != expected:
        raise ValueError("externally held public plan changed")
    plan = read_json(HERE / "plan-v2.json")
    if plan["privacy_mode"] != "public-licensed-nonclinical-research":
        raise ValueError("public data mode changed")
    validate_slots(plan["attempts"])
    verify(plan["frozen_artifacts"])
    return plan


def incomplete_slot_disposition(start_present: bool, result_present: bool) -> str:
    return "outcome_unknown" if start_present or result_present else "not_attempted"


def observation_root(plan: dict) -> Path:
    roots = {Path(slot["output_directory"]).parent.parent for slot in plan["attempts"]}
    if len(roots) != 1 or any(
        Path(slot["output_directory"]).parent.name != "producer-output" for slot in plan["attempts"]
    ):
        raise ValueError("one frozen observation directory is required")
    return roots.pop()


def capture_slot(slot: dict, inventory: list[dict]) -> dict:
    result = {
        "capture": None,
        "disposition": "not_invoked",
        "execution_observed": False,
        "error": None,
    }
    entered = False
    try:
        verify(inventory)
        entered = True
        capture = capture_child(
            slot["argv"],
            slot["environment"],
            timeout=slot["timeout_seconds"],
            output_limit=slot["output_limit_bytes"],
        )
        result.update(capture=capture, execution_observed=capture["execution_observed"])
        result["disposition"] = (
            "captured"
            if (
                capture["status"] == "process_captured"
                and capture["returncode"] == 0
                and capture["reaped"]
                and capture["stdout_complete"]
                and capture["stderr_complete"]
                and not capture["stdout_truncated"]
                and not capture["stderr_truncated"]
            )
            else "incomplete_or_failed"
        )
    except Exception as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc)}
        if entered:
            result.update(disposition="outcome_unknown", execution_observed=None)
    return result


def execute(expected: str, review_sha: str) -> None:
    plan = load_plan(expected)
    observed = observation_root(plan)
    review_path = HERE / "pre-execution-review.json"
    if sha(review_path.read_bytes()) != review_sha:
        raise ValueError("externally held independent review changed")
    require_review(read_json(review_path), expected)
    write_json(
        observed / "execution-started.json",
        {
            "started_at_utc": datetime.now(timezone.utc).isoformat(),
            "plan_sha256": expected,
            "independent_review_sha256": review_sha,
            "planned_attempts": 8,
            "privacy_mode": plan["privacy_mode"],
        },
    )
    started = time.perf_counter()
    for ordinal, slot in enumerate(plan["attempts"]):
        before = {
            "ordinal": ordinal,
            "line_id": slot["line_id"],
            "plan_sha256": expected,
            "started_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        write_json(observed / "capture" / (slot["line_id"] + ".started.json"), before)
        result = {
            "line_id": slot["line_id"],
            "plan_sha256": expected,
            **capture_slot(slot, plan["frozen_artifacts"]),
        }
        write_json(observed / "capture" / (slot["line_id"] + ".result.json"), result)
    verify(plan["frozen_artifacts"])
    write_json(
        observed / "execution.json",
        {
            "finished_at_utc": datetime.now(timezone.utc).isoformat(),
            "plan_sha256": expected,
            "batch_wall_seconds": time.perf_counter() - started,
            "planned_attempts": 8,
            "frozen_artifacts_unchanged_after_execution": True,
            "orchestrator_peak_self_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            * 1024,
            "orchestrator_peak_child_rss_bytes": resource.getrusage(
                resource.RUSAGE_CHILDREN
            ).ru_maxrss
            * 1024,
            "rss_maxima_are_not_additive": True,
        },
    )
    print(
        "Eight planned public line slots finished; inspect raw records before interpretation.",
        flush=True,
    )


def score(expected: str) -> None:
    plan = load_plan(expected)
    observed = observation_root(plan)
    output = observed / "scored"
    output.mkdir(mode=0o700)
    started = time.perf_counter()
    rows = []
    for slot in plan["attempts"]:
        start_path = observed / "capture" / (slot["line_id"] + ".started.json")
        result_path = observed / "capture" / (slot["line_id"] + ".result.json")
        initial_state = incomplete_slot_disposition(start_path.exists(), result_path.exists())
        row = {
            **slot,
            "disposition": initial_state,
            "execution_observed": False if initial_state == "not_attempted" else None,
            "completed": False,
            "capture": None,
            "producer": None,
            "raw_output": None,
            "error": None,
        }
        raw = None
        directory = Path(slot["output_directory"])
        raw_path = directory / "ocr-text.txt"
        if raw_path.is_file():
            raw = raw_path.read_bytes()
            row["raw_output"] = identity(raw_path)
        try:
            start_record = read_json(start_path)
            if (
                start_record["line_id"] != slot["line_id"]
                or start_record["plan_sha256"] != expected
            ):
                raise ValueError("start line/plan identity mismatch")
            captured = read_json(result_path)
            if captured["line_id"] != slot["line_id"] or captured["plan_sha256"] != expected:
                raise ValueError("captured line/plan identity mismatch")
            row.update(
                disposition=captured["disposition"],
                capture=captured["capture"],
                execution_observed=captured["execution_observed"],
            )
            producer = read_json(directory / "receipt.json")
            row["producer"] = producer
            if (
                producer["status"] != "ocr_extraction_completed"
                or producer["input_sha256"] != slot["input"]["sha256"]
                or producer["extraction"]["source_sha256"] != slot["input"]["sha256"]
            ):
                raise ValueError("existing OCR producer identity/completion mismatch")
            checked = HELPERS["checked_output"](raw_path, producer["output"])
            if checked != raw:
                raise ValueError("raw transcript changed")
            row["completed"] = row["disposition"] == "captured"
        except (OSError, ValueError, KeyError, TypeError) as exc:
            row["error"] = {"type": type(exc).__name__, "message": str(exc)}
        reference = Path(slot["reference"]["path"]).read_bytes()
        row["character_fidelity"] = character_score(reference, raw, row["completed"])
        write_json(output / (slot["line_id"] + ".json"), row)
        rows.append(row)
    validate_slots(rows)
    verify(plan["frozen_artifacts"])
    denominator = sum(row["reference_characters"] for row in plan["attempts"])
    measured = [row for row in rows if row["character_fidelity"]["measurement_status"] == "scored"]
    summary = {
        "schema_version": "iam-eight-line-character-result-1.0",
        "plan_sha256": expected,
        "privacy_mode": plan["privacy_mode"],
        "planned_lines": 8,
        "writers": 8,
        "forms": 8,
        "completed_producers": sum(row["completed"] for row in rows),
        "scored_lines": len(measured),
        "all_slots_reference_characters": denominator,
        "all_slots_edits_with_full_deletion_failure_penalty": sum(
            row["character_fidelity"]["all_slots_edits"] for row in rows
        ),
        "observed_edits_on_scored_lines": sum(
            row["character_fidelity"]["observed_character_edits"] for row in measured
        ),
        "reference_characters_on_scored_lines": sum(
            row["character_fidelity"]["reference_characters"] for row in measured
        ),
        "exact_transcripts": sum(row["character_fidelity"]["raw_exact"] for row in rows),
        "pretrained_recognizer_execution_observed": sum(
            (row["producer"] or {}).get("recognizer_execution_observed") is True for row in rows
        ),
        "incomplete_or_missing_line_ids": [row["line_id"] for row in rows if not row["completed"]],
        "execution_unknown_line_ids": [
            row["line_id"] for row in rows if row["execution_observed"] is None
        ],
        "capture_elapsed_seconds": [(row["capture"] or {}).get("elapsed_seconds") for row in rows],
        "producer_in_main_wall_seconds": [
            (row["producer"] or {}).get("wall_seconds") for row in rows
        ],
        "existing_extract_image_call_seconds": [
            (row["producer"] or {}).get("existing_extract_image_call_seconds") for row in rows
        ],
        "peak_self_rss_bytes": [(row["producer"] or {}).get("peak_self_rss_bytes") for row in rows],
        "peak_child_rss_bytes": [
            (row["producer"] or {}).get("peak_child_rss_bytes") for row in rows
        ],
        "scoring_wall_seconds": time.perf_counter() - started,
        "frozen_artifacts_unchanged_after_scoring": True,
        "synthetic_downstream_parser_calls": 0,
        "new_docling_vlm_calls": 0,
        "limitations": plan["limitations"],
        "rows": [identity(output / (row["line_id"] + ".json")) for row in rows],
    }
    summary["all_slots_character_error_rate"] = (
        summary["all_slots_edits_with_full_deletion_failure_penalty"] / denominator
    )
    write_json(output / "summary.json", summary)
    print(json.dumps(summary, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "execute", "score"))
    parser.add_argument("--plan-sha256")
    parser.add_argument("--review-sha256")
    args = parser.parse_args()
    if args.mode == "prepare":
        prepare()
    elif args.mode == "execute":
        execute(args.plan_sha256, args.review_sha256)
    else:
        score(args.plan_sha256)


if __name__ == "__main__":
    main()
