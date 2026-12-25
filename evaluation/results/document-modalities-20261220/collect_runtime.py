"""Record already-installed public OCR/runtime identities without recognition."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def identity(path: Path) -> dict:
    raw = path.read_bytes()
    return {"path": str(path.resolve()), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def write(path: Path, raw: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(raw)


def command(argv: list[str]) -> dict:
    process = subprocess.run(argv, capture_output=True, timeout=60, check=False)
    return {"argv": argv, "returncode": process.returncode,
        "stdout": process.stdout.decode("utf-8", errors="strict"),
        "stderr": process.stderr.decode("utf-8", errors="strict")}


def main() -> None:
    output = HERE / "runtime"
    output.mkdir(exist_ok=False)
    licences = []
    for source, filename in (
        ("/usr/share/doc/tesseract-ocr/copyright", "tesseract-copyright.txt"),
        ("/usr/share/doc/tesseract-ocr-eng/copyright", "eng-traineddata-copyright.txt"),
        ("/usr/share/common-licenses/Apache-2.0", "Apache-2.0.txt"),
    ):
        raw = Path(source).read_bytes()
        destination = output / filename
        write(destination, raw)
        licences.append({"source": identity(Path(source)), "retained": identity(destination)})
    executable = shutil.which("tesseract")
    if executable is None:
        raise RuntimeError("existing OCR executable unavailable")
    executable = str(Path(executable).resolve())
    version = command([executable, "--version"])
    packages = command(["dpkg-query", "-W", "tesseract-ocr", "tesseract-ocr-eng", "libtesseract5"])
    libraries = command(["ldd", executable])
    library_paths = sorted({token for token in libraries["stdout"].split()
                            if token.startswith("/") and Path(token).is_file()})
    artifacts = [identity(Path(path)) for path in (
        executable, "/usr/share/tesseract-ocr/5/tessdata/eng.traineddata",
        "/usr/share/tesseract-ocr/5/tessdata/configs/tsv", *library_paths)]
    verifier = ROOT / "evaluation/results/document-timeline-pilot-20261213/inspect_runtime.py"
    installed = command([sys.executable, str(verifier)])
    write(output / "installed-runtime-verification.stdout.json", installed["stdout"].encode())
    write(output / "installed-runtime-verification.stderr.txt", installed["stderr"].encode())
    if installed["returncode"] != 0:
        raise RuntimeError("existing installed-runtime RECORD verification failed")
    record = {"schema_version": "document-modalities-installed-runtime-1.0",
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(), "python_executable": identity(Path(sys.executable).resolve()),
        "platform": platform.platform(), "machine": platform.machine(),
        "packages": {name: importlib.metadata.version(name) for name in
                     ("pypdfium2", "Pillow", "opencv-python-headless", "numpy", "jsonschema")},
        "installed_record_verifier": identity(verifier),
        "installed_record_verification": identity(output / "installed-runtime-verification.stdout.json"),
        "installed_record_verification_exit_code": installed["returncode"],
        "tesseract": {"executable": executable,
            "tessdata_directory": "/usr/share/tesseract-ocr/5/tessdata",
            "artifacts": artifacts, "version_probe": version, "system_package_probe": packages,
            "dynamic_library_probe": libraries,
            "configuration": "--oem 1 --psm 6 -l eng",
            "preprocessing": "thermal-local-mean-1.0",
            "traineddata_identity_basis": "Exact installed eng.traineddata bytes and SHA256.",
            "immutable_upstream_traineddata_git_revision": None,
            "upstream_revision_limitation": "Local copyright names tessdata_fast, but no immutable upstream commit correspondence was established.",
            "rights": "Retained local Tesseract and eng traineddata copyright texts identify Apache-2.0; exact local licence files retained. No source/data-set training membership claim."},
        "licences": licences,
        "source": identity(Path(__file__)),
        "new_installs": 0, "native_extractions": 0, "ocr_recognizer_calls": 0,
        "version_probes_are_recognition_calls": False, "docling_or_vlm_calls": 0,
        "laptop_or_free_runner_qualification": False,
        "limitations": ["Local container runtime only; no named laptop or GitHub Actions hardware test.",
            "System package query failure is retained, not replaced by a guessed Debian package version.",
            "Executable, data, shared library and installed RECORD hashes are local artifact identities; no upstream build reproducibility is claimed."]}
    write(output / "identity.json", (json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode())
    print(json.dumps({"runtime": identity(output / "identity.json"), "ocr_artifacts": len(artifacts),
                      "recognition_calls": 0, "package_probe_exit": packages["returncode"]}))


if __name__ == "__main__":
    main()
