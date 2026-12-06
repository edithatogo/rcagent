"""Stage the explicitly selected CPU-only experiment environment; no model execution."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parent
PYTHON = "/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python"
UV = shutil.which("uv")
MIN_FREE = 4 * 1024**3


def run(name: str, command: list[str], timeout: int) -> dict:
    if shutil.disk_usage(ROOT).free < MIN_FREE:
        raise RuntimeError("disk reserve below 4 GiB before " + name)
    started = time.time()
    environment = dict(os.environ)
    environment.update(TMPDIR=str(ROOT / "tmp"), UV_NO_CACHE="1")
    print(json.dumps({"stage": name, "status": "started"}), flush=True)
    with (ROOT / "logs" / (name + ".log")).open("w") as log:
        result = subprocess.run(command, cwd=ROOT, env=environment, stdout=log,
                                stderr=subprocess.STDOUT, timeout=timeout, check=False)
    receipt = {"stage": name, "argv": command, "exit_code": result.returncode,
               "wall_seconds": time.time() - started,
               "disk_free_after": shutil.disk_usage(ROOT).free}
    print(json.dumps(receipt), flush=True)
    if result.returncode:
        raise RuntimeError("setup stage failed: " + name)
    if receipt["disk_free_after"] < MIN_FREE:
        raise RuntimeError("disk reserve below 4 GiB after " + name)
    return receipt


def main() -> None:
    stages = []
    failure = None
    try:
        if UV is None:
            raise RuntimeError("uv unavailable")
        stages.append(run("resolve", [UV, "pip", "compile", "--python", PYTHON,
            "--generate-hashes", "--no-cache", "requirements.in", "--output-file", "requirements.lock"], 180))
        lock = (ROOT / "requirements.lock").read_text()
        if any(name in lock.lower() for name in ("nvidia-", "cuda-bindings", "triton==")):
            raise RuntimeError("CUDA dependency present in CPU lock")
        stages.append(run("venv", [UV, "venv", "--python", PYTHON, ".venv"], 30))
        stages.append(run("install", [UV, "pip", "sync", "--python", str(ROOT / ".venv/bin/python"),
            "--require-hashes", "--no-cache", "requirements.lock"], 420))
        stages.append(run("freeze", [UV, "pip", "freeze", "--python", str(ROOT / ".venv/bin/python")], 30))
    except Exception as exc:
        failure = type(exc).__name__ + ": " + str(exc)
        print(json.dumps({"failure": failure}), flush=True)
    receipt = {"schema": "scratch-granite-setup-1.0", "stages": stages, "failure": failure,
               "model_executed": False, "no_cuda_dependencies": failure is None}
    for name in ("requirements.in", "requirements.lock"):
        path = ROOT / name
        if path.exists():
            receipt[name + "_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    (ROOT / "receipts/setup.json").write_text(json.dumps(receipt, indent=2) + "\n")
    if failure:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
