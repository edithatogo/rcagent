"""One-shot advisory comparison on the real public/synthetic rcagent suite.

Requires the reviewed qualification checkout and an isolated locked runner.
Local injected edits are restored; no remote Git operations or acceptance.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from quality.native_receipt import compare, read_receipt
from quality.selector_qualification import failed, git
from quality.validation_scope import classify

CASES = (
    (
        "diagnostic",
        "tools/docling_synthetic_evaluation.py",
        'errors.append("receipt hash mismatch")',
        'errors.append("synthetic receipt digest mismatch")',
        "tests/test_docling_synthetic_evaluation.py::test_missing_provenance_and_unsafe_boundary_fail_closed",
    ),
    (
        "static_receipt",
        "evaluation/multimodal/docling-synthetic-evaluation.json",
        '"profile_id": "documents-ocr"',
        '"profile_id": "synthetic-other-profile"',
        "tests/test_docling_synthetic_evaluation.py::test_evaluation_is_synthetic_bounded_and_complete",
    ),
    (
        "release_inventory_diagnostic",
        "tools/release_admission.py",
        'raise ValueError("release rights inventory is stale or incomplete")',
        'raise ValueError("synthetic release inventory diagnostic")',
        "tests/test_release_admission.py::test_release_admission_requires_exact_complete_inventory",
    ),
)
# This is the fixed representative cohort, not the whole suite. The earlier
# full-suite seed failed a Hypothesis deadline under instrumentation.
COHORT = (
    "tests/test_docling_synthetic_evaluation.py",
    "tests/test_evidence_core.py",
    "tests/test_release_admission.py",
    "tests/test_release_source.py",
    "tests/test_server_process_deadline.py",
)
TESTMON = ("-p", "testmon.pytest_testmon", "--testmon")


def run(root, state, label, *options):
    env = dict(
        os.environ, RCAGENT_NATIVE_RECEIPT=str(state / (label + ".json")),
        TESTMON_DATAFILE=str(state / "testmon.sqlite"),
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
    )
    start = time.monotonic()
    result = subprocess.run(
        (sys.executable, "-B", "-m", "pytest", "-q",
         "-p", "quality.native_receipt", "-p", "hypothesis.extra.pytestplugin",
         "--hypothesis-seed=4126", *COHORT, *options),
        cwd=root, env=env, capture_output=True, text=True, timeout=180, check=False,
    )
    seconds = round(time.monotonic() - start, 3)
    print("REAL_RUN", label, result.returncode, seconds, flush=True)
    path = state / (label + ".json")
    try:
        receipt = read_receipt(path, result.returncode)
    except (OSError, ValueError):
        # Invalid/empty-success evidence is never substituted for a pass.
        print("REAL_INVALID_RECEIPT", label, result.returncode,
              result.stdout[-1800:], result.stderr[-1800:], flush=True)
        return None, seconds, result.returncode
    if result.returncode:
        print("REAL_NONPASSING", label, result.stdout[-1800:], flush=True)
    return receipt, seconds, result.returncode


def clean(root):
    return not git(root, "status", "--porcelain", "--untracked-files=all",
                   "--ignore-submodules=none").strip()


def main():
    root = Path.cwd().resolve()
    base = git(root, "rev-parse", "HEAD").decode().strip()
    if not clean(root):
        raise ValueError("qualification checkout not clean")
    with tempfile.TemporaryDirectory(prefix="actual-selector-") as tmp:
        root_state = Path(tmp)
        seed_state = root_state / "baseline"
        seed_state.mkdir()
        baseline, full_time, _ = run(root, seed_state, "baseline")
        seed, seed_time, _ = run(root, seed_state, "seed", *TESTMON, "--testmon-noselect")
        if (baseline is None or seed is None or baseline.exit_code or seed.exit_code
                or baseline.selected != baseline.observed or not baseline.selected
                or seed != baseline or not (seed_state / "testmon.sqlite").is_file()
                or not clean(root)):
            raise ValueError("unfiltered and instrumented baseline not equivalent")
        print("REAL_BASELINE", json.dumps({
            "revision": base, "nodes": len(baseline.selected), "cohort": COHORT,
            "unfiltered_seconds": full_time, "seed_seconds": seed_time,
        }), flush=True)

        for name, path, old, new, witness in CASES:
            state = root_state / name
            state.mkdir()
            start = time.monotonic()
            shutil.copy2(seed_state / "testmon.sqlite", state / "testmon.sqlite")
            copy_seconds = round(time.monotonic() - start, 6)
            target = root / path
            source = target.read_text(encoding="utf-8")
            if source.count(old) != 1:
                raise ValueError("ambiguous synthetic edit")
            try:
                target.write_text(source.replace(old, new), encoding="utf-8")
                git(root, "add", "--", path)
                git(root, "-c", "user.name=Synthetic qualification",
                    "-c", "user.email=synthetic@example.invalid",
                    "-c", "core.hooksPath=/dev/null", "commit", "-qm",
                    "Disposable synthetic test-selection fault")
                head = git(root, "rev-parse", "HEAD").decode().strip()
                raw = git(root, "diff", "--raw", "--no-abbrev", "--no-renames",
                          "--no-ext-diff", "--no-textconv", "-z", base, head, "--")
                if git(root, "diff", "--name-only", base, head).decode().splitlines() != [path]:
                    raise ValueError("unexpected experiment changes")
                route = classify(raw, (), ("tools/docling_synthetic_evaluation.py", "tools/release_admission.py"))
                full, elapsed, full_exit = run(root, state, "full")
                if (full is None or full.selected != baseline.selected
                        or full.selected != full.observed or full_exit != 1
                        or witness not in failed(full)):
                    raise ValueError("full-cohort oracle or seeded witness unavailable")
                results = {}
                for engine, options in (
                    ("testmon", (*TESTMON, "--testmon-nocollect")),
                    ("impacted", ("-p", "pytest_impacted.plugin", "--impacted",
                                  "--impacted-module=tools", "--impacted-tests-dir=tests",
                                  "--impacted-git-mode=branch", "--impacted-base-branch=" + base,
                                  "--impacted-conftest-imports", "--impacted-package-imports",
                                  "--impacted-invalidate-all=*.json", "--impacted-backend=python")),
                ):
                    selected, seconds, code = run(root, state, engine, *options)
                    results[engine] = {
                        "seconds": seconds, "exit": code,
                        "invalid_receipt": selected is None,
                        "comparison": None if selected is None else compare(baseline, selected, full),
                        "acceptance": False,
                    }
                if not clean(root):
                    raise ValueError("checkout changed during experiment")
                print("REAL_CASE", json.dumps({
                    "case": name, "base": base, "head": head, "route": route,
                    "full_count": len(full.selected), "full_failures": len(failed(full)),
                    "full_seconds": elapsed, "seed_copy_seconds": copy_seconds,
                    "engines": results, "acceptance": False,
                }, sort_keys=True), flush=True)
            finally:
                # Only the fixed local disposable qualification checkout is restored.
                git(root, "restore", "--source=" + base, "--staged", "--worktree", "--", path)
                git(root, "switch", "--detach", base)
                if not clean(root):
                    raise ValueError("disposable checkout did not restore")
        print("REAL_SUMMARY", json.dumps({
            "cases": len(CASES), "cohort": COHORT, "acceptance": False,
        }), flush=True)


if __name__ == "__main__":
    main()
