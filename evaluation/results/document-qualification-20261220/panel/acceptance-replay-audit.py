import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path.cwd()
HERE = ROOT / "evaluation/results/document-loss-replay-20261220"

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw, usedforsecurity=False).hexdigest()

def identity(path):
    raw = path.read_bytes()
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "git_blob_sha": blob(raw)}

def checked_json(path, expected):
    raw = path.read_bytes()
    assert blob(raw) == expected, str(path)
    return json.loads(raw)

def verify_inventory(root, inventory):
    for row in inventory:
        found = identity(root / row["path"])
        assert all(found[key] == row[key] for key in found), row["path"]

index = checked_json(HERE / "artifact-index.json", "beac694680a94c38d39607a96b6a49c3647c360d")
verify_inventory(HERE, index["files"])
plan = checked_json(HERE / "plan.json", "aebf4aa4dda8626303efc41b4435e469bccb534f")
summary = checked_json(HERE / "observed/summary.json", "8ec98b13bf147b21161c37fbba1cade1f7eac3a3")
started = checked_json(HERE / "observed/started.json", "9179e5e72c59b8c321ae47477edc2717b07335bd")
verify_inventory(ROOT, plan["input_inventory"])
verify_inventory(HERE / "observed", summary["output_inventory"])
assert identity(Path(sys.executable).resolve()) == plan["runtime"]["executable_identity"]
assert importlib.metadata.version("jsonschema") == plan["runtime"]["jsonschema"]
assert identity(ROOT / "tools/workbench.py")["git_blob_sha"] == "e7cca7bbf5a79fc8e6cbc8fcfd710e8533a49b00"
assert started["plan_sha256"] == identity(HERE / "plan.json")["sha256"] == summary["plan_sha256"]
assert plan["prepared_at_utc"] < started["started_at_utc"]
historical = json.loads((ROOT / "evaluation/results/document-timeline-pilot-20261213/observed/execution-summary.json").read_bytes())
assert historical["measurements_by_attempt"] == summary["historical_extraction_measurements"]["measurements_by_attempt"]
rows = [json.loads((HERE / "observed" / item["path"]).read_bytes()) for item in summary["output_inventory"] if item["path"].endswith(".json") and item["path"] != "started.json"]
assert len(rows) == 12
wanted = {(p["case_id"], p["arm"]): p for p in plan["pairs"]}
assert len(wanted) == len({(r["case_id"], r["arm"]) for r in rows}) == 12
for row in rows:
    pair = wanted[row["case_id"], row["arm"]]
    result = row["comparison"]
    assert row["extraction_status"] == "completed" and row["acquisition_error"] is None and row["scoring_error"] is None
    for side, name, expected in (("reference", row["case_id"] + "--reference.txt", pair["reference_sha256"]), ("derived", row["case_id"] + "--" + row["arm"] + ".txt", pair["retained_raw_text_sha256"])):
        raw = (HERE / "observed" / name).read_bytes()
        assert raw == result[side]["text"].encode("utf-8")
        assert len(raw) == result[side]["bytes"]
        assert hashlib.sha256(raw).hexdigest() == result[side]["sha256"] == expected
        assert result[side]["d1"]["observations"] == []
        assert result[side]["d1"]["no_supported_observation"] is True
    assert result["reading_order_preserved"] is None
    assert result["reading_order_unavailable_reason"] == "no_reference_contexts"
    assert all(all(value[k] == 0 for k in ("reference", "derived", "retained", "lost", "introduced")) and value["retention_fraction"] is None for value in result["features"].values())
    chronology = result["chronology"]
    assert chronology["status"] == "no_reference_pairs" and chronology["reference_pairs"] == 0
    assert len(chronology["reference_linkage"]["annotations"]) == 1
    assert chronology["derived_linkage"]["annotations"] == []
    assert all(segment["status"] == "abstained" and segment["reasons"] == ["unsupported_clause"] for segment in chronology["derived_linkage"]["segments"])
arms = {}
for arm in ("native-pdfium", "docling-500m"):
    chosen = [r for r in rows if r["arm"] == arm]
    original = [r["comparison"]["chronology"]["reference_linkage"] for r in chosen]
    derivative = [r["comparison"]["chronology"]["derived_linkage"] for r in chosen]
    measured = {"pairs": len(chosen), "reference_annotations": sum(len(v["annotations"]) for v in original), "reference_recognised": sum(v["status"] == "recognised" for v in original), "reference_partial": sum(v["status"] == "partial" for v in original), "derived_annotations": sum(len(v["annotations"]) for v in derivative), "derived_abstained_pages": sum(v["status"] == "abstained" for v in derivative), "derived_unsupported_segments": sum(len(v["segments"]) for v in derivative)}
    assert measured == {"pairs": 6, "reference_annotations": 6, "reference_recognised": 4, "reference_partial": 2, "derived_annotations": 0, "derived_abstained_pages": 6, "derived_unsupported_segments": 21}
    reported = summary["summaries"][arm]
    assert reported["planned_pairs"] == reported["retained_pair_records"] == reported["scoring_completed"] == 6
    assert reported["unscorable_planned_pairs"] == 0 and reported["complete_comparison_denominator"] is True
    assert reported["linkage"]["derived"]["segment_reasons"] == {"unsupported_clause": 21}
    assert reported["reading_order"] == {"True": 0, "False": 0, "None": 6}
    assert all(v["reference"] == 0 and v["retention_fraction"] is None and v["reference_zero_cases"] == 6 for v in reported["features"].values())
    assert reported["chronology"]["reference_pairs"] == 0 and reported["chronology"]["retention_fraction"] is None
    arms[arm] = measured
tests = subprocess.run([sys.executable, "-m", "unittest", "-v", "test_replay"], cwd=HERE, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), capture_output=True, text=True, timeout=10)
assert tests.returncode == 0, tests.stderr
print(json.dumps({"status":"passed","runtime":{"python":sys.version,"platform":platform.platform()},"artifact_files_verified":len(index["files"]),"frozen_inputs_verified":len(plan["input_inventory"]),"output_inventory_files_verified":len(summary["output_inventory"]),"extra_dependency_verified":"tools/workbench.py","pairs_verified":len(rows),"source_bytes_match_all_witnesses":True,"per_arm_reconciliation":arms,"boundary_tests":{"exit_code":tests.returncode,"stdout":tests.stdout,"stderr":tests.stderr},"scope":"Independent byte/accounting reconciliation and repetition of four author boundary tests; no model, extraction, or replay scoring repeated."}, indent=2))
