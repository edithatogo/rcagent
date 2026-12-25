"""Single bounded installation of the unchanged optional DocLang post lock."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import signal
import subprocess
import sys
import time

REPO = Path("/workspace/scratch/8cc474556c72/rcagent")
ROOT = Path("/tmp/rcagent-doclang-native-20261220-attempt2")
PERSISTENT = REPO / "evaluation/results/doclang-tables-20261220/native-runtime/attempt2"
LOCK = REPO / "evaluation/results/granite-docling-500m-20261202/requirements-post.lock"
CAP = 400 * 1024 * 1024
RESERVE = 512 * 1024 * 1024


def file_bytes(path: Path) -> int:
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file() and not item.is_symlink())


def available_memory() -> int:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) * 1024
    raise RuntimeError("memory preflight unavailable")


def process_rss(pid: int) -> int:
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    except FileNotFoundError:
        return 0
    return 0


def main() -> None:
    PERSISTENT.mkdir(parents=True, exist_ok=True)
    if (PERSISTENT / "setup.json").exists():
        raise RuntimeError("attempt2 already has a setup receipt")
    ROOT.mkdir(exist_ok=False)
    (ROOT / "tmp").mkdir()
    (ROOT / "cache").mkdir()
    started = time.perf_counter()
    lock_bytes = LOCK.read_bytes()
    result = {
        "schema_version": "doclang-native-setup-1.0",
        "run_id": "doclang-native-20261220-attempt2",
        "prior_attempt_receipt": "../setup-interruption.json",
        "status": "setup_started",
        "fixture_plan_sha256": hashlib.sha256((PERSISTENT.parent / "plan.json").read_bytes()).hexdigest(),
        "date": "2026-12-20",
        "date_basis": "Australia/Brisbane",
        "python": sys.version,
        "platform": platform.platform(),
        "lock_path": str(LOCK.relative_to(REPO)),
        "lock_sha256": hashlib.sha256(lock_bytes).hexdigest(),
        "setup_bytes_cap": CAP,
        "sampled_root_process_rss_cap": CAP,
        "host_memory_reserve": RESERVE,
        "preflight_available_memory": available_memory(),
        "attempts": [],
        "model_calls": 0,
        "core_environment_modified": False,
    }
    receipt_path = PERSISTENT / "setup.json"
    receipt_path.write_text(json.dumps(result, indent=2) + "\n")
    if result["preflight_available_memory"] < CAP + RESERVE:
        result["status"] = "blocked_preflight_memory"
        receipt_path.write_text(json.dumps(result, indent=2) + "\n")
        return
    env = dict(os.environ)
    env.update(UV_CACHE_DIR=str(ROOT / "cache"), TMPDIR=str(ROOT / "tmp"),
               UV_NO_CACHE="1", UV_PYTHON_DOWNLOADS="never", UV_HTTP_RETRIES="0",
               UV_CONCURRENT_DOWNLOADS="2", UV_CONCURRENT_INSTALLS="2",
               UV_LINK_MODE="copy", PYTHONDONTWRITEBYTECODE="1")
    uv = "/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/uv"
    commands = [
        [uv, "venv", "--python", sys.executable, str(ROOT / "venv")],
        [uv, "pip", "sync", "--python", str(ROOT / "venv/bin/python"),
         "--require-hashes", "--only-binary", ":all:", "--no-cache", str(LOCK)],
    ]
    for index, command in enumerate(commands):
        tick = time.perf_counter()
        observed_peak = 0
        reason = None
        logfile = PERSISTENT / f"setup-{index}.log"
        result["current_stage"] = index
        result["current_command"] = command
        receipt_path.write_text(json.dumps(result, indent=2) + "\n")
        with logfile.open("xb") as stream:
            process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT,
                                       env=env, start_new_session=True)
            while process.poll() is None:
                observed_peak = max(observed_peak, process_rss(process.pid))
                if time.perf_counter() - tick > 180:
                    reason = "time_limit"
                elif file_bytes(ROOT) > CAP:
                    reason = "task_owned_file_limit"
                elif observed_peak > CAP:
                    reason = "sampled_root_process_memory_limit"
                elif available_memory() < RESERVE:
                    reason = "host_memory_reserve"
                if reason:
                    os.killpg(process.pid, signal.SIGKILL)
                    break
                time.sleep(0.1)
            code = process.wait()
        row = {"command": command, "exit_code": code,
               "elapsed_seconds": time.perf_counter() - tick,
               "sampled_root_process_peak_rss_bytes": observed_peak,
               "termination_reason": reason, "log_sha256": hashlib.sha256(logfile.read_bytes()).hexdigest(),
               "task_owned_bytes_after": file_bytes(ROOT)}
        result["attempts"].append(row)
        receipt_path.write_text(json.dumps(result, indent=2) + "\n")
        if code or reason:
            result["status"] = "setup_failed_no_retry"
            break
    else:
        result["status"] = "installed"
    result["elapsed_seconds"] = time.perf_counter() - started
    result["controller_peak_rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    result["limits"] = [
        "Sampled installer-root RSS and task-directory bytes, not hard descendant memory containment.",
        "No retry of failed installation; no model packages or clinical documents are acquired.",
    ]
    receipt_path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
