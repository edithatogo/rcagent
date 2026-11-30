"""Run conservative documentation previews using rcagent's existing validators."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from quality.testmon_shadow import clean_head, diff
from quality.validation_scope import classify


def commands(route: str, base: str, head: str) -> tuple[tuple[str, ...], ...]:
    python = (sys.executable, "-m")
    if route != "docs":
        return ((*python, "tools.full_validation"),)
    return (
        ("git", "diff", "--check", base, head, "--"),
        (*python, "tools.check_gremlins", "."),
        (*python, "tools.validate_repository"),
        (*python, "pytest", "tests/test_validate_repository.py", "tests/test_full_validation.py", "tests/test_safety_work_schema.py", "-q"),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="Full ancestor commit SHA")
    parser.add_argument("--reviewed-doc", action="append", default=[], help="Exact prose path with reviewed consumers; repeat as needed")
    args = parser.parse_args()
    root = Path.cwd().resolve()
    route = "full"
    head = ""
    try:
        head = clean_head(root)
        route = classify(diff(root, args.base, head), tuple(args.reviewed_doc), ())
    except (ValueError, OSError, subprocess.SubprocessError):
        if not (root / "tools/full_validation.py").is_file():
            raise ValueError("run from the rcagent repository root") from None
    print(f"Route: {route}; no acceptance exemption.", flush=True)
    for command in commands(route, args.base, head):
        result = subprocess.run(command, cwd=root, check=False)  # nosec B603 -- fixed local validation commands, no shell
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
