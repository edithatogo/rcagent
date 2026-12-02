"""Bound the separate upstream postprocessor; never invoke model generation."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

import psutil

from supervise import ENVIRONMENT

ROOT = Path(__file__).resolve().parent


def main() -> None:
    frozen = json.loads((ROOT / "receipts/post-preregistered-manifest.json").read_text())
    budget = frozen["budget"]
    samples = []
    reason = None
    started = time.monotonic()
    with (ROOT / "logs/postprocess.log").open("w") as log:
        process = subprocess.Popen([str(ROOT / ".post-venv/bin/python"), str(ROOT / "postprocess.py")],
            cwd=ROOT, env=ENVIRONMENT, stdout=log, stderr=subprocess.STDOUT,
            close_fds=True, start_new_session=True)
        observed = psutil.Process(process.pid)
        while process.poll() is None:
            elapsed = time.monotonic() - started
            try:
                children = [observed, *observed.children(recursive=True)]
                rss = sum(child.memory_info().rss for child in children if child.is_running())
            except psutil.NoSuchProcess:
                rss = 0
            available = psutil.virtual_memory().available
            disk_free = shutil.disk_usage(ROOT).free
            samples.append({"seconds": round(elapsed, 3), "rss_bytes": rss,
                            "available_memory_bytes": available, "disk_free_bytes": disk_free})
            if elapsed > budget["wall_seconds"]:
                reason = "wall_time_budget"
            elif rss > budget["rss_bytes"]:
                reason = "rss_budget"
            elif available < budget["available_memory_reserve_bytes"]:
                reason = "available_memory_reserve"
            elif disk_free < budget["disk_free_reserve_bytes"]:
                reason = "disk_free_reserve"
            if reason:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                break
            time.sleep(0.2)
        code = process.wait()
    receipt = {"schema": "scratch-granite-post-supervisor-1.0", "exit_code": code,
               "termination_reason": reason, "wall_seconds": time.monotonic() - started,
               "peak_sampled_rss_bytes": max((row["rss_bytes"] for row in samples), default=0),
               "budget": budget, "samples": samples, "inherited_environment": False,
               "inherited_file_descriptors": "standard pipes/files only", "inference_rerun": False}
    (ROOT / "receipts/post-supervisor.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({key: receipt[key] for key in ("exit_code", "termination_reason", "wall_seconds", "peak_sampled_rss_bytes")}))
    if code or reason:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
