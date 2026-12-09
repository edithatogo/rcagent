"""Disposable synthetic comparison only; no selected-only acceptance.

Use the existing native outcome recorder and advisory scope classifier.
The test fixture is invented and contains no case data. No remote Git operations.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from quality.native_receipt import Receipt, compare, identities, read_receipt
from quality.validation_scope import classify

FILES = {
    "pytest.ini": "[pytest]\ntestpaths = tests\n",
    "tools/__init__.py": "",
    "tools/calculation.py": "def value():\n    return 4\n",
    "tools/bridge.py": "from tools.calculation import value\n",
    "tools/dynamic_value.py": "def value():\n    return 4\n",
    "tools/child.py": "print(4)\n",
    "tools/unused.py": "def value():\n    return 4\n",
    "data/input.json": '{"value": 4}\n',
    "tests/conftest.py": "import pytest\n@pytest.fixture\ndef number():\n    return 4\n",
    "tests/test_direct.py": "from tools.calculation import value\ndef test_direct():\n    assert value() == 4\n",
    "tests/test_transitive.py": "from tools.bridge import value\ndef test_transitive():\n    assert value() == 4\n",
    "tests/test_dynamic.py": 'import importlib\ndef test_dynamic():\n    name = "tools." + "_".join(("dynamic", "value"))\n    assert importlib.import_module(name).value() == 4\n',
    "tests/test_fixture.py": "def test_fixture(number):\n    assert number == 4\n",
    "tests/test_data.py": 'import json\nfrom pathlib import Path\ndef test_data():\n    assert json.loads(Path("data/input.json").read_text())["value"] == 4\n',
    "tests/test_child.py": 'import subprocess\nimport sys\ndef test_child():\n    assert subprocess.check_output([sys.executable, "tools/child.py"], text=True, timeout=5).strip() == "4"\n',
}
# Each injected change has an independently predeclared failing-node set.
CASES = {
    "direct_and_transitive": ("tools/calculation.py", "return 4", "return 5",
                              {"tests/test_direct.py::test_direct", "tests/test_transitive.py::test_transitive"}),
    "dynamic_import": ("tools/dynamic_value.py", "return 4", "return 5",
                       {"tests/test_dynamic.py::test_dynamic"}),
    "shared_fixture": ("tests/conftest.py", "return 4", "return 5",
                       {"tests/test_fixture.py::test_fixture"}),
    "static_resource": ("data/input.json", '"value": 4', '"value": 5',
                        {"tests/test_data.py::test_data"}),
    "subprocess": ("tools/child.py", "print(4)", "print(5)",
                   {"tests/test_child.py::test_child"}),
    "irrelevant_code": ("tools/unused.py", "return 4", "return 5", set()),
}
REVIEWED = ("tools/calculation.py", "tools/unused.py")
TESTMON = ("-p", "testmon.pytest_testmon", "--testmon")


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(
        ("git", "-C", str(root), *args), timeout=15, stderr=subprocess.STDOUT
    )


def run(root: Path, state: Path, name: str, *options: str):
    env = dict(os.environ, RCAGENT_NATIVE_RECEIPT=str(state / (name + ".json")),
               TESTMON_DATAFILE=str(state / "testmon.sqlite"),
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    start = time.monotonic()
    proc = subprocess.run(
        (sys.executable, "-B", "-m", "pytest", "-q", "-p", "quality.native_receipt", *options),
        cwd=root, env=env, capture_output=True, text=True, timeout=60, check=False,
    )
    seconds = round(time.monotonic() - start, 6)
    # Preserve a failed experiment rather than fabricate a successful selection.
    receipt_path = state / (name + ".json")
    try:
        receipt = read_receipt(receipt_path, proc.returncode)
    except (OSError, ValueError):
        print("INVALID_NATIVE_RECEIPT", name, proc.returncode, proc.stdout[-1500:], proc.stderr[-1500:], flush=True)
        # Some selector plugins deliberately override pytest's no-tests exit.
        # Record only a verified empty observation for this synthetic comparison.
        # This is not a valid native receipt or an acceptance result.
        if name not in {"testmon", "impacted"} or proc.returncode != 0:
            raise
        with receipt_path.open("rb") as handle:
            raw = handle.read(16 * 1024 * 1024 + 1)
        if len(raw) > 16 * 1024 * 1024:
            raise ValueError("oversized raw empty receipt")
        data = json.loads(raw)
        if (type(data) is not dict or set(data) != {"exit", "observed", "selected", "reports", "collection_errors"}
                or type(data["exit"]) is not int or data["exit"] not in (0, 5)
                or data["selected"] != [] or data["reports"] != [] or data["collection_errors"] != []):
            raise ValueError("unexpected invalid raw receipt")
        observed = identities(data["observed"])
        # Testmon can short-circuit collection entirely. The separate full
        # oracle, not this invalid receipt, supplies the test denominator.
        receipt = Receipt(observed, set(), {}, proc.returncode)
    return receipt, seconds


def failed(receipt):
    return {node for node, phases in receipt.outcomes.items()
            if any(outcome in {"failed", "strict_xpass"} for _, outcome in phases)}


def experiment(name: str, change: tuple[str, str, str, set[str]]):
    path, before, after, expected = change
    with tempfile.TemporaryDirectory(prefix="selector-synthetic-") as directory:
        state = Path(directory) / "state"
        root = Path(directory) / "repo"
        state.mkdir()
        root.mkdir()
        for file, contents in FILES.items():
            target = root / file
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(contents, encoding="utf-8")
        # Keep bytecode/pytest caches out of the synthetic change inventory.
        (root / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n", encoding="utf-8")
        git(root, "init", "-q")
        git(root, "config", "user.name", "Synthetic fixture")
        git(root, "config", "user.email", "synthetic@example.invalid")
        git(root, "config", "core.hooksPath", "/dev/null")
        git(root, "add", ".")
        git(root, "commit", "-qm", "synthetic baseline")
        base = git(root, "rev-parse", "HEAD").decode().strip()

        baseline, baseline_seconds = run(root, state, "baseline")
        seed, seed_seconds = run(root, state, "seed", *TESTMON, "--testmon-noselect")
        if baseline.exit_code or seed != baseline or len(baseline.selected) != 6:
            raise ValueError("baseline/seed parity failed")

        target = root / path
        source = target.read_text(encoding="utf-8")
        if source.count(before) != 1:
            raise ValueError("ambiguous synthetic edit")
        target.write_text(source.replace(before, after), encoding="utf-8")
        git(root, "add", "--", path)
        git(root, "commit", "-qm", "synthetic change")
        head = git(root, "rev-parse", "HEAD").decode().strip()
        raw = git(root, "diff", "--raw", "--no-abbrev", "--no-renames",
                  "--no-ext-diff", "--no-textconv", "-z", base, head, "--")
        route = classify(raw, (), REVIEWED)

        # Compare raw selector behavior independently, even for unsupported
        # changes. Production policy uses full validation outside shadow scope.
        full, full_seconds = run(root, state, "full")
        if full.observed != full.selected or full.selected != baseline.selected or failed(full) != expected:
            raise ValueError("independent full oracle did not observe the expected fault")
        results = {}
        for engine, options in (
            ("testmon", (*TESTMON, "--testmon-nocollect")),
            ("impacted", ("-p", "pytest_impacted.plugin", "--impacted",
                          "--impacted-module=tools", "--impacted-tests-dir=tests",
                          "--impacted-git-mode=branch", "--impacted-base-branch=" + base,
                          "--impacted-conftest-imports", "--impacted-package-imports",
                          "--impacted-invalidate-all=*.json", "--impacted-backend=python")),
        ):
            selected, seconds = run(root, state, engine, *options)
            counts = compare(baseline, selected, full)
            empty_success = not selected.selected and selected.exit_code == 0
            comparison_clean = not any(value for key, value in counts.items() if key not in {"selected", "full"})
            results[engine] = {
                "seconds": seconds, "exit": selected.exit_code, **counts,
                "empty_success_invalid_receipt": empty_success,
                "observed": len(selected.observed),
                "raw_detection_complete": comparison_clean and not empty_success,
                "policy_route": "full" if route != "shadow" or not comparison_clean or empty_success else "advisory_shadow",
            }
        return {
            "case": name, "base": base, "head": head, "route": route,
            "expected_failures": len(expected), "baseline_seconds": baseline_seconds,
            "seed_seconds": seed_seconds, "full_seconds": full_seconds,
            "full_count": len(full.selected), "full_exit": full.exit_code,
            "engines": results, "acceptance": False,
        }


if __name__ == "__main__":
    rows = []
    for case, change in CASES.items():
        row = experiment(case, change)
        rows.append(row)
        print("SELECTOR_CASE", json.dumps(row, sort_keys=True), flush=True)
    # No score hides a missed regression. A successful experiment means
    # the oracle and reporting ran, not that either selector is admitted.
    print("SELECTOR_SUMMARY", json.dumps({
        "cases": len(rows), "acceptance": False,
        "expected_failures": sum(row["expected_failures"] for row in rows),
        "misses": {engine: sum(row["engines"][engine]["omitted_failures"] for row in rows)
                   for engine in ("testmon", "impacted")},
    }, sort_keys=True), flush=True)
