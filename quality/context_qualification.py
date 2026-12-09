"""Bounded redundancy experiment: branch contexts plus actual mutant verdicts.

Synthetic receipt tests only. Equal signatures never authorize test deletion.
Use existing coverage.py, pytest-cov, pytest-gremlins and native receipts.
"""
from __future__ import annotations

from collections import defaultdict
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from coverage import CoverageData

from quality.native_receipt import read_receipt

TARGET = "tools/docling_synthetic_evaluation.py"
TEST = "tests/test_docling_synthetic_evaluation.py"
STATUSES = {"zapped", "survived", "timeout", "error", "pardoned"}
# ponytail: only the first two equal-arc groups and at most six nodes;
# extend the sample only if this pilot establishes useful discrimination.
MAX_GROUPS = 2
MAX_NODES = 6


def invoke(root, env, args, timeout=180):
    result = subprocess.run(
        (sys.executable, "-B", "-m", "pytest", *args),
        cwd=root, env=env, capture_output=True, text=True,
        timeout=timeout, check=False,
    )
    if result.returncode:
        print("FAILED_OBSERVATION", result.returncode, result.stdout[-2000:],
              result.stderr[-2000:], flush=True)
        raise ValueError("pytest execution did not pass")
    return result.returncode


def signatures(root, state, env):
    result_path = state / "native.json"
    coverage_path = state / ".coverage"
    # coverage 7.15.2 silently drops API-driven dynamic contexts under the
    # default sysmon core on Python 3.14+. The pure-Python tracing core
    # supports contexts and arcs without a new native-wheel dependency.
    # https://coverage.readthedocs.io/en/7.15.4/changes.html#version-7-15-3-2026-08-02
    env = dict(env, COVERAGE_FILE=str(coverage_path), COVERAGE_CORE="pytrace",
               RCAGENT_NATIVE_RECEIPT=str(result_path),
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    code = invoke(root, env, (
        "-p", "quality.native_receipt", "-p", "pytest_cov.plugin",
        TEST, "-q", "--cov=tools.docling_synthetic_evaluation",
        "--cov-branch", "--cov-context=test", "--cov-report=", "--cov-fail-under=0",
    ))
    receipt = read_receipt(result_path, code)
    if not receipt.selected or receipt.selected != receipt.observed or receipt.exit_code:
        raise ValueError("unfiltered test inventory unavailable")
    data = CoverageData(basename=str(coverage_path))
    data.read()
    files = [path for path in data.measured_files()
             if Path(path).resolve() == (root / TARGET).resolve()]
    if len(files) != 1 or not data.has_arcs():
        raise ValueError("expected branch coverage target unavailable")
    target = files[0]
    contexts = data.measured_contexts()
    groups = defaultdict(list)
    for node in sorted(receipt.selected):
        if not any(context.startswith(node + "|") for context in contexts):
            print("MISSING_CONTEXT", node, sorted(contexts), flush=True)
            raise ValueError("per-node context unavailable")
        data.set_query_contexts([r"^" + re.escape(node) + r"\|(?:setup|run|teardown)$"])
        arcs = tuple(sorted(data.arcs(target) or ()))
        if not arcs:
            raise ValueError("empty branch signature")
        groups[arcs].append(node)
    duplicates = [sorted(nodes) for nodes in groups.values() if len(nodes) > 1]
    return len(receipt.selected), sorted(duplicates)


def mutation_signature(root, env, node):
    # Existing plugin configuration and no filtering; only one explicit node.
    path = root / "coverage/gremlins/gremlins.json"
    if path.exists():
        path.unlink()
    invoke(root, env, (
        node, "-q", "--gremlins", "--gremlin-targets=" + TARGET,
        "--gremlin-no-coverage-filter", "--gremlin-report=json",
        "--gremlin-workers=2", "--gremlin-mutant-timeout=10",
        "--gremlin-coverage-timeout=60", "--strict-pardons", "--max-pardons=0",
    ))
    report = json.loads(path.read_text(encoding="utf-8"))
    target = (root / TARGET).resolve()
    rows = report["results"]
    if (not rows or report.get("skipped_files") or report.get("timeout_warning")
            or {Path(name).resolve() for name in report["files"]} != {target}):
        raise ValueError("incomplete or unexpected mutation observation")
    verdicts = {}
    for row in rows:
        identity = row["gremlin_id"]
        status = row["status"]
        if (not identity or identity in verdicts or status not in STATUSES
                or Path(row["file_path"]).resolve() != target):
            raise ValueError("unexpected or duplicate mutant")
        verdicts[identity] = status
    if report["summary"]["total"] != len(verdicts) or any(
        report["summary"][status] != list(verdicts.values()).count(status)
        for status in STATUSES
    ):
        raise ValueError("mutation verdict mismatch")
    return verdicts


def main():
    root = Path.cwd().resolve()
    with tempfile.TemporaryDirectory(prefix="context-pilot-") as directory:
        state = Path(directory)
        env = dict(os.environ)
        env.pop("PYTEST_DISABLE_PLUGIN_AUTOLOAD", None)
        count, groups = signatures(root, state, env)
        print("CONTEXT_GROUPS", json.dumps({
            "nodes": count, "equal_arc_groups": groups, "acceptance": False,
        }, sort_keys=True), flush=True)
        remaining = MAX_NODES
        for group in groups[:MAX_GROUPS]:
            nodes = group[:remaining]
            if len(nodes) < 2:
                break
            results = {}
            for node in nodes:
                verdicts = mutation_signature(root, env, node)
                results[node] = verdicts
                print("NODE_SIGNATURE", json.dumps({
                    "node": node, "mutants": len(verdicts),
                    "killed": sorted(key for key, value in verdicts.items() if value == "zapped"),
                    "nonstandard": {key: value for key, value in verdicts.items()
                                    if value not in ("zapped", "survived")},
                    "acceptance": False,
                }, sort_keys=True), flush=True)
            identities = [set(verdicts) for verdicts in results.values()]
            comparable = all(ids == identities[0] for ids in identities)
            equal = comparable and all(verdicts == next(iter(results.values()))
                                       for verdicts in results.values())
            print("SIGNATURE_COMPARISON", json.dumps({
                "nodes": nodes, "comparable_mutant_inventory": comparable,
                "identical_observed_verdicts": equal, "deletion_authorized": False,
            }, sort_keys=True), flush=True)
            remaining -= len(nodes)


if __name__ == "__main__":
    main()
