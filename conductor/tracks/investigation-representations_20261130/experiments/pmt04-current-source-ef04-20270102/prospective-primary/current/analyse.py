"""Prespecified descriptive accounting and verified raw archive; no reruns."""
from pathlib import Path
from datetime import datetime, timezone
import csv
import hashlib
import json
import math
import os
import re
import statistics
import sys
import zipfile

config_path, run_path, output = map(lambda p: Path(p).resolve(), sys.argv[1:])
output.mkdir(exist_ok=False)


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    with path.open("x") as stream:
        stream.write(json.dumps(value, indent=2) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(path.parent, os.O_RDONLY)
    os.fsync(fd)
    os.close(fd)


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def nonnegative(value):
    return finite(value) and value >= 0


def required_checks(slot):
    if slot["kind"] == "boundary":
        names = ["expected_admission", "input_unchanged"]
        if slot["expected"] == "rejected":
            names.append("expected_diagnostic")
        elif slot["entry"] != "validate":
            names.append("source_preserved")
        return names
    names = ["person_ids", "parentage_ids", "finite_positive_extent", "finite_coordinates",
             "genetic_generation_precedes_child", "nonoverlapping_person_boxes",
             "source_edge_identity_and_endpoints", "rendered_person_ids",
             "rendered_canonical_source", "inert_svg", "input_unchanged"]
    if slot["path"] == "native":
        names.append("native_measurer_invoked")
    return names


def check_payload(record, slot):
    observed = record.get("checks", [])
    return (isinstance(observed, list)
            and sorted(item.get("name", "") for item in observed) == sorted(required_checks(slot))
            and all(item.get("passed") is True for item in observed))


def describe(values):
    observed = [value for value in values if finite(value)]
    return {"n": len(observed), "min": min(observed) if observed else None,
            "median": statistics.median(observed) if observed else None,
            "max": max(observed) if observed else None}


config, receipt = read(config_path), read(run_path / "receipt.json")
slots = {slot["id"]: slot for slot in config["slots"]}
rows = receipt["slots"]
checks = []


def check(name, passed):
    checks.append({"name": name, "passed": bool(passed)})


check("frozen_config_digest", digest(config_path) == receipt["configSha256"])
check("registered_slot_order", list(slots) == [row["id"] for row in rows])
check("source_identity", bool(receipt.get("source")) and receipt.get("source") == receipt.get("sourceAfter")
      and receipt["source"]["sourceRevision"] == config["sourceRevision"])
check("dependency_identity", bool(receipt.get("dependencies")) and receipt.get("dependencies") == receipt.get("dependenciesAfter"))
check("runner_digest", digest(Path(config["runnerPath"])) == config["runnerSha256"] == receipt["runnerSha256"])
check("fixture_digest", digest(Path(config["fixturePath"])) == config["fixtureSha256"] == receipt["fixtureSha256"])
check("analysis_digest", digest(Path(__file__).resolve()) == config["analysisSha256"])
check("protocol_digest", digest(Path(config["protocolPath"])) == config["protocolSha256"])
check("registered_plan_digest", digest(Path(config["planPath"])) == config["planSha256"])
plan = read(Path(config["planPath"]))
check("registered_plan_slots", config["slots"] == plan["primarySlots" if config["phase"] == "primary" else "pilotSlots"])
check("unchanged_research_envelope", config["processTimeoutMs"] == 30000 and config["budgets"] == {
    path: {"pipelineMs": 29763, "maxRssKiB": 111616} for path in ["canonical", "native"]})
if config["phase"] == "primary":
    check("execution_after_freeze", datetime.fromisoformat(config["frozenAt"].replace("Z", "+00:00"))
          < datetime.fromisoformat(receipt["startedAt"].replace("Z", "+00:00")))
    check("remote_freeze_verification_receipt", receipt.get("remoteFreeze", {}).get("configSha256") == digest(config_path))

raw_checks, launch_states, boundary_rows, derived_rows = [], [], [], []
for row in rows:
    slot = slots[row["id"]]
    directory = run_path / row["id"]
    record = row.get("record") or {}
    start_path, child_path = directory / "process-start.json", directory / "receipt.json"
    start = read(start_path) if start_path.exists() else None
    child = read(child_path) if child_path.exists() else None
    first_check = len(raw_checks)
    if row.get("completedAt"):
        state = row["status"]
    elif row["status"] == "not_run" and not start and not child:
        state = "not_run"
    elif row["status"] == "launch_intent" and not start and not child:
        state = "launch_status_unknown"
    elif row["status"] == "launch_intent" and start and not (child or {}).get("completedAt"):
        state = "interrupted"
    elif row["status"] == "launch_intent" and start and (child or {}).get("completedAt"):
        state = "parent_completion_missing"
    else:
        state = "inconsistent_receipts"
    launch_states.append({"id": row["id"], "state": state, "confirmedStart": start})
    if row.get("completedAt"):
        raw_checks.append({"id": row["id"], "check": "child_receipt_equals_parent_copy", "passed": child == (row.get("record") or None)})
        raw_checks.append({"id": row["id"], "check": "confirmed_start_matches_parent_copy", "passed": start == row.get("confirmedStart")})
        if start:
            raw_checks.append({"id": row["id"], "check": "child_pid_and_parent", "passed": start["pid"] == row["pidReturnedBySpawner"] and start["ppid"] == receipt["runnerPid"]})
        if row["status"] == "passed":
            raw_checks.append({"id": row["id"], "check": "passed_slot_has_confirmed_start", "passed": start is not None})
        for name, key in [("stdout.log", "stdoutSha256"), ("stderr.log", "stderrSha256")]:
            raw_checks.append({"id": row["id"], "check": name, "passed": (directory / name).exists() and digest(directory / name) == row.get(key)})
    artifact_fields = [("input.mmd", "sourceSha256"), ("input.json", "canonicalSha256")]
    if slot["kind"] == "render":
        artifact_fields.append(("result.svg", "svgSha256"))
    artifact_complete = all(isinstance(record.get(key), str) and len(record[key]) == 64
                            and (directory / name).is_file() and digest(directory / name) == record[key]
                            for name, key in artifact_fields)
    if row.get("status") == "passed" or record.get("status") == "passed":
        raw_checks.append({"id": row["id"], "check": "claimed_pass_has_mandatory_artifacts", "passed": artifact_complete})
    for name, key in [("input.mmd", "sourceSha256"), ("input.json", "canonicalSha256"), ("result.svg", "svgSha256")]:
        if record.get(key):
            raw_checks.append({"id": row["id"], "check": name, "passed": (directory / name).exists() and digest(directory / name) == record[key]})
    if slot["kind"] == "boundary":
        name = slot["boundary"]
        text_path = directory / "input.mmd"
        text_bytes = text_path.read_bytes() if text_path.exists() else None
        text = text_bytes.decode("utf-8") if text_bytes is not None else None
        document_path = directory / "input.json"
        document = read(document_path) if document_path.exists() else None
        if name.startswith("persons-"):
            units = len(document["persons"]) if document else None
        elif name.startswith("parentages-"):
            units = len(document["parentages"]) if document else None
        elif name.startswith(("native-chars-", "parser-chars-")):
            units = len(text.encode("utf-16-le")) // 2 if text is not None else None
        elif name.startswith("standalone-bytes-"):
            units = len(text_bytes) if text_bytes is not None else None
        elif name.startswith("json-bytes-"):
            bounded = directory / "bounded-input.json"
            units = bounded.stat().st_size if bounded.exists() else None
        elif name.startswith("parser-lines-"):
            units = len(text.split("\n")) if text is not None else None
        else:
            units = max(len(line.encode("utf-16-le")) // 2 for line in text.split("\n")) if text is not None else None
        boundary_rows.append({"id": row["id"], "entry": slot["entry"], "input": name,
                              "expectedUnits": int(name.rsplit("-", 1)[1]), "observedUnits": units,
                              "expected": slot["expected"], "observed": record.get("observed"),
                              "status": row["status"], "renderAttempted": record.get("renderAttempted"),
                              "diagnostic": record.get("error")})
    full_pipeline = record.get("pipelineCompleted") is True and nonnegative(record.get("pipelineMs"))
    payload_pass = bool(record.get("completedAt")) and full_pipeline and check_payload(record, slot) and artifact_complete
    payload_pass = payload_pass and record.get("id") == slot["id"] and record.get("slot") == slot
    payload_pass = payload_pass and record.get("studyId") == config["studyId"] and record.get("sourceRevision") == config["sourceRevision"]
    if slot["kind"] == "render":
        payload_pass = payload_pass and record.get("error") is None and record.get("renderAttempted") is True
        payload_pass = bool(payload_pass and artifact_complete and nonnegative(record.get("svgBytes"))
                            and (directory / "result.svg").stat().st_size == record.get("svgBytes"))
    else:
        derived_observation = "rejected" if record.get("error") is not None else "admitted"
        payload_pass = payload_pass and record.get("observed") == derived_observation == slot["expected"]
        payload_pass = payload_pass and units == int(slot["boundary"].rsplit("-", 1)[1]) and record.get("renderAttempted") is False
        if slot["expected"] == "rejected":
            payload_pass = payload_pass and bool(re.search(slot["diagnostic"], json.dumps(record.get("error"))))
    process_pass = (bool(row.get("completedAt")) and row.get("processExitCode") == 0
                    and row.get("signal") is None and row.get("spawnError") is None and bool(start))
    functional_pass = bool(process_pass and payload_pass)
    if row.get("completedAt"):
        if (row.get("spawnError") or {}).get("code") == "ETIMEDOUT":
            derived_process_status = "timeout"
        elif row.get("spawnError") or row.get("signal") or row.get("processExitCode") != 0:
            derived_process_status = "execution_error"
        else:
            derived_process_status = "passed" if functional_pass else "failed"
        raw_checks.append({"id": row["id"], "check": "claimed_process_status_matches_evidence", "passed": row["status"] == derived_process_status})
        if record.get("completedAt"):
            raw_checks.append({"id": row["id"], "check": "claimed_child_status_matches_evidence", "passed": record.get("status") == ("passed" if payload_pass else "failed")})
    else:
        derived_process_status = state
    launch_states[-1]["state"] = derived_process_status
    budget = config["budgets"][slot["path"]]
    derived_budget = {"pipeline": full_pipeline and record["pipelineMs"] <= budget["pipelineMs"],
                      "processRss": finite(record.get("maxRssKiB")) and record["maxRssKiB"] > 0 and record["maxRssKiB"] <= budget["maxRssKiB"]}
    if slot["kind"] == "render" and row.get("completedAt"):
        raw_checks.append({"id": row["id"], "check": "claimed_budget_checks_match_metrics", "passed": row.get("budgetChecks") == derived_budget})
    row_integrity = all(item["passed"] for item in raw_checks[first_check:])
    derived_rows.append({"id": row["id"], "processStatus": derived_process_status,
                         "functionalPass": functional_pass, "completePipelineMetric": full_pipeline,
                         "mandatoryArtifactsComplete": artifact_complete,
                         "budgetChecks": derived_budget if slot["kind"] == "render" else None,
                         "resourceBudgetPass": slot["kind"] != "render" or all(derived_budget.values()),
                         "qualificationPass": bool(functional_pass and row_integrity and (slot["kind"] != "render" or all(derived_budget.values())))})
check("raw_file_and_receipt_accounting", all(item["passed"] for item in raw_checks))
check("launch_accounting_consistent", all(item["state"] != "inconsistent_receipts" for item in launch_states))
check("observed_boundary_units", all(item["observedUnits"] == item["expectedUnits"] for item in boundary_rows if item["observed"] is not None))
check("rejected_boundary_input_not_rendered", all(item["renderAttempted"] is False for item in boundary_rows if item["observed"] == "rejected"))

renders = [row for row in rows if slots[row["id"]]["kind"] == "render"]
derived = {item["id"]: item for item in derived_rows}
groups = []
for path in ["canonical", "native"]:
    for stratum in ["wide", "deep", "multiple-unions", "consanguineous", "mixed"]:
        for count in ([10, 50, 200] if config["phase"] == "primary" else [18]):
            group = [row for row in renders if all(slots[row["id"]].get(k) == v for k, v in
                     [("path", path), ("stratum", stratum), ("count", count)])]
            records = [row.get("record") or {} for row in group]
            groups.append({"path": path, "stratum": stratum, "count": count, "planned": len(group),
                           "functionalPasses": sum(derived[row["id"]]["functionalPass"] for row in group),
                           "resourceBudgetPasses": sum(derived[row["id"]]["resourceBudgetPass"] for row in group),
                           "qualificationPasses": sum(derived[row["id"]]["qualificationPass"] for row in group),
                           "fullPipelineMs": describe([r.get("pipelineMs") for r in records if r.get("pipelineCompleted") is True and nonnegative(r.get("pipelineMs"))]),
                           "elapsedUntilFailureMs": describe([r.get("elapsedUntilFailureMs") for r in records]),
                           "maxRssKiB": describe([r.get("maxRssKiB") for r in records]),
                           "pipelinePeakRssKiB": describe([r.get("pipelinePeakRssKiB") for r in records]),
                           "coldProcessMs": describe([r.get("coldProcessMs") for r in group]),
                           "svgBytes": describe([r.get("svgBytes") for r in records]), "ids": [r["id"] for r in group]})
counts = {"planned": len(rows), "launchIntents": sum(bool(r.get("launchIntentAt")) for r in rows),
          "confirmedStarts": sum(bool(x["confirmedStart"]) for x in launch_states),
          "terminated": sum(bool(r.get("completedAt")) for r in rows),
          "functionalPasses": sum(derived[r["id"]]["functionalPass"] for r in rows),
          "qualificationPasses": sum(derived[r["id"]]["qualificationPass"] for r in rows),
          "renderTrials": len(renders), "renderFunctionalPasses": sum(derived[r["id"]]["functionalPass"] for r in renders),
          "renderMissingFullPipeline": sum(not derived[r["id"]]["completePipelineMetric"] for r in renders),
          "renderMissingRss": sum(not (finite((r.get("record") or {}).get("maxRssKiB")) and r["record"]["maxRssKiB"] > 0) for r in renders),
          "observedRssBreaches": sum(finite((r.get("record") or {}).get("maxRssKiB")) and r["record"]["maxRssKiB"] > 111616 for r in renders),
          "observedFullPipelineBreaches": sum(bool((r.get("record") or {}).get("pipelineCompleted")) and finite((r.get("record") or {}).get("pipelineMs")) and r["record"]["pipelineMs"] > 29763 for r in renders),
          "boundaryTrials": len(boundary_rows), "boundaryPasses": sum(derived[x["id"]]["functionalPass"] for x in boundary_rows),
          "boundaryAdmissions": sum(x["observed"] == "admitted" for x in boundary_rows),
          "boundaryRejections": sum(x["observed"] == "rejected" for x in boundary_rows)}
for state in ["not_run", "launch_status_unknown", "interrupted", "parent_completion_missing", "execution_error", "timeout", "failed"]:
    counts[state] = sum(x["state"] == state for x in launch_states)

derived_study_status = ("incomplete" if any(not row.get("completedAt") for row in rows)
                        else "passed" if all(item["qualificationPass"] for item in derived_rows) else "failed")
check("claimed_study_status_matches_independent_result", receipt.get("status") == derived_study_status
      or (derived_study_status == "incomplete" and receipt.get("status") in ["running", "setup_or_orchestration_failure"]))

raw_files = [{"path": str(path.relative_to(run_path)), "bytes": path.stat().st_size, "sha256": digest(path)}
             for path in sorted(run_path.rglob("*")) if path.is_file()]
save(output / "raw-file-manifest.json", {"studyId": config["studyId"], "files": raw_files})
archive = output / "raw-evidence.zip"
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as zipped:
    for entry in raw_files:
        zipped.write(run_path / entry["path"], "raw/" + entry["path"])
    zipped.write(config_path, "frozen-or-pilot-config.json")
    zipped.write(output / "raw-file-manifest.json", "raw-file-manifest.json")
with archive.open("rb") as stream:
    os.fsync(stream.fileno())
with zipfile.ZipFile(archive) as zipped:
    for entry in raw_files:
        data = zipped.read("raw/" + entry["path"])
        assert len(data) == entry["bytes"] and hashlib.sha256(data).hexdigest() == entry["sha256"]
    assert hashlib.sha256(zipped.read("frozen-or-pilot-config.json")).hexdigest() == digest(config_path)

result = {"schemaVersion": 1, "studyId": config["studyId"], "phase": config["phase"],
          "analysedAt": datetime.now(timezone.utc).isoformat(), "sourceRevision": config["sourceRevision"],
          "studyStatus": derived_study_status if derived_study_status != "passed" or all(x["passed"] for x in checks) else "failed",
          "claimedStudyStatus": receipt.get("status"), "integrityStatus": "passed" if all(x["passed"] for x in checks) else "failed",
          "scope": "Exact source and observed environment only; research budgets, not service guarantees or combined receiving-tree qualification.",
          "counts": counts, "budgets": config["budgets"], "groups": groups, "boundaries": boundary_rows,
          "launchAccounting": launch_states, "independentlyDerivedSlots": derived_rows, "integrityChecks": checks, "rawChecks": raw_checks,
          "archive": {"path": archive.name, "bytes": archive.stat().st_size, "sha256": digest(archive),
                      "verifiedRawFiles": len(raw_files)},
          "oldPrimary": "Only retained negative reports survive; never pool, replace, or present generated replication artifacts as recovered primary raw.",
          "limits": ["Synthetic finite strata and repeated machine measurements, not clinical or human observations.",
                     "DOM-free native Node table measurer; no actual browser fonts or hosted run.",
                     "Cgroup quota information may be unavailable; do not infer it is unlimited.",
                     "Coordinated heavy workload window does not prove complete host isolation."]}
save(output / "RESULTS.json", result)
columns = ["id", "path", "stratum", "count", "status", "pipelineCompleted", "pipelineMs", "elapsedUntilFailureMs",
           "coldProcessMs", "maxRssKiB", "pipelinePeakRssKiB", "svgBytes", "sourceBytes", "sourceCodeUnits"]
with (output / "measurements.csv").open("x", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=columns)
    writer.writeheader()
    for row in rows:
        values = {**slots[row["id"]], **(row.get("record") or {}), "id": row["id"], "status": row["status"], "coldProcessMs": row.get("coldProcessMs")}
        writer.writerow({column: values.get(column) for column in columns})
    stream.flush()
    os.fsync(stream.fileno())
print(json.dumps({"studyStatus": result["studyStatus"], "integrityStatus": result["integrityStatus"], "counts": counts, "archive": result["archive"]}, indent=2))
if result["integrityStatus"] != "passed" or result["studyStatus"] != "passed":
    raise SystemExit(1)
