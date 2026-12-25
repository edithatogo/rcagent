"""Post-hoc raw-text replay of six retained pages; no extraction or model run."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import resource
import runpy
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PILOT = Path("evaluation/results/document-timeline-pilot-20261213")
FIXTURE = Path("tests/fixtures/document-timeline-pilot")
REVIEWED_COMMIT = "b620cdd787d1fcc155adaadb77152440faa2178f"
CASES = (
    "affirmed-clocks", "negated-event", "recording-only",
    "uncertain-clock", "unicode-planned", "two-column",
)
ARMS = ("native-pdfium", "docling-500m")
FEATURES = ("date", "clock", "quantity_value", "unit", "polarity", "attribution", "observations", "contexts")
SOURCE_PATHS = (
    "tools/document_information_loss.py", "tools/doclang_projection.py",
    "tools/document_grounding.py", "tools/faw08_d1_extraction.py",
    "tools/timeline_linkage.py", "tools/faw09_d2_timeline.py",
    "tools/faw09_d2_clock.py", "tools/faw07_d0_demo.py",
    "tools/evidence_core.py", "tools/json_shapes.py",
    "tests/test_document_information_loss.py", "tests/test_doclang_table_projection.py",
    "conductor/schemas/safety-work.schema.json", "uv.lock", "pyproject.toml",
)
EXPECTED_BLOBS = {
    "tools/document_information_loss.py": "3ced03637de9e5fdf7f7da1e77e68341f03f31b5",
    "tests/test_document_information_loss.py": "0f9a295ee63525913365ff343452300e737ebc16",
    "tools/doclang_projection.py": "69b76d252a1e33261cf730e2f84e4e6e3733372e",
    str(PILOT / "evaluate.py"): "ba7df6948427673d01121394c03edf8e5772dd5f",
}


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def identity(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw, usedforsecurity=False)
    return {"bytes": len(raw), "sha256": sha(raw), "git_blob_sha": blob.hexdigest()}


def read_json(path: Path):
    return json.loads(path.read_bytes())


def write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def reference_bytes(case: dict) -> bytes:
    text = case.get("reference_text")
    if type(text) is not str or not text:
        raise ValueError("literal reference text is required")
    return text.encode("utf-8")


def validate_pairs(pairs: list[dict]) -> None:
    wanted = {(case, arm) for case in CASES for arm in ARMS}
    actual = {(row["case_id"], row["arm"]) for row in pairs}
    if len(pairs) != 12 or actual != wanted:
        raise ValueError("complete twelve-pair inventory is required")


def check_inventory(root: Path, inventory: list[dict]) -> None:
    for row in inventory:
        observed = identity(root / row["path"])
        if any(observed[key] != row[key] for key in observed):
            raise ValueError("frozen input changed: " + row["path"])


def prepare(path: Path) -> None:
    reference = read_json(ROOT / FIXTURE / "reference.json")
    authoring = read_json(ROOT / FIXTURE / "authoring.json")
    if tuple(case["id"] for case in reference["cases"]) != CASES:
        raise ValueError("six retained references changed")
    if sha((ROOT / FIXTURE / "reference.json").read_bytes()) != "c3c184452494afbfd4d89d18b9a35ef1440776b902dbe254e4d1fc925e2c1cfa":
        raise ValueError("literal reference identity mismatch")
    if sha((ROOT / FIXTURE / "authoring.json").read_bytes()) != "16087e2da23615233f3d6d4d12e849ede025fa80d0e6d84240f4867cc1ef1677":
        raise ValueError("authoring identity mismatch")
    historical = read_json(ROOT / PILOT / "observed/evaluation.json")
    if sha((ROOT / PILOT / "observed/evaluation.json").read_bytes()) != "76d5679509431fa6be8178acb1b6b482c8e95dfb7ed0555e2936e6a50b7cf4f4":
        raise ValueError("retained historical evaluation identity mismatch")
    old = {(row["case_id"], row["arm"]): row for row in historical["observations"]}
    paths = {Path(p) for p in SOURCE_PATHS}
    paths.update((Path(__file__).relative_to(ROOT), (HERE / "test_replay.py").relative_to(ROOT)))
    paths.update(PILOT / p for p in ("evaluate.py", "observed/evaluation.json", "observed/execution-summary.json", "run-plan.json", "post-run-plan.json"))
    paths.update(p.relative_to(ROOT) for p in (ROOT / PILOT / "observed/outputs").rglob("*") if p.is_file())
    paths.update((FIXTURE / "reference.json", FIXTURE / "authoring.json"))
    for row in authoring["files"]:
        for kind in ("pdf", "png"):
            source = FIXTURE / row[kind]["path"]
            observed = identity(ROOT / source)
            if observed["bytes"] != row[kind]["bytes"] or observed["sha256"] != row[kind]["sha256"]:
                raise ValueError("authored source bytes changed")
            paths.add(source)
    inventory = [dict(path=str(p), **identity(ROOT / p)) for p in sorted(paths)]
    for name, expected in EXPECTED_BLOBS.items():
        if identity(ROOT / name)["git_blob_sha"] != expected:
            raise ValueError("requested evaluator source identity mismatch: " + name)
    pairs = []
    for index, case in enumerate(reference["cases"]):
        for arm in ARMS:
            before = old[case["id"], arm]
            pairs.append({"case_id": case["id"], "arm": arm,
                "reference_field": f"cases[{index}].reference_text",
                "reference_sha256": sha(reference_bytes(case)),
                "reference_bytes": len(reference_bytes(case)),
                "retained_raw_text_sha256": before["raw_sha256"],
                "historical_paragraph_source": before["extraction"]["source"],
                "historical_paragraph_is_replay_input": False})
    validate_pairs(pairs)
    plan = {"schema_version": "document-loss-replay-plan-1.0", "prepared_at_utc": datetime.now(timezone.utc).isoformat(),
        "date_basis": "Australia/Brisbane", "ownership": "Track 19; Track 20 algorithms unchanged",
        "design": "Post-hoc replay of all six visible 13 December development pages, one authored style family; not new samples or inference.",
        "reviewed_source_commit": REVIEWED_COMMIT, "source_identity_rule": "Exact blobs/digests below, including the new replay driver and test source.",
        "input_inventory": inventory, "pairs": pairs, "expected_pairs": 12, "original_pages": 6, "authored_style_families": 1,
        "text_view": "No normalization: exact UTF-8 literal reference field, retained native text bytes, and unchanged profile-1.0 projection text from retained Docling exports.",
        "projection": "Reuse retained evaluate.py model_text helper, which calls existing project_doclang_page with profile 1.0 and validates receipts/source hashes; never call its main or paragraph helper.",
        "scoring": "compare_document_text on every pair, compare_chronology=True. Preserve all feature counts, D1 observations, D2 linkage/segments, unavailable/failed cases and zero denominators. Never treat zero supported reference features/pairs as perfect retention.",
        "known_measurement_limits_before_replay": ["All six reference cases use Z-suffix ISO clocks, outside D1 clock recognition in the retained regression.", "Each reference is one event clause; pairwise chronology may have no reference pairs.", "Original pilot used whitespace collapse; this raw-text condition does not supersede or normalize that historical result.", "No actual values/units/table/handwriting/scanned-page challenge is added."],
        "missingness": "A failed derivative acquisition/projection is retained as a failed extraction with the reference denominator; a scoring exception remains an explicit unscorable planned pair.",
        "timing": "Record current admission/projection time and each scoring call separately. Historical extraction/inference/postprocessing wall/RSS remain identified historical receipts. Current process peak RSS is replay-only, not target-device qualification.",
        "new_extractions": 0, "new_model_calls": 0, "clinical_records": 0, "private_inputs": False,
        "test_scope": "Four synthetic replay-boundary tests; not four document observations.",
        "runtime": {"python": sys.version, "executable": sys.executable, "executable_identity": identity(Path(sys.executable).resolve()), "platform": platform.platform(), "jsonschema": importlib.metadata.version("jsonschema")}}
    write_json(path, plan)
    print(json.dumps({"plan": str(path), **identity(path)}))


def summarize(rows: list[dict]) -> dict:
    validate_pairs(rows)
    summary = {}
    for arm in ARMS:
        selected = [row for row in rows if row["arm"] == arm]
        compared = [row["comparison"] for row in selected if row["comparison"] is not None]
        metrics = {}
        for feature in FEATURES:
            counts = {key: sum(result["features"][feature][key] for result in compared)
                for key in ("reference", "derived", "retained", "lost", "introduced")}
            counts["retention_fraction"] = counts["retained"] / counts["reference"] if counts["reference"] else None
            counts["reference_supported_cases"] = sum(result["features"][feature]["reference"] > 0 for result in compared)
            counts["reference_zero_cases"] = sum(result["features"][feature]["reference"] == 0 for result in compared)
            metrics[feature] = counts
        chronology = {key: sum(result["chronology"][key] for result in compared)
            for key in ("reference_pairs", "retained_pairs", "lost_pairs", "unscorable_pairs", "certainty_changes")}
        chronology["introduced_pairs_on_scorable_comparisons"] = sum(result["chronology"]["introduced_pairs"] for result in compared if result["chronology"]["introduced_pairs"] is not None)
        chronology["introduced_pairs_unavailable_cases"] = sum(result["chronology"]["introduced_pairs"] is None for result in compared)
        chronology["statuses"] = dict(Counter(result["chronology"]["status"] for result in compared))
        chronology["retention_fraction"] = chronology["retained_pairs"] / chronology["reference_pairs"] if chronology["reference_pairs"] else None
        linkage = {}
        for side in ("reference", "derived"):
            values = [result["chronology"][side + "_linkage"] for result in compared]
            linkage[side] = {
                "statuses": dict(Counter(value["status"] if value is not None else "unavailable" for value in values)),
                "segment_statuses": dict(Counter(segment["status"] for value in values if value is not None for segment in value["segments"])),
                "segment_reasons": dict(Counter(reason for value in values if value is not None for segment in value["segments"] for reason in segment["reasons"])),
            }
        summary[arm] = {"planned_pairs": 6, "retained_pair_records": len(selected), "scoring_completed": len(compared), "unscorable_planned_pairs": 6 - len(compared),
            "complete_comparison_denominator": len(compared) == 6, "features": metrics, "chronology": chronology, "linkage": linkage,
            "exact_raw_text_cases": sum(result["text_fidelity"]["exact"] is True for result in compared),
            "reading_order": {str(value): sum(result["reading_order_preserved"] is value for result in compared) for value in (True, False, None)},
            "reading_order_unavailable_reasons": dict(Counter(result["reading_order_unavailable_reason"] for result in compared if result["reading_order_preserved"] is None)),
            "downstream_statuses": dict(Counter(result["downstream_status"] for result in compared)),
            "scoring_seconds": sum(row["scoring_seconds"] for row in selected)}
    return summary


def run(plan_path: Path, expected: str, output: Path) -> None:
    if sha(plan_path.read_bytes()) != expected:
        raise ValueError("held plan identity mismatch")
    plan = read_json(plan_path)
    validate_pairs(plan["pairs"])
    check_inventory(ROOT, plan["input_inventory"])
    if identity(Path(sys.executable).resolve()) != plan["runtime"]["executable_identity"]:
        raise ValueError("frozen interpreter changed")
    output.mkdir(exist_ok=False)
    write_json(output / "started.json", {"plan_sha256": expected, "started_at_utc": datetime.now(timezone.utc).isoformat(), "expected_pairs": 12})
    started = time.perf_counter()
    sys.path.insert(0, str(ROOT))
    from tools.document_information_loss import compare_document_text
    helpers = runpy.run_path(str(ROOT / PILOT / "evaluate.py"), run_name="retained_pilot_helpers")
    reference = read_json(ROOT / FIXTURE / "reference.json")
    cases = {row["id"]: row for row in reference["cases"]}
    artifacts = {row["case_id"]: row for row in read_json(ROOT / FIXTURE / "authoring.json")["files"]}
    historical = read_json(ROOT / PILOT / "observed/execution-summary.json")
    observations = []
    for pair in plan["pairs"]:
        case_id, arm = pair["case_id"], pair["arm"]
        original = reference_bytes(cases[case_id])
        if sha(original) != pair["reference_sha256"]:
            raise ValueError("frozen literal changed")
        row = dict(pair, extraction_status="completed", comparison=None, acquisition_error=None, scoring_error=None, scoring_seconds=0.0)
        admission_start = time.perf_counter()
        derived = None
        try:
            if arm == "native-pdfium":
                folder = ROOT / PILOT / "observed/outputs" / ("native-" + case_id)
                receipt = read_json(folder / "receipt.json")
                derived = helpers["checked_output"](folder / "native-text.txt", receipt["output"])
                if receipt["mode"] != "native" or receipt["status"] != "native_extraction_completed" or receipt["input_sha256"] != artifacts[case_id]["pdf"]["sha256"]:
                    raise ValueError("native receipt lineage mismatch")
                row["provenance"] = {"source_attempt_id": "native-" + case_id, "raw_file": str((folder / "native-text.txt").relative_to(ROOT)), "receipt": str((folder / "receipt.json").relative_to(ROOT)), "receipt_identity": identity(folder / "receipt.json")}
            else:
                text, provenance = helpers["model_text"](ROOT / PILOT / "observed", case_id, artifacts[case_id])
                derived = text.encode("utf-8")
                row["provenance"] = dict(provenance, source_attempt_id="infer-" + case_id, post_attempt_id="post-" + case_id)
            if sha(derived) != pair["retained_raw_text_sha256"]:
                raise ValueError("raw witness differs from retained historical raw-text identity")
        except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
            row["extraction_status"] = "failed"
            row["acquisition_error"] = {"type": type(exc).__name__, "message": str(exc)}
        row["admission_projection_seconds"] = time.perf_counter() - admission_start
        score_start = time.perf_counter()
        try:
            row["comparison"] = compare_document_text(original, derived, reference_sha256=sha(original), derived_sha256=None if derived is None else sha(derived), case_id=case_id, extraction_status=row["extraction_status"], compare_chronology=True)
        except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
            row["scoring_error"] = {"type": type(exc).__name__, "message": str(exc)}
        row["scoring_seconds"] = time.perf_counter() - score_start
        row["source_id_mapping"] = {"evaluator_reference": "reference", "literal_origin": pair["reference_field"], "evaluator_derived": "derived", "historical_source_id": pair["historical_paragraph_source"]["id"], "historical_source_is_different_text_view": True}
        witness = output / (case_id + "--reference.txt")
        if not witness.exists():
            with witness.open("xb") as stream:
                stream.write(original)
        if derived is not None:
            witness = output / (case_id + "--" + arm + ".txt")
            with witness.open("xb") as stream:
                stream.write(derived)
            row["derived_witness"] = dict(path=witness.name, **identity(witness))
        write_json(output / (case_id + "--" + arm + ".json"), row)
        observations.append(row)
    check_inventory(ROOT, plan["input_inventory"])
    summary = {"schema_version": "document-loss-replay-result-1.0", "plan_sha256": expected, "source_sha256": sha(Path(__file__).read_bytes()),
        "design": plan["design"], "text_view": plan["text_view"], "planned_pairs": 12, "completed_pair_records": len(observations),
        "new_extractions": 0, "new_model_calls": 0, "new_samples": 0, "clinical_records": 0,
        "all_frozen_inputs_unchanged_after_replay": True, "summaries": summarize(observations),
        "historical_extraction_measurements": {"source": str(PILOT / "observed/execution-summary.json"), "source_identity": identity(ROOT / PILOT / "observed/execution-summary.json"), "measured_on": "13 December historical extraction/inference/postprocessing processes", "measurements_by_attempt": historical["measurements_by_attempt"]},
        "current_replay_measurements": {"runtime": plan["runtime"], "elapsed_seconds": time.perf_counter() - started, "scoring_seconds": sum(row["scoring_seconds"] for row in observations), "admission_projection_seconds": sum(row["admission_projection_seconds"] for row in observations), "peak_process_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024), "scope": "One local replay process; timings are scoring/admission only, never extraction or target-device qualification. Total starts after preflight input verification and includes helper imports/output writing."},
        "limitations": plan["known_measurement_limits_before_replay"] + ["Post-hoc visible development replay; prior outputs were known before this plan.", "Zero feature/pair denominators are unavailable, not perfect preservation.", "All returned D1 observations and D2 linkage/segment abstentions remain in the twelve per-pair receipts.", "No character/whitespace/clock repair, no rerun, no new rights or modality admission, no clinical or hardware qualification."],
        "output_inventory": [dict(path=p.name, **identity(p)) for p in sorted(output.iterdir()) if p.is_file()]}
    write_json(output / "summary.json", summary)
    print(json.dumps({"summary": str(output / "summary.json"), "summary_identity": identity(output / "summary.json"), "summaries": summary["summaries"]}, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_command = commands.add_parser("prepare")
    prepare_command.add_argument("--plan", type=Path, required=True)
    run_command = commands.add_parser("run")
    run_command.add_argument("--plan", type=Path, required=True)
    run_command.add_argument("--plan-sha256", required=True)
    run_command.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.plan)
    else:
        run(args.plan, args.plan_sha256, args.output_dir)


if __name__ == "__main__":
    main()
