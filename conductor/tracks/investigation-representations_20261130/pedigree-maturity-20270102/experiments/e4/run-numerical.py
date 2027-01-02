"""Run pinned kinship2 in R on a frozen projection corpus, preserving failures."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import time

parser = argparse.ArgumentParser()
parser.add_argument("--source", type=Path, required=True)
parser.add_argument("--r-executable", type=Path, required=True)
parser.add_argument("--r-home", type=Path)
parser.add_argument("--output", type=Path, required=True)
parser.add_argument("--corpus", type=Path, default=Path(__file__).with_name("corpus.json"))
args = parser.parse_args()
revision = subprocess.check_output(["git", "-C", str(args.source), "rev-parse", "HEAD"], text=True).strip()
if revision != "4fd94a14fd334a375788974d8cee6e5b86c923fb":
    raise SystemExit("Unexpected kinship2 source revision")
corpus = json.loads(args.corpus.read_text())
args.output.mkdir(parents=True, exist_ok=False)
env = dict(os.environ)
if args.r_home:
    env["R_HOME"] = str(args.r_home)
    env["R_SHARE_DIR"] = str(args.r_home.parents[1] / "share" / "R" / "share")
    env["LD_LIBRARY_PATH"] = str(args.r_home / "lib") + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
records = []
for case in corpus["cases"]:
    destination = args.output / case["id"]
    destination.mkdir()
    rows = case["rows"]
    by_id = {row["individualId"]: row for row in rows}
    groups = case.get("monozygoticGroups", [])
    record = {"id": case["id"], "templateId": case["templateId"], "outcome": "not_run"}
    if any(by_id[member]["sex"] not in ("male", "female") for group in groups for member in group["memberIds"]):
        record.update(outcome="unsupported", reason="Explicit known-sex mapping required for kinship2 MZ constructor; mapping was not invented.")
        record["expectationMatched"] = case.get("expectedOutcome") == "unsupported"
        records.append(record)
        (destination / "receipt.json").write_text(json.dumps(record, indent=2) + "\n")
        continue
    with (destination / "rows.tsv").open("w", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow(["individualId", "paternalId", "maternalId", "sex"])
        for row in rows:
            writer.writerow([row["individualId"], row["paternalId"] or "0", row["maternalId"] or "0", {"male": 1, "female": 2, "unknown": 3, "other": 3}[row["sex"]]])
    with (destination / "twins.tsv").open("w", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow(["id1", "id2", "code"])
        for group in groups:
            for member in group["memberIds"][1:]:
                writer.writerow([group["memberIds"][0], member, 1])
    command = [str(args.r_executable), "--vanilla", "--slave", "--file=" + str(Path(__file__).with_name("run-kinship.R")), "--args", str(args.source), str(destination / "rows.tsv"), str(destination / "twins.tsv"), str(destination / "phi.csv")]
    started = time.perf_counter()
    try:
        run = subprocess.run(command, env=env, capture_output=True, text=True, timeout=30, check=False)
        record.update(exitCode=run.returncode, wallSeconds=time.perf_counter() - started)
        (destination / "stdout.txt").write_text(run.stdout)
        (destination / "stderr.txt").write_text(run.stderr)
        if run.returncode:
            record.update(outcome="execution_error")
        else:
            with (destination / "phi.csv").open() as handle:
                csv_rows = list(csv.reader(handle))
            ids = csv_rows[0][1:]
            matrix = [[float(value) for value in row[1:]] for row in csv_rows[1:]]
            tolerance = corpus["absoluteTolerance"]
            checks = [{"name": "ordered_ids", "passed": ids == [row["individualId"] for row in rows]},
                      {"name": "finite", "passed": all(math.isfinite(x) for row in matrix for x in row)},
                      {"name": "symmetry", "passed": all(abs(matrix[i][j] - matrix[j][i]) <= tolerance for i in range(len(ids)) for j in range(len(ids)))}]
            for a, b, expected in case["expectedPhi"]:
                observed = matrix[ids.index(a)][ids.index(b)]
                checks.append({"name": "phi", "a": a, "b": b, "expected": expected, "observed": observed, "passed": abs(observed - expected) <= tolerance})
            inbreeding = {name: 2 * matrix[i][i] - 1 for i, name in enumerate(ids)}
            for name, expected in case["expectedInbreeding"].items():
                checks.append({"name": "inbreeding", "id": name, "expected": expected, "observed": inbreeding[name], "passed": abs(inbreeding[name] - expected) <= tolerance})
            record.update(outcome="passed" if all(c["passed"] for c in checks) else "failed", checks=checks, inbreeding=inbreeding, runtime=run.stdout.strip())
    except subprocess.TimeoutExpired as error:
        record.update(outcome="timeout", wallSeconds=time.perf_counter() - started, reason=str(error))
    records.append(record)
    (destination / "receipt.json").write_text(json.dumps(record, indent=2) + "\n")
source_hashes = {name: hashlib.sha256((args.source / name).read_bytes()).hexdigest() for name in ["R/kinship.R", "R/kindepth.R", "R/pedigree.R", "inst/doc/LICENSE", "inst/doc/COPYRIGHT"]}
receipt = {"schemaVersion": 1, "scope": "Independent kinship2 reference execution against hand-derived synthetic oracles; plugin projection is a separately required receipt", "sourceRevision": revision, "sourceSha256": source_hashes, "corpusSha256": hashlib.sha256(args.corpus.read_bytes()).hexdigest(), "absoluteTolerance": corpus["absoluteTolerance"], "cases": records}
(args.output / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
print(json.dumps({"records": len(records), "outcomes": {state: sum(r["outcome"] == state for r in records) for state in sorted({r["outcome"] for r in records})}}))
