"""Install the archived inference lock in a NEW replay directory, without resolving."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from setup_env import ROOT, run

LOCK_SHA256 = "4ba20ab25b1985152a141ae7a458c84924a6970d20b3d53b770dbec9056e8080"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--python", required=True)
    args = parser.parse_args()
    python = str(Path(args.python).resolve(strict=True))
    uv = shutil.which("uv")
    if uv is None:
        raise RuntimeError("uv unavailable")
    if (ROOT / "receipts/setup.json").exists() or (ROOT / ".venv").exists():
        raise RuntimeError("replay must use a new directory, not overwrite an archived experiment")
    version = subprocess.check_output([python, "-c", "import platform; print(platform.python_version())"],
                                      text=True, timeout=10).strip()
    if version != "3.12.16":
        raise RuntimeError("this archived lock targets Python 3.12.16; choose a separately reviewed setup for other versions")
    lock = ROOT / "requirements.lock"
    if hashlib.sha256(lock.read_bytes()).hexdigest() != LOCK_SHA256:
        raise RuntimeError("archived inference lock changed")
    for directory in ("receipts", "logs", "outputs", "tmp", "model", "hf-empty", "torch-empty", "source-review"):
        (ROOT / directory).mkdir(exist_ok=True)
    stages = []
    failure = None
    try:
        stages.append(run("replay-venv", [uv, "venv", "--python", python, ".venv"], 30))
        stages.append(run("replay-install", [uv, "pip", "sync", "--python", str(ROOT / ".venv/bin/python"),
                          "--require-hashes", "--no-cache", "requirements.lock"], 420))
    except Exception as exc:
        failure = type(exc).__name__ + ": " + str(exc)
    receipt = {"schema": "scratch-granite-setup-1.0", "stages": stages, "failure": failure,
               "requirements.lock_sha256": LOCK_SHA256, "model_executed": False,
               "setup_mode": "replay of archived lock without dependency resolution",
               "replay_setup_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (ROOT / "receipts/setup.json").write_text(json.dumps(receipt, indent=2) + "\n")
    if failure:
        raise SystemExit(failure)


if __name__ == "__main__":
    main()
