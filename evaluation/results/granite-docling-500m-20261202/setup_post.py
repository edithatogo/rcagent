"""Prepare a separate maintained DocLang postprocessor without touching inference."""
from __future__ import annotations

import hashlib
import json

from setup_env import ROOT, PYTHON, UV, run


def main() -> None:
    if UV is None:
        raise RuntimeError("uv unavailable")
    frozen = (ROOT / "receipts/preregistered-manifest.json").read_bytes()
    stages = []
    failure = None
    try:
        stages.append(run("post-resolve", [UV, "pip", "compile", "--python", PYTHON,
            "--generate-hashes", "--no-cache", "requirements-post.in", "--output-file", "requirements-post.lock"], 180))
        lock = (ROOT / "requirements-post.lock").read_text().lower()
        if any(name in lock for name in ("nvidia-", "cuda-bindings", "torch==", "transformers==")):
            raise RuntimeError("unexpected model runtime dependency in postprocessing lock")
        stages.append(run("post-venv", [UV, "venv", "--python", PYTHON, ".post-venv"], 30))
        stages.append(run("post-install", [UV, "pip", "sync", "--python", str(ROOT / ".post-venv/bin/python"),
            "--require-hashes", "--no-cache", "requirements-post.lock"], 240))
        if (ROOT / "receipts/preregistered-manifest.json").read_bytes() != frozen:
            raise RuntimeError("inference preregistration changed")
    except Exception as exc:
        failure = type(exc).__name__ + ": " + str(exc)
        print(json.dumps({"failure": failure}), flush=True)
    receipt = {"schema": "scratch-granite-post-setup-1.0", "stages": stages, "failure": failure,
               "inference_environment_modified": False, "inference_rerun": False,
               "preregistered_manifest_sha256": hashlib.sha256(frozen).hexdigest()}
    path = ROOT / "requirements-post.lock"
    if path.exists():
        receipt["post_lock_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    (ROOT / "receipts/post-setup.json").write_text(json.dumps(receipt, indent=2) + "\n")
    if failure:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
