from collections import Counter
import base64
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import sys

ROOT = Path.cwd()
HERE = ROOT / "evaluation/results/doclang-tables-20261220/native-runtime/attempt2"
BASE = HERE.parent

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw, usedforsecurity=False).hexdigest()

def checked(path, expected):
    raw = path.read_bytes()
    assert blob(raw) == expected, str(path)
    return json.loads(raw)

index = checked(HERE / "artifact-git-index.json", "e774e3d8a1087217a28946b467e910c06d4ad1b7")
assert len(index["files"]) == index["file_count"] == 158
for name, expected in index["files"].items():
    assert blob((HERE / name).read_bytes()) == expected, name
plan = checked(BASE / "plan.json", "abfe7e73a83cea0118de4f07a3172be1b4ea6467")
summary = checked(HERE / "summary.json", "0f89ff64169cabdac5bf0e724a5482a6b1423ebe")
runtime = checked(HERE / "runtime-inventory.json", "4c238b03740a2bfedd85767da116f5b0eb92bf1c")
assert blob((ROOT / "tools/document_run.py").read_bytes()) == "b84d795b5194bb2e220f9e039e6926431f1078e7"
assert blob((ROOT / "tools/doclang_projection.py").read_bytes()) == "69b76d252a1e33261cf730e2f84e4e6e3733372e"
assert blob((ROOT / "evaluation/results/document-timeline-pilot-20261213/produce.py").read_bytes()) == "381b82aa0c9ba8473632ac8de3e0544e4f32a963"
from tools.document_run import inspect_document_run

inspections = {}
artifact_paths = {}
for run_id, receipt_name, expected_blob in (
    ("native-post-attempt2", "native-inspection.json", "78e40eb872b242a06611c9f0afe918b877f04e4f"),
    ("profile10-attempt2", "profile-1.0-inspection.json", "621d7b3d737f62416d845599a13b63d081371a65"),
    ("profile11-attempt2", "profile-1.1-inspection.json", "3ce7c1c7b5196ecb3a1c57930ba2f5202ede900f"),
):
    held = checked(HERE / receipt_name, expected_blob)["inspection"]
    observed = inspect_document_run(HERE / "ledgers" / run_id, expected_plan_fingerprint=held["plan_fingerprint"])
    assert observed == held
    assert observed["expected_attempts"] == 10 and observed["all_results_retained"]
    assert all(row["execution_observed"] is True for row in observed["attempts"])
    inspections[run_id] = dict(Counter(row["disposition"] for row in observed["attempts"]))
    run_plan = json.loads((HERE / "ledgers" / run_id / "plan.json").read_bytes())
    assert [row["id"] for row in run_plan["attempts"]] == [row["id"] for row in plan["cases"]]
    for item in run_plan["artifacts"]:
        raw = Path(item["path"]).read_bytes()
        assert len(raw) == item["bytes"] and hashlib.sha256(raw).hexdigest() == item["sha256"]
        artifact_paths[item["path"]] = item["sha256"]
site = Path("/tmp/rcagent-doclang-native-20261220-attempt2/venv/lib/python3.12/site-packages")
env = site.parents[2]
expected_packages = {row["name"]: row["version"] for row in runtime["distributions"]}
observed_packages = {}
record_files = 0
for dist in importlib.metadata.distributions(path=[str(site)]):
    name = re.sub(r"[-_.]+", "-", dist.metadata["Name"].lower())
    observed_packages[name] = dist.version
    receipt_row = next(row for row in runtime["distributions"] if row["name"] == name)
    checked_files = 0
    unhashed = 0
    for item in dist.files or []:
        path = Path(dist.locate_file(item)).resolve()
        assert path.is_relative_to(env)
        if str(item).endswith(".dist-info/RECORD"):
            raw = path.read_bytes()
            assert hashlib.sha256(raw).hexdigest() == receipt_row["record"]["sha256"]
            assert len(raw) == receipt_row["record"]["bytes"]
        if item.hash is None:
            unhashed += 1
            continue
        raw = path.read_bytes()
        digest = base64.urlsafe_b64encode(hashlib.new(item.hash.mode, raw).digest()).rstrip(b"=").decode()
        assert digest == item.hash.value and (item.size is None or item.size == len(raw))
        checked_files += 1
    assert checked_files == receipt_row["record_hashed_files_checked"]
    assert unhashed == receipt_row["unhashed_record_entries"]
    record_files += checked_files
assert observed_packages == expected_packages and len(observed_packages) == 37 and record_files == 4767
lock = (ROOT / "evaluation/results/granite-docling-500m-20261202/requirements-post.lock").read_bytes()
assert hashlib.sha256(lock).hexdigest() == runtime["lock_sha256"]
assert dict(re.findall(r"^([a-z0-9-]+)==([^\s]+)", lock.decode(), re.MULTILINE)) == observed_packages
for name, meta in runtime["source_files"].items():
    raw = (site / name).read_bytes()
    assert len(raw) == meta["bytes"] and hashlib.sha256(raw).hexdigest() == meta["sha256"] and blob(raw) == meta["git_blob"]
assert hashlib.sha256(Path(runtime["python_executable"]).read_bytes()).hexdigest() == runtime["python_executable_sha256"]
native_counts = Counter()
profile_counts = {"1.0": Counter(), "1.1": Counter()}
positive_cells = 0
positive_slots = 0
projection_rss = set()
for case in plan["cases"]:
    name = case["id"]
    source = (BASE / case["path"]).read_bytes()
    assert blob(source) == case["git_blob"]
    folder = HERE / "observed" / name
    wrapped = (folder / "post-input.txt").read_bytes()
    assert wrapped == source + b"<|end_of_text|>"
    page = (folder / "page-witness.txt").read_bytes()
    assert page == ("NONRASTER DECLARED PAGE WITNESS " + name + "\n").encode()
    native = json.loads((folder / "native/receipt.json").read_bytes())
    assert native["mode"] == "post" and native["input_sha256"] == hashlib.sha256(wrapped).hexdigest()
    assert native["model_executed"] is False and native["consumer_laptop_or_actions_measurement"] is False
    native_counts[native["status"]] += 1
    reported = next(row for row in summary["cases"] if row["id"] == name)
    assert reported["native_status"] == native["status"]
    if native["status"] == "upstream_deserialization_completed":
        raw_export = (folder / "native/docling-document.json").read_bytes()
        assert len(raw_export) == native["export"]["bytes"]
        assert hashlib.sha256(raw_export).hexdigest() == native["export"]["sha256"]
        assert native["parser_options"] == plan["parser_options"]
        exported = json.loads(raw_export)
        assert exported["version"] == "1.12.0"
    else:
        assert name == "authored-unescaped" and native["status"] == "failed"
        assert not (folder / "native/docling-document.json").exists()
    for version in ("1.0", "1.1"):
        result = json.loads((folder / ("projection-" + version + ".json")).read_bytes())
        profile_counts[version][result["status"]] += 1
        projection_rss.add(result["peak_rss_bytes"])
        assert result["status"] == reported["profiles"][version]["status"]
        assert result["source_pixels_verified"] is False and result["model_executed"] is False
        assert result["projection_called"] is (native["status"] == "upstream_deserialization_completed")
        if result["status"] != "accepted":
            continue
        assert version == "1.1" and case["expected_projection"] == "accept"
        out = result["projection"]
        text = out["derived_text"].encode()
        assert text == (folder / ("derived-" + version + ".txt")).read_bytes()
        assert out["derived_text"] == case["expected_text"] and result["expected_literal_and_topology_match"] is True
        assert out["export_sha256"] == native["export"]["sha256"]
        grounding = out["grounding"]
        assert grounding["document"]["sha256"] == "sha256:" + hashlib.sha256(source).hexdigest()
        assert grounding["pages"][0]["sha256"] == "sha256:" + hashlib.sha256(page).hexdigest()
        assert all(grounding[k] is False for k in ("rendering_verified","image_dimensions_verified","transcription_verified","semantic_alignment_verified","reading_order_verified","document_coverage_verified","extraction_executed","model_executed"))
        table = out["tables"][0]
        assert table["num_rows"] == case["expected_rows"] and table["num_cols"] == case["expected_cols"]
        assert len(table["cells"]) == case["expected_physical_cells"] and table["cell_geometry_verified"] is False
        for cell in table["cells"]:
            assert text[cell["start_byte"]:cell["end_byte"]].decode() == cell["text"]
            assert cell["doclang_bbox"] is None and cell["source_bbox"] is None
            raw_cell = exported["tables"][0]["data"]["table_cells"][int(cell["source_ref"].rsplit("/", 1)[-1])]
            assert cell["text"] == raw_cell["text"]
            assert (cell["start_row"],cell["end_row"],cell["start_col"],cell["end_col"]) == tuple(raw_cell[k] for k in ("start_row_offset_idx","end_row_offset_idx","start_col_offset_idx","end_col_offset_idx"))
        positive_cells += len(table["cells"])
        positive_slots += table["grid_slots"]
assert dict(native_counts) == summary["native_status_counts"] == {"upstream_deserialization_completed":9,"failed":1}
assert {k:dict(v) for k,v in profile_counts.items()} == summary["profile_status_counts"]
assert positive_cells == 17 and positive_slots == 20
ragged = json.loads((HERE / "observed/authored-ragged/native/docling-document.json").read_bytes())["tables"][0]["data"]
assert len(ragged["table_cells"]) == 3 and len(ragged["grid"]) == 2 and all(len(row) == 2 for row in ragged["grid"])
assert ragged["grid"][1][1]["text"] == "" and ragged["grid"][1][1] not in ragged["table_cells"]
assert json.loads((HERE / "observed/authored-ragged/projection-1.1.json").read_bytes())["status"] == "rejected"
print(json.dumps({"status":"passed","runtime":{"python":sys.version,"platform":platform.platform()},"indexed_files_verified":158,"distinct_plan_artifact_paths_verified":len(artifact_paths),"installed_distributions_verified":37,"installed_RECORD_hashes_verified":record_files,"source_files_verified":runtime["source_files"],"ledger_slots_verified":30,"ledger_dispositions":inspections,"native_status_counts":dict(native_counts),"profile_status_counts":{k:dict(v) for k,v in profile_counts.items()},"accepted_physical_cells_with_fresh_utf8_slices":positive_cells,"accepted_logical_grid_slots":positive_slots,"all_accepted_cell_boxes_remain_null":True,"ragged_grid_only_fill_rejected":True,"projection_process_peak_rss_observations":sorted(projection_rss),"scope":"Byte/runtime self-consistency, ledger inspection and result accounting only. No native parser, projection, extraction or model rerun; no pixel or device qualification."},indent=2))
