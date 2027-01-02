"""Synthetic instrument consistency controls only: never invoke product APIs."""
from pathlib import Path
from datetime import datetime, timezone
import copy
import hashlib
import json
import subprocess
import sys

instrument = Path(__file__).resolve().parent
base = instrument.parent
output = Path(sys.argv[1]).resolve()
output.mkdir(exist_ok=False)


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(argv, destination):
    result = subprocess.run(argv, capture_output=True, text=True, timeout=30)
    (destination / "command.stdout.log").write_text(result.stdout)
    (destination / "command.stderr.log").write_text(result.stderr)
    return result


results = []
names = ["person_ids", "parentage_ids", "finite_positive_extent", "finite_coordinates",
         "genetic_generation_precedes_child", "nonoverlapping_person_boxes",
         "source_edge_identity_and_endpoints", "rendered_person_ids",
         "rendered_canonical_source", "inert_svg", "input_unchanged"]
slots = [{"id": f"CONTROL-{path}-{stratum}", "kind": "render", "path": path,
          "stratum": stratum, "count": 18, "repetition": 1}
         for stratum in ["wide", "deep", "multiple-unions", "consanguineous", "mixed"]
         for path in ["canonical", "native"]]
common = {"studyId": "DEVELOPMENT-ONLY-ANALYSER-CONTROL-NO-PRODUCT-RUN", "phase": "pilot",
          "sourceRevision": "2cb726ef8a58882d651c032b64a408ca42aab49c", "slots": slots,
          "processTimeoutMs": 30000,
          "budgets": {path: {"pipelineMs": 29763, "maxRssKiB": 111616} for path in ["canonical", "native"]}}
for key, path in {"runner": instrument / "measure.mjs", "fixture": instrument / "fixtures.mjs",
                  "analysis": instrument / "analyse.py", "protocol": base / "REPLICATION_PROTOCOL_DRAFT.md"}.items():
    common[key + "Path"], common[key + "Sha256"] = str(path), digest(path)

for scenario, expected_study, expected_integrity in [
        ("valid", "passed", "passed"), ("rss-breach", "failed", "passed"),
        ("missing-full-pipeline", "failed", "passed"), ("interrupted", "incomplete", "passed"),
        ("missing-artifact-hash", "failed", "failed"), ("contradictory-pass", "failed", "failed")]:
    folder = output / ("analysis-" + scenario)
    folder.mkdir()
    raw = folder / "synthetic-control-records"
    raw.mkdir()
    plan_path = folder / "control-plan.json"
    save(plan_path, {"pilotSlots": slots, "controlOnly": True})
    config = copy.deepcopy(common)
    config.update(planPath=str(plan_path), planSha256=digest(plan_path))
    config_path = folder / "control-config.json"
    save(config_path, config)
    rows = []
    for index, slot in enumerate(slots):
        child_dir = raw / slot["id"]
        child_dir.mkdir()
        start = {"pid": 100 + index, "ppid": 99, "confirmedStartedAt": "2027-01-01T00:00:01Z",
                 "id": slot["id"], "studyId": config["studyId"], "sourceRevision": config["sourceRevision"]}
        files = {"input.mmd": "SYNTHETIC ANALYSER CONTROL; NEVER RENDERED\n", "input.json": "{}\n",
                 "result.svg": '<svg xmlns="http://www.w3.org/2000/svg"><text>synthetic analyser control</text></svg>\n'}
        for name, content in files.items():
            (child_dir / name).write_text(content)
        record = {"id": slot["id"], "slot": slot, "studyId": config["studyId"], "sourceRevision": config["sourceRevision"],
                  "status": "passed", "completedAt": "2027-01-01T00:00:02Z", "pipelineCompleted": True,
                  "pipelineMs": 1, "maxRssKiB": 1, "renderAttempted": True,
                  "sourceSha256": digest(child_dir / "input.mmd"), "canonicalSha256": digest(child_dir / "input.json"),
                  "svgSha256": digest(child_dir / "result.svg"), "svgBytes": (child_dir / "result.svg").stat().st_size,
                  "checks": [{"name": name, "passed": True} for name in names + (["native_measurer_invoked"] if slot["path"] == "native" else [])],
                  "measurerCalls": {"width": 1, "metrics": 1}}
        row = {"id": slot["id"], "status": "passed", "completedAt": "2027-01-01T00:00:03Z",
               "launchIntentAt": "2027-01-01T00:00:00Z", "confirmedStart": start,
               "pidReturnedBySpawner": 100 + index, "record": record, "processExitCode": 0,
               "signal": None, "spawnError": None, "budgetChecks": {"pipeline": True, "processRss": True}}
        if index == 0:
            if scenario in ["rss-breach", "contradictory-pass"]:
                record["maxRssKiB"] = 111617
                if scenario == "rss-breach":
                    row["budgetChecks"]["processRss"] = False
            elif scenario == "missing-full-pipeline":
                record.update(status="failed", pipelineCompleted=False, checks=[], renderAttempted=False,
                              elapsedUntilFailureMs=1, error={"message": "synthetic incomplete-pipeline control"})
                del record["pipelineMs"]
                row.update(status="failed", budgetChecks={"pipeline": False, "processRss": True})
            elif scenario == "interrupted":
                record.update(status="running", pipelineCompleted=False, checks=[], renderAttempted=False)
                for name in ["completedAt", "pipelineMs", "maxRssKiB", "svgSha256", "svgBytes"]:
                    record.pop(name, None)
                (child_dir / "result.svg").unlink()
                row = {"id": slot["id"], "status": "launch_intent", "launchIntentAt": "2027-01-01T00:00:00Z"}
            elif scenario == "missing-artifact-hash":
                del record["svgSha256"]
        save(child_dir / "process-start.json", start)
        save(child_dir / "receipt.json", record)
        for stream in ["stdout", "stderr"]:
            (child_dir / (stream + ".log")).write_text("")
            if row.get("completedAt"):
                row[stream + "Sha256"] = digest(child_dir / (stream + ".log"))
        rows.append(row)
    source = {"sourceRevision": config["sourceRevision"], "controlOnly": True}
    dependencies = {"controlOnly": True}
    claimed_status = {"rss-breach": "failed", "missing-full-pipeline": "failed", "interrupted": "incomplete"}.get(scenario, "passed")
    save(raw / "receipt.json", {"schemaVersion": 3, "controlOnly": True, "studyId": config["studyId"], "phase": "pilot",
                               "status": claimed_status, "runnerPid": 99, "configSha256": digest(config_path),
                               "runnerSha256": config["runnerSha256"], "fixtureSha256": config["fixtureSha256"],
                               "source": source, "sourceAfter": source, "dependencies": dependencies,
                               "dependenciesAfter": dependencies, "slots": rows})
    argv = [sys.executable, str(instrument / "analyse.py"), str(config_path), str(raw), str(folder / "analysis")]
    run = execute(argv, folder)
    analysed = json.loads((folder / "analysis/RESULTS.json").read_text())
    expected_exit = 0 if expected_study == expected_integrity == "passed" else 1
    passed = analysed["studyStatus"] == expected_study and analysed["integrityStatus"] == expected_integrity and run.returncode == expected_exit
    results.append({"type": "analyser-synthetic-control", "scenario": scenario, "argv": argv,
                    "expected": {"studyStatus": expected_study, "integrityStatus": expected_integrity, "exitCode": expected_exit},
                    "observed": {"studyStatus": analysed["studyStatus"], "integrityStatus": analysed["integrityStatus"], "exitCode": run.returncode},
                    "counts": analysed["counts"], "passed": passed})

plan_path = instrument / "planned-slots.json"
plan = json.loads(plan_path.read_text())
bindings_config = {**common, "studyId": plan["studyId"], "sourceManifestSha256": plan["sourceManifestSha256"],
                   "slots": plan["pilotSlots"], "planPath": str(plan_path), "planSha256": digest(plan_path)}
digests = {"runner": bindings_config["runnerSha256"], "fixtures": bindings_config["fixtureSha256"],
           "analysis": bindings_config["analysisSha256"], "protocol": bindings_config["protocolSha256"], "plan": bindings_config["planSha256"]}
review_fixture = {"controlOnly": True, "warning": "SYNTHETIC PREFLIGHT CONTROL; NOT AN ACTUAL REVIEW OR EXECUTION AUTHORIZATION",
                  "studyId": plan["studyId"], "sourceRevision": plan["sourceRevision"], "sourceManifestSha256": plan["sourceManifestSha256"],
                  "reviewClass": "agent-panel-engineering", "reviewDisposition": "accepted", "acceptedExecutionPhases": ["pilot"],
                  "instrumentDigests": digests, "unresolvedFindings": [], "reviewer": "/development-control-only",
                  "recordedAt": "2027-01-01T00:00:00Z"}
for scenario in ["valid", "changes-required", "wrong-phase", "source-drift", "analysis-drift", "protocol-drift",
                 "plan-drift", "slot-reorder", "review-runner-drift", "unresolved-finding"]:
    folder = output / ("bindings-" + scenario)
    folder.mkdir()
    config, review = copy.deepcopy(bindings_config), copy.deepcopy(review_fixture)
    if scenario == "changes-required":
        review["reviewDisposition"] = "changes-required"
    elif scenario == "wrong-phase":
        review["acceptedExecutionPhases"] = ["primary"]
    elif scenario == "source-drift":
        review["sourceManifestSha256"] = "0" * 64
    elif scenario in ["analysis-drift", "protocol-drift", "plan-drift"]:
        config[scenario.split("-")[0] + "Sha256"] = "0" * 64
    elif scenario == "slot-reorder":
        config["slots"].reverse()
    elif scenario == "review-runner-drift":
        review["instrumentDigests"]["runner"] = "0" * 64
    elif scenario == "unresolved-finding":
        review["unresolvedFindings"] = [{"id": "SYNTHETIC_UNRESOLVED"}]
    review_path = folder / "SYNTHETIC-review-fixture-NOT-APPROVAL.json"
    save(review_path, review)
    config.update(reviewReceiptPath=str(review_path), reviewReceiptSha256=digest(review_path))
    config_path = folder / "SYNTHETIC-bindings-NOT-EXECUTION-CONFIG.json"
    save(config_path, config)
    argv = ["node", str(instrument / "measure.mjs"), "check-bindings", ".", str(config_path)]
    run = execute(argv, folder)
    expected_exit = 0 if scenario == "valid" else 1
    results.append({"type": "preflight-validation-only-control", "scenario": scenario, "argv": argv,
                    "expectedExitCode": expected_exit, "observedExitCode": run.returncode, "passed": run.returncode == expected_exit})

report = {"schemaVersion": 1, "recordedAt": datetime.now(timezone.utc).isoformat(),
          "scope": "Synthetic analyser and preflight development controls; no product API, pilot or benchmark executed; test reviews are not actual approvals",
          "productInvocations": 0, "benchmarksExecuted": 0, "status": "passed" if all(item["passed"] for item in results) else "failed",
          "instrumentDigests": digests, "results": results}
save(output / "development-control-receipt.json", report)
print(json.dumps({"status": report["status"], "controls": len(results), "failures": [item for item in results if not item["passed"]]}, indent=2))
if report["status"] != "passed":
    raise SystemExit(1)
