"""Local, opt-in testmon shadow experiment; never substitute for acceptance."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from quality.validation_scope import classify
from quality.native_receipt import compare, read_receipt

Identity = tuple[str, str, str]
Report = dict[Identity, str]
VERSION = "2.4.1"
SHA = re.compile(r"[0-9a-f]{40}")


def read_report(path: Path) -> Report:
    """Historical JUnit reader; not used for native shadow qualification."""
    with path.open("rb") as handle:
        data = handle.read(16 * 1024 * 1024 + 1)
    if len(data) > 16 * 1024 * 1024 or b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise ValueError("unsupported report")
    root = ET.fromstring(data)
    if root.tag != "testsuites":
        raise ValueError("unsupported report root")
    results: Report = {}
    for case in root.iter("testcase"):
        file = case.get("file")
        classname = case.get("classname")
        name = case.get("name")
        if not file or not classname or not name:
            raise ValueError("missing test identity")
        key = (file, classname, name)
        if key in results:
            raise ValueError("duplicate test identity")
        results[key] = next((kind for kind in ("error", "failure", "skipped") if case.find(kind) is not None), "passed")
    return results


def compare_reports(selected: Report, full: Report) -> dict[str, int]:
    return {
        "selected": len(selected),
        "full": len(full),
        "omitted_failures": sum(outcome in {"error", "failure"} and key not in selected for key, outcome in full.items()),
        "outcome_mismatches": sum(key in full and outcome != full[key] for key, outcome in selected.items()),
        "unexpected_selected": sum(key not in full for key in selected),
    }


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(("git", "-C", str(root), *args), timeout=30)  # nosec B603 B607 -- local Git, no shell


def clean_head(root: Path) -> str:
    if git(root, "rev-parse", "--show-prefix").strip() or git(root, "status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none"):
        raise ValueError("run at root of a clean dedicated public/synthetic checkout")
    head = git(root, "rev-parse", "HEAD").decode("ascii").strip()
    if not SHA.fullmatch(head):
        raise ValueError("unsupported revision identity")
    return head


def environment_identity() -> str:
    if importlib.metadata.version("pytest-testmon") != VERSION:
        raise ValueError("unexpected testmon version")
    packages = sorted((dist.metadata.get("Name", ""), dist.version) for dist in importlib.metadata.distributions())
    return hashlib.sha256(json.dumps([sys.executable, sys.version, sys.platform, packages], sort_keys=True).encode()).hexdigest()


def run_pytest(root: Path, state: Path, label: str, *options: str) -> tuple[int, float]:
    env = {key: value for key, value in os.environ.items() if not key.startswith(("TESTMON_", "TMNET_", "PYTEST_", "COVERAGE_"))}
    env["TESTMON_DATAFILE"] = str(state / "testmon.sqlite")
    env["RCAGENT_NATIVE_RECEIPT"] = str(state / f"{label}.native.json")
    command = (sys.executable, "-m", "pytest", "-p", "quality.native_receipt", *options)
    start = time.monotonic()
    result = subprocess.run(command, cwd=root, env=env, check=False, timeout=1800)  # nosec B603 -- fixed local Python module, no shell
    return result.returncode, round(time.monotonic() - start, 3)


def diff(root: Path, base: str, head: str) -> bytes:
    if not SHA.fullmatch(base) or not SHA.fullmatch(head):
        raise ValueError("use full revision identities")
    git(root, "merge-base", "--is-ancestor", base, head)
    return git(root, "diff", "--raw", "--no-abbrev", "--no-renames", "--no-ext-diff", "--no-textconv", "--ignore-submodules=none", "-z", base, head, "--")


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("seed", "compare"))
    parser.add_argument("--state", required=True, type=Path)
    parser.add_argument("--reviewed-python", action="append", default=[], help="Exact path whose consumers have been reviewed; repeat as needed")
    args = parser.parse_args()
    root = Path.cwd().resolve()
    state = args.state.resolve()
    if state == root or root in state.parents:
        raise ValueError("private experiment state must be outside the checkout")
    head = clean_head(root)
    identity = environment_identity()
    if args.mode == "seed":
        state.mkdir(mode=0o700, parents=False, exist_ok=False)
        code, elapsed = run_pytest(root, state, "seed", "--testmon", "--testmon-noselect")
        full_code, full_elapsed = run_pytest(root, state, "baseline", "--no-testmon")
        seed = read_receipt(state / "seed.native.json", code)
        full = read_receipt(state / "baseline.native.json", full_code)
        if code or full_code or not full.selected or full.observed != full.selected or seed != full or not (state / "testmon.sqlite").is_file() or clean_head(root) != head or environment_identity() != identity:
            raise ValueError("baseline not qualified; use a new experiment directory")
        (state / "baseline.json").write_text(json.dumps({"head": head, "root": str(root), "environment": identity, "count": len(full.selected), "seed_seconds": elapsed, "full_seconds": full_elapsed, "database_sha256": digest(state / "testmon.sqlite"), "baseline_sha256": digest(state / "baseline.native.json")}), encoding="utf-8")
        print(f"Baseline recorded: {len(full.selected)} exact node identities; seed {elapsed}s; full {full_elapsed}s; advisory only.")
        return 0
    if not state.is_dir() or not (state / "baseline.json").is_file() or (state / "attempt").exists():
        raise ValueError("missing or consumed seed; use a new experiment directory")
    baseline = json.loads((state / "baseline.json").read_text(encoding="utf-8"))
    if baseline["root"] != str(root) or baseline["environment"] != identity or not (state / "testmon.sqlite").is_file():
        raise ValueError("seed checkout, environment or database does not match; run ordinary full validation")
    if baseline["database_sha256"] != digest(state / "testmon.sqlite") or baseline["baseline_sha256"] != digest(state / "baseline.native.json"):
        raise ValueError("seed bytes changed; run ordinary full validation")
    try:
        scope = classify(diff(root, baseline["head"], head), (), tuple(args.reviewed_python))
    except (ValueError, OSError, subprocess.SubprocessError):
        scope = "full"
    (state / "attempt").mkdir(mode=0o700, exist_ok=False)
    selected_code = None
    selected_seconds = None
    selected_error = False
    if scope == "shadow":
        try:
            selected_code, selected_seconds = run_pytest(root, state, "selected", "--testmon", "--testmon-nocollect")
        except (OSError, subprocess.SubprocessError):
            selected_error = True
    full_code = None
    full_seconds = None
    full_error = None
    full = None
    baseline_full = None
    counts = None
    try:
        full_code, full_seconds = run_pytest(root, state, "full", "--no-testmon")
    except (OSError, subprocess.SubprocessError):
        full_error = "execution_error"
    if full_error is None:
        try:
            full = read_receipt(state / "full.native.json", full_code)
            baseline_full = read_receipt(state / "baseline.native.json", 0)
        except (OSError, ValueError):
            full_error = "invalid_receipt"
    if scope == "shadow" and not selected_error:
        try:
            selected = read_receipt(state / "selected.native.json", selected_code)
            if full_error is None and full is not None and baseline_full is not None:
                counts = compare(baseline_full, selected, full)
        except (OSError, ValueError):
            selected_error = True
    try:
        stable = clean_head(root) == head and environment_identity() == identity
    except (OSError, ValueError, subprocess.SubprocessError, importlib.metadata.PackageNotFoundError):
        stable = False
    collection_stable = (
        full_error is None and full is not None and baseline_full is not None
        and full.selected == full.observed == baseline_full.selected == baseline_full.observed
    )
    receipt = {"base": baseline["head"], "head": head, "route": scope, "selected_exit": selected_code, "full_exit": full_code, "selected_seconds": selected_seconds, "full_seconds": full_seconds, "comparison": counts, "selected_error": selected_error, "full_error": full_error, "stable": stable, "collection_stable": collection_stable, "acceptance": False}
    (state / "comparison.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    if full_error is not None or full is None or not full.selected or full_code or not stable or not collection_stable or selected_error:
        return 1
    if counts is not None and (any(value for key, value in counts.items() if key not in {"selected", "full"}) or selected_code not in {0, 5}):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
