"""Ten frozen DocLang fixtures through existing post and projection boundaries."""
from __future__ import annotations

from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import resource
import sys
import time

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
REPO = HERE.parents[4]
sys.path.insert(0, str(REPO))
from tools import document_run, doclang_projection
from tools.evidence_core import fingerprint

PLAN_SHA256 = "e2a1f895e503aff27f29f519796322c35593eb2ab01b8510a22da8671c2219e5"
POST_SITE = Path("/tmp/rcagent-doclang-native-20261220-attempt2/venv/lib/python3.12/site-packages")
PRODUCER = REPO / "evaluation/results/document-timeline-pilot-20261213/produce.py"
OBSERVED = HERE / "observed"
LEDGERS = HERE / "ledgers"


def load(path: Path):
    return json.loads(path.read_bytes())


def write(path: Path, value: object) -> None:
    with path.open("x") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def artifact(identity: str, path: Path) -> dict:
    path = path.resolve(strict=True)
    raw = path.read_bytes()
    return {"id": identity, "path": str(path), "sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def cases() -> list:
    raw = (BASE / "plan.json").read_bytes()
    if sha256(raw).hexdigest() != PLAN_SHA256:
        raise RuntimeError("frozen fixture plan changed")
    result = json.loads(raw)["cases"]
    if len(result) != 10:
        raise RuntimeError("fixed case denominator changed")
    for case in result:
        raw = (BASE / case["path"]).read_bytes()
        if sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != case["git_blob"]:
            raise RuntimeError("frozen fixture bytes changed")
    return result


def common_artifacts() -> list:
    paths = [
        ("python", Path(sys.executable).resolve()),
        ("harness", Path(__file__)),
        ("producer", PRODUCER),
        ("network-helper", REPO / "evaluation/results/granite-docling-500m-20261202/experiment.py"),
        ("projection", REPO / "tools/doclang_projection.py"),
        ("grounding", REPO / "tools/document_grounding.py"),
        ("evidence", REPO / "tools/evidence_core.py"),
        ("json-shapes", REPO / "tools/json_shapes.py"),
        ("runner", REPO / "tools/document_run.py"),
        ("capture", REPO / "tools/server_process.py"),
        ("post-lock", REPO / "evaluation/results/granite-docling-500m-20261202/requirements-post.lock"),
        ("runtime", HERE / "runtime-inventory.json"),
        ("fixture-plan", BASE / "plan.json"),
    ]
    for case in cases():
        identity = case["id"]
        paths.extend([
            ("raw-" + identity, BASE / case["path"]),
            ("post-" + identity, OBSERVED / identity / "post-input.txt"),
            ("page-" + identity, OBSERVED / identity / "page-witness.txt"),
        ])
    return [artifact(name, path) for name, path in paths]


def batch_plan(identity: str, attempts: list, artifacts: list) -> dict:
    return {"schema_version": "document-run-plan-1.0", "privacy_mode": "generated-synthetic-only",
            "run_id": identity, "artifacts": artifacts, "attempts": attempts}


def attempt(identity: str, argv: list[str]) -> dict:
    return {"id": identity, "argv": argv, "environment": {
        "PYTHONPATH": str(POST_SITE) + ":" + str(REPO), "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1", "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1",
        "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"},
        "timeout_seconds": 60, "output_limit_bytes": 65536}


def prepare() -> None:
    OBSERVED.mkdir(mode=0o700)
    LEDGERS.mkdir(mode=0o700)
    inv = load(HERE / "runtime-inventory.json")
    if inv["distribution_count"] != 37 or inv["record_hash_mismatches"]:
        raise RuntimeError("runtime integrity receipt not accepted")
    attempts = []
    python = str(Path(sys.executable).resolve())
    for case in cases():
        directory = OBSERVED / case["id"]
        directory.mkdir(mode=0o700)
        wrapped = (BASE / case["path"]).read_bytes() + b"<|end_of_text|>"
        (directory / "post-input.txt").write_bytes(wrapped)
        (directory / "page-witness.txt").write_bytes(
            ("NONRASTER DECLARED PAGE WITNESS " + case["id"] + "\n").encode())
        attempts.append(attempt(case["id"], [python, "-S", str(PRODUCER), "post",
            "--input", str(directory / "post-input.txt"), "--input-sha256", sha256(wrapped).hexdigest(),
            "--output", str(directory / "native")]))
    plan = batch_plan("native-post-attempt2", attempts, common_artifacts())
    write(HERE / "native-run-plan.json", plan)
    write(HERE / "prepared.json", {"schema_version": "doclang-native-preparation-1.0",
        "fixture_plan_sha256": PLAN_SHA256, "native_plan_fingerprint": fingerprint(plan),
        "planned_native_cases": 10, "planned_projection_slots_per_profile": 10,
        "models_loaded": 0, "native_calls": 0,
        "python_invocation": "Resolved provisioned interpreter with -S and only the pinned optional site-packages and repository on explicit PYTHONPATH; ambient site packages disabled.",
        "fixture_class": "Public upstream authored software fixtures and explicit synthetic derivatives; not admitted document payloads or source rasters."})
    print(json.dumps({"native_plan_fingerprint": fingerprint(plan), "prepared_cases": 10}))


def project(identity: str, version: str) -> None:
    started = time.perf_counter()
    selected = next(case for case in cases() if case["id"] == identity)
    directory = OBSERVED / identity
    result = {"schema_version": "doclang-native-projection-attempt-1.0",
              "case_id": identity, "profile_version": version, "projection_called": False,
              "model_executed": False, "source_pixels_verified": False}
    export = directory / "native/docling-document.json"
    native = directory / "native/receipt.json"
    if not native.is_file() or load(native)["status"] != "upstream_deserialization_completed" or not export.is_file():
        result["status"] = "unavailable_native_export"
    else:
        original = (BASE / selected["path"]).read_bytes()
        page = (directory / "page-witness.txt").read_bytes()
        exported = export.read_bytes()
        profile = {"schema_version": "doclang-projection-profile-" + version,
            "case_id": identity, "privacy_mode": "generated-synthetic-only",
            "transform": doclang_projection.TRANSFORM, "source_width_px": 512,
            "source_height_px": 512, "doclang_resolution": 512,
            "document_sha256": sha256(original).hexdigest(), "page_sha256": sha256(page).hexdigest(),
            "export_sha256": sha256(exported).hexdigest()}
        write(directory / ("profile-" + version + ".json"), profile)
        result["projection_called"] = True
        tick = time.perf_counter()
        try:
            projection = doclang_projection.project_doclang_page(original, page, exported,
                profile=profile, expected_profile_fingerprint=fingerprint(profile))
        except ValueError as error:
            result.update(status="rejected", error_type=type(error).__name__, error=str(error))
        else:
            result.update(status="accepted", projection=projection)
            (directory / ("derived-" + version + ".txt")).write_bytes(projection["derived_text"].encode())
            if version == "1.1" and selected["expected_projection"] == "accept":
                table = projection["tables"][0]
                result["expected_literal_and_topology_match"] = (
                    projection["derived_text"] == selected["expected_text"]
                    and table["num_rows"] == selected["expected_rows"]
                    and table["num_cols"] == selected["expected_cols"]
                    and len(table["cells"]) == selected["expected_physical_cells"])
        result["projection_call_seconds"] = time.perf_counter() - tick
    usage = resource.getrusage(resource.RUSAGE_SELF)
    result.update(wall_seconds=time.perf_counter() - started, peak_rss_bytes=usage.ru_maxrss * 1024,
                  cpu_user_seconds=usage.ru_utime, cpu_system_seconds=usage.ru_stime)
    path = directory / ("projection-" + version + ".json")
    write(path, result)
    print(json.dumps({"case_id": identity, "version": version, "status": result["status"],
                      "receipt_sha256": sha256(path.read_bytes()).hexdigest()}))


def execute(plan: dict, prefix: str) -> None:
    tick = time.perf_counter()
    inspection = document_run.run_document_batch(plan, expected_plan_fingerprint=fingerprint(plan),
                                                  output_root=LEDGERS)
    write(HERE / (prefix + "-inspection.json"), {"inspection": inspection,
          "batch_wall_seconds": time.perf_counter() - tick,
          "timing_scope": "Existing batch runner including artifact checks and child start/capture; not model or OCR throughput."})


def run() -> None:
    prepared = load(HERE / "prepared.json")
    plan = load(HERE / "native-run-plan.json")
    if fingerprint(plan) != prepared["native_plan_fingerprint"]:
        raise RuntimeError("native run plan changed after preparation")
    execute(plan, "native")
    artifacts = common_artifacts()
    for case in cases():
        directory = OBSERVED / case["id"] / "native"
        for suffix, name in [("receipt", "receipt.json"), ("export", "docling-document.json")]:
            path = directory / name
            if path.is_file():
                artifacts.append(artifact(suffix + "-" + case["id"], path))
    python = str(Path(sys.executable).resolve())
    for version in ["1.0", "1.1"]:
        plan = batch_plan("profile" + version.replace(".", "") + "-attempt2",
            [attempt(case["id"], [python, "-S", str(Path(__file__).resolve()), "project",
                                 case["id"], version]) for case in cases()], artifacts)
        write(HERE / ("profile-" + version + "-run-plan.json"), plan)
        execute(plan, "profile-" + version)
    rows = []
    for case in cases():
        directory = OBSERVED / case["id"]
        native = load(directory / "native/receipt.json") if (directory / "native/receipt.json").is_file() else {"status": "receipt_unavailable"}
        row = {"id": case["id"], "planned": True, "expected_projection": case["expected_projection"],
               "native_status": native["status"], "native_wall_seconds": native.get("wall_seconds"),
               "native_peak_rss_bytes": native.get("peak_rss_bytes"), "profiles": {}}
        export = directory / "native/docling-document.json"
        if export.is_file():
            parsed = load(export)
            row["native_tables"] = [{"num_rows": table["data"]["num_rows"],
                "num_cols": table["data"]["num_cols"],
                "physical_cells": len(table["data"]["table_cells"]),
                "cell_texts": [cell["text"] for cell in table["data"]["table_cells"]],
                "provenance_count": len(table["prov"])} for table in parsed["tables"]]
            row["native_page_count"] = len(parsed["pages"])
        for version in ["1.0", "1.1"]:
            path = directory / ("projection-" + version + ".json")
            result = load(path) if path.is_file() else {"status": "receipt_unavailable"}
            row["profiles"][version] = {key: result.get(key) for key in [
                "status", "projection_called", "projection_call_seconds", "wall_seconds",
                "peak_rss_bytes", "expected_literal_and_topology_match"]}
        rows.append(row)
    summary = {"schema_version": "doclang-native-compatibility-summary-1.0",
        "run_id": "doclang-native-20261220-attempt2", "planned_cases": 10, "cases": rows,
        "native_status_counts": dict(Counter(row["native_status"] for row in rows)),
        "profile_status_counts": {v: dict(Counter(row["profiles"][v]["status"] for row in rows)) for v in ["1.0", "1.1"]},
        "model_calls": 0, "clinical_records": 0,
        "limits": ["Software fixtures only; no OCR/model, clinical, source-pixel or target-device qualification.",
                   "Original and derivative XML remain separate; authored boxes are declarations.",
                   "Native insertion/normalization is not authenticated original table topology.",
                   "Process peak RSS includes imports; call timing and batch timing are separate.",
                   "10 cases include related fixture derivatives and one authored control family."]}
    write(HERE / "summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1:] == ["prepare"]:
        prepare()
    elif sys.argv[1:] == ["run"]:
        run()
    elif len(sys.argv) == 4 and sys.argv[1] == "project" and sys.argv[3] in ["1.0", "1.1"]:
        project(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit("expected prepare, run or project CASE 1.0|1.1")
