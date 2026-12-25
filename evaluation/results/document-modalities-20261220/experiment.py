"""One frozen 4-variant x 2-method x 2-repeat synthetic extraction experiment.

Calls only the retained native producer and existing blood-gas image OCR seam.
Raw text is scored by the unchanged Track 19 loss evaluator; no parser is added.
"""

from __future__ import annotations

import argparse
from collections import Counter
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
sys.path.insert(0, str(ROOT))
from tools.document_information_loss import FEATURES, compare_document_text
from tools.document_run import _plan as validate_existing_plan
from tools.document_run import inspect_document_run, run_document_batch
from tools.evidence_core import fingerprint

CASES = ("native-prose", "image-only", "mixed-page", "literal-table")
ARMS = ("native-pdfium", "tesseract-psm6")
REPEATS = (1, 2)
PILOT = ROOT / "evaluation/results/document-timeline-pilot-20261213"
REFERENCE_SHA = "9d53351235c08bfbb10248917eeb4b10b4c3ab955a4aded0a86062889ffa3b3e"
LOSS_BLOB = "3ced03637de9e5fdf7f7da1e77e68341f03f31b5"
SOURCE_PATHS = (
    "tools/document_information_loss.py",
    "tools/faw08_d1_extraction.py",
    "tools/faw07_d0_demo.py",
    "tools/faw09_d2_timeline.py",
    "tools/faw09_d2_clock.py",
    "tools/timeline_linkage.py",
    "tools/evidence_core.py",
    "tools/json_shapes.py",
    "tools/doclang_projection.py",
    "tools/document_grounding.py",
    "tools/document_run.py",
    "tools/server_process.py",
    "tools/prospective_observation_admission.py",
    "tools/prospective_server_session.py",
    "tools/prospective_study_controller.py",
    "tools/evaluation_preflight.py",
    "adapters/blood_gas_evidence/__init__.py",
    "adapters/blood_gas_evidence/imaging.py",
    "evaluation/results/granite-docling-500m-20261202/experiment.py",
    "evaluation/results/document-timeline-pilot-20261213/produce.py",
    "evaluation/results/document-timeline-pilot-20261213/generate_fixture.py",
    "evaluation/results/document-timeline-pilot-20261213/evaluate.py",
    "evaluation/results/document-timeline-pilot-20261213/inspect_runtime.py",
    "tests/test_document_information_loss.py",
    "tests/test_document_run.py",
    "conductor/schemas/safety-work.schema.json",
    "pyproject.toml",
    "uv.lock",
)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def identity(path: Path) -> dict:
    raw = path.read_bytes()
    blob = hashlib.sha1(
        b"blob " + str(len(raw)).encode() + b"\0" + raw, usedforsecurity=False
    ).hexdigest()
    return {
        "path": str(path.resolve()),
        "bytes": len(raw),
        "sha256": sha(raw),
        "git_blob_sha": blob,
    }


def read_json(path: Path):
    return json.loads(path.read_bytes())


def write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def validate_grid(rows: list[dict]) -> None:
    wanted = {(case, arm, repeat) for repeat in REPEATS for case in CASES for arm in ARMS}
    actual = {(row["case_id"], row["arm"], row["repeat"]) for row in rows}
    if len(rows) != 16 or actual != wanted:
        raise ValueError("complete sixteen-attempt grid is required")


def score_case(
    reference: bytes, derived: bytes | None, disposition: str, producer_ok: bool, case_id: str
) -> dict:
    if disposition == "captured" and producer_ok and derived is not None:
        status = "completed"
    elif disposition in ("not_attempted", "not_invoked") and derived is None:
        status = "missing"
    elif disposition == "output_limited":
        status = "truncated"
    else:
        status = "failed"
    return compare_document_text(
        reference,
        derived,
        reference_sha256=sha(reference),
        derived_sha256=None if derived is None else sha(derived),
        case_id=case_id,
        extraction_status=status,
        compare_chronology=True,
    )


def execution_artifacts(inventory: list[dict]) -> list[dict]:
    return [
        {
            "id": f"artifact-{index:03d}",
            "path": row["path"],
            "sha256": row["sha256"],
            "bytes": row["bytes"],
        }
        for index, row in enumerate(inventory)
        if row["bytes"] > 0
    ]


def check_artifacts(plan: dict, inventory: list[dict] | None = None) -> None:
    for row in inventory if inventory is not None else plan["artifacts"]:
        observed = identity(Path(row["path"]))
        if observed["sha256"] != row["sha256"] or observed["bytes"] != row["bytes"]:
            raise ValueError("frozen artifact changed: " + row["path"])


def load_frozen(plan_sha: str, protocol_sha: str) -> tuple[dict, dict]:
    if sha((HERE / "plan-v2.json").read_bytes()) != plan_sha:
        raise ValueError("externally held plan digest changed")
    if sha((HERE / "protocol-v2.json").read_bytes()) != protocol_sha:
        raise ValueError("externally held protocol digest changed")
    plan, protocol = read_json(HERE / "plan-v2.json"), read_json(HERE / "protocol-v2.json")
    if fingerprint(plan) != protocol["plan_fingerprint"]:
        raise ValueError("plan fingerprint changed")
    validate_grid(protocol["attempts"])
    check_artifacts(plan, protocol["frozen_artifacts_with_git_identities"])
    return plan, protocol


def prepare() -> None:
    reference_path = HERE / "fixtures/reference.json"
    if sha(reference_path.read_bytes()) != REFERENCE_SHA:
        raise ValueError("authored reference changed")
    if identity(ROOT / "tools/document_information_loss.py")["git_blob_sha"] != LOSS_BLOB:
        raise ValueError("reviewed unchanged evaluator identity changed")
    reference = read_json(reference_path)
    authoring = read_json(HERE / "fixtures/authoring.json")
    runtime = read_json(HERE / "runtime/identity.json")
    runtime_sha = sha((HERE / "runtime/identity.json").read_bytes())
    observed = HERE / "observed-v2"
    observed.mkdir(mode=0o700)
    for name in ("capture", "producer-output", "tmp"):
        (observed / name).mkdir(mode=0o700)
    python = str(Path(sys.executable).resolve())
    paths = [ROOT / name for name in SOURCE_PATHS]
    paths += [
        HERE / name
        for name in (
            "experiment.py",
            "ocr_produce.py",
            "author_sources.py",
            "collect_runtime.py",
            "test_experiment.py",
        )
    ]
    paths += sorted(path for path in (HERE / "fixtures").iterdir() if path.is_file())
    paths += sorted(path for path in (HERE / "runtime").iterdir() if path.is_file())
    paths += [Path(python)] + [Path(item["path"]) for item in runtime["tesseract"]["artifacts"][:3]]
    paths = list(dict.fromkeys(path.resolve() for path in paths))
    if len(paths) > 64:
        raise ValueError("bounded document_run artifact limit exceeded")
    frozen = [identity(path) for path in paths]
    artifacts = execution_artifacts(frozen)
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
    attempts, grid = [], []
    authored = {row["case_id"]: row for row in authoring["files"]}
    for repeat in REPEATS:
        for case_id in CASES:
            for arm in ARMS:
                attempt_id = f"r{repeat}-{case_id}-{arm}"
                input_kind = "pdf" if arm == "native-pdfium" else "png"
                artifact = authored[case_id][input_kind]
                input_path = HERE / "fixtures" / artifact["path"]
                output = observed / "producer-output" / attempt_id
                if arm == "native-pdfium":
                    argv = [python, str(PILOT / "produce.py"), "native"]
                else:
                    argv = [
                        python,
                        str(HERE / "ocr_produce.py"),
                        "--runtime",
                        str(HERE / "runtime/identity.json"),
                        "--runtime-sha256",
                        runtime_sha,
                    ]
                argv += [
                    "--input",
                    str(input_path),
                    "--input-sha256",
                    artifact["sha256"],
                    "--output",
                    str(output),
                ]
                attempts.append(
                    {
                        "id": attempt_id,
                        "argv": argv,
                        "environment": environment,
                        "timeout_seconds": 30.0,
                        "output_limit_bytes": 262144,
                    }
                )
                grid.append(
                    {
                        "id": attempt_id,
                        "case_id": case_id,
                        "arm": arm,
                        "repeat": repeat,
                        "content_family": "authored-patients-a-b-two-events",
                        "input": identity(input_path),
                        "output_directory": str(output),
                    }
                )
    validate_grid(grid)
    plan = {
        "schema_version": "document-run-plan-1.0",
        "privacy_mode": "generated-synthetic-only",
        "run_id": "document-modalities-20261220-v2",
        "artifacts": artifacts,
        "attempts": attempts,
    }
    validate_existing_plan(plan, fingerprint(plan))
    reference_contracts = {}
    for case in reference["cases"]:
        raw = case["reference_text"].encode("utf-8")
        result = score_case(raw, raw, "captured", True, case["id"])
        reference_contracts[case["id"]] = {
            "reference_sha256": sha(raw),
            "reference_characters": len(case["reference_text"]),
            "feature_denominators": {
                name: result["features"][name]["reference"] for name in FEATURES
            },
            "chronology_reference_pairs": result["chronology"]["reference_pairs"],
            "d1_observation_statuses": dict(
                Counter(row["status"] for row in result["reference"]["d1"]["observations"])
            ),
            "d2_reference_segment_states": dict(
                Counter(
                    row["status"] for row in result["chronology"]["reference_linkage"]["segments"]
                )
            ),
            "d2_reference_segment_reasons": dict(
                Counter(
                    reason
                    for row in result["chronology"]["reference_linkage"]["segments"]
                    for reason in row["reasons"]
                )
            ),
        }
    protocol = {
        "schema_version": "document-modalities-protocol-1.0",
        "prepared_at_utc": datetime.now(timezone.utc).isoformat(),
        "plan_fingerprint": fingerprint(plan),
        "unique_pdf_variants": 4,
        "unique_content_families": 1,
        "process_repeats": 2,
        "planned_attempts": 16,
        "planned_native_extractions": 8,
        "planned_pretrained_ocr_page_attempts": 8,
        "new_docling_or_vlm_calls": 0,
        "attempts": grid,
        "frozen_artifacts_with_git_identities": frozen,
        "reference_contracts": reference_contracts,
        "runtime_receipt": identity(HERE / "runtime/identity.json"),
        "source_authoring": identity(HERE / "fixtures/authoring.json"),
        "reference_view": "Exact UTF-8 reference_text fields: LF between complete clauses/rows; tabs between literal table cells. No changes after extraction.",
        "downstream_view": "Exact completed native-text.txt or existing OCR TSV line transcript bytes, unchanged. compare_document_text(compare_chronology=True).",
        "fidelity_views": [
            "Raw exact bytes and existing pilot Levenshtein code-point edits.",
            "Separately labelled whitespace-only paragraph view using existing pilot paragraph(); never fed to D1/D2.",
        ],
        "table_context_measurement": "Literal whole-row text containment under the declared whitespace view; retains row and cell authoring reference. This does not infer cells, assign source glyphs, or prove table structure.",
        "failure_policy": "Keep all sixteen slots; incomplete/failed output retained but never credited as completed downstream recovery. Report raw fidelity only when completed; zero known-character recovery for absent/failed outputs.",
        "resource_policy": "Per-call producer wall time, existing OCR seam time, and separate self/child peak RSS. Native producer has self RSS only. Do not sum nonconcurrent RSS maxima. Report scoring time separately. No first-call deletion or repeats pooled as independent cases.",
        "grouping": "Image-only and mixed derive from native-prose; all three rendered PNGs have identical bytes. Table reuses the same facts. One visible authored family, four document variants, two process repeats.",
        "fixed_ocr": "--oem 1 --psm 6 -l eng; thermal-local-mean-1.0; existing seam; no tuning.",
        "coordinate_policy": "Retain source PDF/page bytes and declared authoring/crop/embed transforms. OCR boxes name processed image coordinates; preserve processed PNG/TSV/lines, dimensions and deskew angle. No verified inverse source-to-processed glyph alignment.",
        "preflight_predecessor": {
            "plan_blob": "8c94fcfefdbf73d90398750de470e8ec5bc318cc",
            "protocol_blob": "24b49daeb804ad2093cfe08608ee162d6628b1cc",
            "disposition": "admission rejected before any child invocation; all sixteen earlier slots not attempted",
            "reason": "Empty runtime stderr receipt was listed as a positive-size execution artifact.",
            "preserved_at": "preflight-rejection.json and preflight-rejected/; original plan.json and protocol.json remain unchanged",
        },
        "empty_inventory_policy": "Empty receipt remains hash-bound in full protocol inventory and is checked before/after execution. Existing document_run positive-size artifact gate is unchanged.",
        "scope_limits": [
            "Synthetic raster-in-PDF is not an observed physical scan.",
            "No handwriting, photographs, clinical data, held-out evaluation family, general layout qualification or model architecture comparison.",
            "Tesseract eng is a pretrained recognizer: eight planned OCR attempts are model use, not zero-model work.",
            "Traineddata upstream commit and training membership are unknown; SHA256 identifies installed bytes.",
            "D1/D2 parser unsupported cases remain measurement limits; chronology and reading order are different.",
            "Local container only; no named laptop or free public runner qualification, no paid service.",
            "Existing bounded ledger is single-owner file evidence, not an attested sandbox or hard total-memory bound.",
        ],
    }
    write_json(HERE / "plan-v2.json", plan)
    write_json(HERE / "protocol-v2.json", protocol)
    print(
        json.dumps(
            {
                "plan": identity(HERE / "plan-v2.json"),
                "protocol": identity(HERE / "protocol-v2.json"),
                "plan_fingerprint": fingerprint(plan),
                "artifacts": len(artifacts),
                "attempts": 16,
                "reference_contracts": reference_contracts,
            },
            indent=2,
        )
    )


def execute(plan_sha: str, protocol_sha: str) -> None:
    plan, protocol = load_frozen(plan_sha, protocol_sha)
    started = time.perf_counter()
    write_json(
        HERE / "observed-v2/execution-started.json",
        {
            "started_at_utc": datetime.now(timezone.utc).isoformat(),
            "plan_sha256": plan_sha,
            "protocol_sha256": protocol_sha,
            "plan_fingerprint": protocol["plan_fingerprint"],
        },
    )
    inspection = run_document_batch(
        plan,
        expected_plan_fingerprint=protocol["plan_fingerprint"],
        output_root=HERE / "observed-v2/capture",
    )
    check_artifacts(plan, protocol["frozen_artifacts_with_git_identities"])
    write_json(HERE / "observed-v2/inspection.json", inspection)
    write_json(
        HERE / "observed-v2/execution.json",
        {
            "finished_at_utc": datetime.now(timezone.utc).isoformat(),
            "whole_batch_wall_seconds": time.perf_counter() - started,
            "planned_attempts": 16,
            "inspection": inspection,
            "frozen_artifacts_unchanged_after_execution": True,
            "orchestrator_peak_self_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            * 1024,
            "orchestrator_peak_child_rss_bytes": resource.getrusage(
                resource.RUSAGE_CHILDREN
            ).ru_maxrss
            * 1024,
            "rss_scope": "Separate non-additive maxima; not simultaneous system memory.",
            "docling_or_vlm_calls": 0,
            "clinical_or_hardware_qualification": False,
        },
    )
    print(json.dumps(inspection, indent=2))


def summarize(rows: list[dict]) -> dict:
    validate_grid(rows)
    answer = {}
    for arm in ARMS:
        values = [row for row in rows if row["arm"] == arm]
        compared = [row["comparison"] for row in values if row["comparison"] is not None]
        features = {}
        for name in FEATURES:
            counts = {
                key: sum(row["features"][name][key] for row in compared)
                for key in ("reference", "derived", "retained", "lost", "introduced")
            }
            counts["reference_with_completed_scoring"] = counts["reference"]
            counts["reference"] = sum(
                row["reference_contract"]["feature_denominators"][name] for row in values
            )
            counts["unscorable_reference"] = (
                counts["reference"] - counts["reference_with_completed_scoring"]
            )
            counts["retention_fraction"] = (
                counts["retained"] / counts["reference"]
                if counts["reference"] and len(compared) == 8
                else None
            )
            features[name] = counts
        chronology = {
            key: sum(row["chronology"][key] for row in compared)
            for key in (
                "reference_pairs",
                "retained_pairs",
                "lost_pairs",
                "unscorable_pairs",
                "certainty_changes",
            )
        }
        chronology["reference_pairs_with_completed_scoring"] = chronology["reference_pairs"]
        chronology["reference_pairs"] = sum(
            row["reference_contract"]["chronology_reference_pairs"] for row in values
        )
        chronology["unscorable_pairs"] += (
            chronology["reference_pairs"] - chronology["reference_pairs_with_completed_scoring"]
        )
        chronology["introduced_pairs"] = sum(
            row["chronology"]["introduced_pairs"]
            for row in compared
            if row["chronology"]["introduced_pairs"] is not None
        )
        chronology["introduced_pairs_unavailable_comparisons"] = sum(
            row["chronology"]["introduced_pairs"] is None for row in compared
        )
        chronology["retention_fraction"] = (
            chronology["retained_pairs"] / chronology["reference_pairs"]
            if chronology["reference_pairs"] and len(compared) == 8
            else None
        )
        chronology["statuses"] = dict(Counter(row["chronology"]["status"] for row in compared))
        linkage = {}
        for side in ("reference", "derived"):
            links = [row["chronology"][side + "_linkage"] for row in compared]
            linkage[side] = {
                "unavailable": sum(link is None for link in links),
                "annotations": sum(len(link["annotations"]) for link in links if link is not None),
                "segment_states": dict(
                    Counter(
                        segment["status"]
                        for link in links
                        if link is not None
                        for segment in link["segments"]
                    )
                ),
                "segment_reasons": dict(
                    Counter(
                        reason
                        for link in links
                        if link is not None
                        for segment in link["segments"]
                        for reason in segment["reasons"]
                    )
                ),
            }
        completed = [row for row in values if row["producer_completed"]]
        wall = [
            row["measurement"]["producer_wall_seconds"]
            for row in values
            if row["measurement"].get("producer_wall_seconds") is not None
        ]
        duration = sum(wall) if len(wall) == 8 else None
        answer[arm] = {
            "planned_attempts": 8,
            "pdf_variants": 4,
            "content_families": 1,
            "process_repeats": 2,
            "completed": len(completed),
            "not_completed": 8 - len(completed),
            "comparisons": len(compared),
            "complete_comparison_denominator": len(compared) == 8,
            "dispositions": dict(Counter(row["disposition"] for row in values)),
            "features": features,
            "chronology": chronology,
            "linkage": linkage,
            "reading_order": {
                str(value): sum(row["reading_order_preserved"] is value for row in compared)
                for value in (True, False, None)
            },
            "reading_order_unavailable_reasons": dict(
                Counter(
                    row["reading_order_unavailable_reason"]
                    for row in compared
                    if row["reading_order_preserved"] is None
                )
            ),
            "raw_exact_attempts": sum(row["fidelity"].get("raw_exact") is True for row in values),
            "whitespace_view_exact_attempts": sum(
                row["fidelity"].get("whitespace_view_exact") is True for row in values
            ),
            "reference_characters_all_attempts": sum(
                row["fidelity"]["reference_characters"] for row in values
            ),
            "character_edits_with_failed_as_full_deletion": sum(
                row["fidelity"]["raw_character_edits"] for row in values
            ),
            "producer_wall_seconds": wall,
            "producer_wall_seconds_sum_all_eight": duration,
            "completed_pages_per_producer_second": len(completed) / duration if duration else None,
            "throughput_scope": "All eight producer wall times when available; startup/verification included. One content family and repeated rasters; not document-population throughput.",
            "peak_self_rss_bytes_by_attempt": [
                row["measurement"].get("peak_self_rss_bytes") for row in values
            ],
            "peak_child_rss_bytes_by_attempt": [
                row["measurement"].get("peak_child_rss_bytes") for row in values
            ],
            "pretrained_ocr_page_attempts": 8 if arm == "tesseract-psm6" else 0,
            "recognizer_execution_observed_true": sum(
                row.get("recognizer_execution_observed") is True for row in values
            ),
            "new_docling_or_vlm_calls": 0,
        }
    return answer


def score(plan_sha: str, protocol_sha: str) -> None:
    plan, protocol = load_frozen(plan_sha, protocol_sha)
    output = HERE / "observed-v2/scored"
    output.mkdir(mode=0o700)
    started = time.perf_counter()
    inspection = inspect_document_run(
        HERE / "observed-v2/capture" / plan["run_id"],
        expected_plan_fingerprint=protocol["plan_fingerprint"],
    )
    ledger = {row["attempt_id"]: row for row in inspection["attempts"]}
    reference = {row["id"]: row for row in read_json(HERE / "fixtures/reference.json")["cases"]}
    helper = runpy.run_path(str(PILOT / "evaluate.py"), run_name="retained_pilot_fidelity_helpers")
    rows = []
    for planned in protocol["attempts"]:
        case = reference[planned["case_id"]]
        original = case["reference_text"].encode("utf-8")
        disposition = ledger[planned["id"]]["disposition"]
        row = {
            **planned,
            "disposition": disposition,
            "producer_completed": False,
            "reference_contract": protocol["reference_contracts"][planned["case_id"]],
            "producer_receipt": None,
            "raw_output": None,
            "measurement": {},
            "acquisition_error": None,
            "scoring_error": None,
            "comparison": None,
        }
        raw, producer = None, None
        directory = Path(planned["output_directory"])
        name = "native-text.txt" if planned["arm"] == "native-pdfium" else "ocr-text.txt"
        raw_path = directory / name
        if raw_path.is_file():
            raw = raw_path.read_bytes()
            row["raw_output"] = identity(raw_path)
        try:
            receipt_path = directory / "receipt.json"
            producer = read_json(receipt_path)
            row["producer_receipt"] = identity(receipt_path)
            expected_status = (
                "native_extraction_completed"
                if planned["arm"] == "native-pdfium"
                else "ocr_extraction_completed"
            )
            if (
                producer["input_sha256"] != planned["input"]["sha256"]
                or producer["status"] != expected_status
            ):
                raise ValueError("producer input/completion identity mismatch")
            checked = helper["checked_output"](raw_path, producer["output"])
            if checked != raw:
                raise ValueError("raw output changed while scoring")
            row["producer_completed"] = disposition == "captured"
        except (OSError, ValueError, KeyError, TypeError) as exc:
            row["acquisition_error"] = {"type": type(exc).__name__, "message": str(exc)}
        if producer is not None:
            row["measurement"] = {
                "producer_wall_seconds": producer.get("wall_seconds"),
                "existing_extract_image_call_seconds": producer.get(
                    "existing_extract_image_call_seconds"
                ),
                "peak_self_rss_bytes": producer.get(
                    "peak_self_rss_bytes", producer.get("peak_rss_bytes")
                ),
                "peak_child_rss_bytes": producer.get("peak_child_rss_bytes"),
                "native_child_rss_limitation": "Existing native producer does not measure child peak RSS."
                if planned["arm"] == "native-pdfium"
                else None,
                "rss_scope": "Separate non-additive process maxima; includes producer setup/verification.",
                "ocr_wall_scope": "Producer includes runtime verification; separate existing_extract_image_call_seconds measures the OCR seam."
                if planned["arm"] == "tesseract-psm6"
                else None,
            }
            row["recognizer_execution_observed"] = producer.get("recognizer_execution_observed")
            row["ocr_geometry"] = producer.get("geometry")
        score_started = time.perf_counter()
        try:
            row["comparison"] = score_case(
                original, raw, disposition, row["producer_completed"], planned["id"]
            )
        except (ValueError, TypeError, KeyError) as exc:
            row["scoring_error"] = {"type": type(exc).__name__, "message": str(exc)}
        row["scoring_seconds"] = time.perf_counter() - score_started
        text = raw.decode("utf-8") if raw is not None and row["producer_completed"] else ""
        gold = original.decode("utf-8")
        paragraph = helper["paragraph"]
        row["fidelity"] = {
            "reference_characters": len(gold),
            "raw_exact": raw == original if row["producer_completed"] else False,
            "raw_character_edits": helper["distance"](gold, text),
            "raw_derived_characters": None if raw is None else len(raw.decode("utf-8")),
            "whitespace_view_exact": paragraph(gold) == paragraph(text)
            if row["producer_completed"]
            else False,
            "whitespace_view_character_edits": helper["distance"](paragraph(gold), paragraph(text)),
            "whitespace_view_reference_characters": len(paragraph(gold)),
            "failed_output_policy": "Incomplete output receives no transcription recovery; raw bytes are retained separately.",
            "downstream_scored_on_whitespace_view": False,
        }
        if "table" in case:
            row["literal_table_rows"] = [
                {
                    "row": index,
                    "reference": literal,
                    "whitespace_view_reference": paragraph(literal),
                    "whole_row_contiguous_in_whitespace_view": paragraph(literal) in paragraph(text)
                    if row["producer_completed"]
                    else False,
                }
                for index, literal in enumerate(case["table"]["row_reference"])
            ]
            row["table_cell_mapping_proven"] = False
        write_json(output / (planned["id"] + ".json"), row)
        rows.append(row)
    validate_grid(rows)
    check_artifacts(plan, protocol["frozen_artifacts_with_git_identities"])
    summary = {
        "schema_version": "document-modalities-result-1.0",
        "plan_sha256": plan_sha,
        "protocol_sha256": protocol_sha,
        "plan_fingerprint": protocol["plan_fingerprint"],
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "unique_pdf_variants": 4,
        "unique_content_families": 1,
        "process_repeats": 2,
        "planned_attempts": 16,
        "rows": len(rows),
        "native_attempt_slots": 8,
        "pretrained_ocr_attempt_slots": 8,
        "new_docling_or_vlm_calls": 0,
        "scoring_wall_seconds": time.perf_counter() - started,
        "comparison_call_seconds": sum(row["scoring_seconds"] for row in rows),
        "scoring_peak_self_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        "frozen_artifacts_unchanged_after_scoring": True,
        "inspection": inspection,
        "summaries": summarize(rows),
        "scope_limits": protocol["scope_limits"],
        "all_attempt_details": [identity(output / (row["id"] + ".json")) for row in rows],
        "errors": [row["id"] for row in rows if row["acquisition_error"] or row["scoring_error"]],
        "qualification_complete": False,
    }
    write_json(output / "summary.json", summary)
    print(
        json.dumps(
            {
                "summary": identity(output / "summary.json"),
                "summaries": summary["summaries"],
                "errors": summary["errors"],
            },
            indent=2,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "execute", "score"))
    parser.add_argument("--plan-sha256")
    parser.add_argument("--protocol-sha256")
    args = parser.parse_args()
    if args.mode == "prepare":
        prepare()
    elif args.mode == "execute":
        execute(args.plan_sha256, args.protocol_sha256)
    else:
        score(args.plan_sha256, args.protocol_sha256)


if __name__ == "__main__":
    main()
