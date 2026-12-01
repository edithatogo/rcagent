"""Bound one child experiment process and retain failures and measured resources."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

import psutil

ROOT = Path(__file__).resolve().parent
BUDGET = {"wall_seconds": 180, "rss_bytes": 5_368_709_120,
          "available_memory_reserve_bytes": 1_073_741_824,
          "disk_free_reserve_bytes": 4_294_967_296, "sample_interval_seconds": 0.2}
ENVIRONMENT = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
    "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
    "DO_NOT_TRACK": "1", "HF_HUB_DISABLE_XET": "1", "USE_HUB_KERNELS": "0",
    "TOKENIZERS_PARALLELISM": "false", "OMP_NUM_THREADS": "4", "MKL_NUM_THREADS": "4",
    "OPENBLAS_NUM_THREADS": "4", "NUMEXPR_NUM_THREADS": "4", "PYTHONHASHSEED": "0",
    "HF_HOME": str(ROOT / "hf-empty"), "TORCH_HOME": str(ROOT / "torch-empty"),
    "TMPDIR": str(ROOT / "tmp")}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("processor", "infer"))
    phase = parser.parse_args().phase
    if phase == "infer":
        frozen = json.loads((ROOT / "receipts/preregistered-manifest.json").read_text())
        if frozen["budget"] != BUDGET:
            raise RuntimeError("supervisor budget differs from preregistration")
    samples = []
    reason = None
    start = time.monotonic()
    argv = [str(ROOT / ".venv/bin/python"), str(ROOT / "experiment.py"), phase]
    print(json.dumps({"phase": phase, "status": "starting", "budget": BUDGET}), flush=True)
    with (ROOT / "logs" / (phase + ".log")).open("w") as log:
        process = subprocess.Popen(argv, cwd=ROOT, env=ENVIRONMENT, stdout=log,
                                   stderr=subprocess.STDOUT, close_fds=True, start_new_session=True)
        observed = psutil.Process(process.pid)
        while process.poll() is None:
            elapsed = time.monotonic() - start
            try:
                children = [observed, *observed.children(recursive=True)]
                rss = sum(child.memory_info().rss for child in children if child.is_running())
            except psutil.NoSuchProcess:
                rss = 0
            available = psutil.virtual_memory().available
            disk_free = shutil.disk_usage(ROOT).free
            samples.append({"seconds": round(elapsed, 3), "rss_bytes": rss,
                            "available_memory_bytes": available, "disk_free_bytes": disk_free})
            if elapsed > BUDGET["wall_seconds"]:
                reason = "wall_time_budget"
            elif rss > BUDGET["rss_bytes"]:
                reason = "rss_budget"
            elif available < BUDGET["available_memory_reserve_bytes"]:
                reason = "available_memory_reserve"
            elif disk_free < BUDGET["disk_free_reserve_bytes"]:
                reason = "disk_free_reserve"
            if reason:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                break
            time.sleep(BUDGET["sample_interval_seconds"])
        code = process.wait()
    receipt = {"schema": "scratch-granite-supervisor-1.0", "phase": phase,
               "exit_code": code, "termination_reason": reason, "budget": BUDGET,
               "wall_seconds": time.monotonic() - start,
               "peak_sampled_rss_bytes": max((row["rss_bytes"] for row in samples), default=0),
               "samples": samples, "environment_keys": sorted(ENVIRONMENT),
               "inherited_environment": False, "inherited_file_descriptors": "standard pipes/files only",
               "weights_or_credentials_in_receipt": False}
    (ROOT / "receipts" / (phase + "-supervisor.json")).write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({key: receipt[key] for key in
        ("phase", "exit_code", "termination_reason", "wall_seconds", "peak_sampled_rss_bytes")}), flush=True)
    if code or reason:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
