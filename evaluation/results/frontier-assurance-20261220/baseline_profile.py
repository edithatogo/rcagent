"""Short diagnostic of the existing synthetic workload, without a Rust speedup claim.

Run with a bounded wall clock:
timeout 60s python evaluation/results/frontier-assurance-20261220/baseline_profile.py
The canonical 300-iteration workload is not qualified by this three-iteration probe.
"""
from __future__ import annotations

import cProfile
import json
import platform
import pstats
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools import profile_workload as workload


def main() -> None:
    canonical_iterations = workload.ITERATIONS
    workload.ITERATIONS = 3
    observed = workload.run_workload()
    print(json.dumps({"phase": "unprofiled_diagnostic", **observed}), flush=True)
    profiler = cProfile.Profile()
    profiler.enable()
    profiled = workload.run_workload()
    profiler.disable()
    stats = pstats.Stats(profiler)
    cumulative = sorted(
        (
            {"file": Path(key[0]).name, "line": key[1], "function": key[2], "calls": value[1], "cumulative_seconds": value[3]}
            for key, value in stats.stats.items()
        ),
        key=lambda row: row["cumulative_seconds"], reverse=True,
    )[:12]
    result = {
        "schema_version": "frontier-existing-workload-profile-1.0",
        "scope": "shared_execution_host_short_python_diagnostic",
        "python": platform.python_version(), "machine": platform.machine(),
        "workload_source_sha256": sha256((ROOT / "tools/profile_workload.py").read_bytes()).hexdigest(),
        "fixture_sha256": sha256(workload.FIXTURE.read_bytes()).hexdigest(),
        "dependency_lock_sha256": sha256((ROOT / "uv.lock").read_bytes()).hexdigest(),
        "canonical_iterations": canonical_iterations,
        "diagnostic_iterations_per_run": workload.ITERATIONS,
        "unprofiled_run": observed, "cprofile_run": profiled,
        "top_cumulative_functions": cumulative,
        "peak_rss_bytes": None, "rust_candidate_executed": False,
        "comparative_speedup": None, "new_migration_admitted": False,
        "qualifies_canonical_workload": False,
        "limitations": [
            "Three iterations on a shared host do not qualify latency, memory or a target device.",
            "The canonical 300-iteration repeated profile attempt was cancelled; its completion is not claimed.",
            "This diagnostic reuses schema validation/provenance; it is not a Frontier model workload.",
            "No matched Rust candidate or memory comparison was executed.",
        ],
    }
    Path(__file__).with_name("profiling.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"phase": "completed_diagnostic", "profiled_seconds": profiled["wall_seconds"], "new_migration_admitted": False}), flush=True)


if __name__ == "__main__":
    main()
