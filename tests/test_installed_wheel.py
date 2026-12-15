"""Validate the canonical schemas from an actual wheel outside the checkout."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = (
    "conductor/schemas/decision-models-0.1.schema.json",
    "conductor/schemas/safety-work.schema.json",
)


def test_installed_wheel_carries_only_the_two_canonical_validation_schemas(tmp_path: Path) -> None:
    uv = shutil.which("uv")
    assert uv is not None, "the existing locked quality environment requires uv"
    distribution = tmp_path / "dist"
    installed = tmp_path / "installed"
    subprocess.run(
        [uv, "build", "--offline", "--wheel", "--out-dir", str(distribution)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    wheels = list(distribution.glob("*.whl"))
    assert len(wheels) == 1
    subprocess.run(
        [
            uv,
            "pip",
            "install",
            "--offline",
            "--no-deps",
            "--target",
            str(installed),
            str(wheels[0]),
        ],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )
    record = tmp_path / "synthetic-case.json"
    shutil.copyfile(ROOT / "tests/fixtures/safety-work/valid-case.json", record)
    probe = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            """import json, sys
from pathlib import Path
installed = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(installed))
from tools import decision_model_contracts as dm, evidence_core as core
for module in (dm, core):
    assert Path(module.__file__).resolve().is_relative_to(installed)
for kind in ("request", "result", "capability"):
    assert dm.schema_for(kind)["$ref"] == f"#/$defs/{kind}"
assert dm.validate_capability({})
assert core.validate_record(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))) == []
assert core.validate_record({})
""",
            str(installed),
            str(record),
        ],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )
    assert probe.returncode == 0, probe.stderr
    with ZipFile(wheels[0]) as wheel:
        assert {name for name in wheel.namelist() if name.startswith("conductor/")} == set(SCHEMAS)
        for name in SCHEMAS:
            assert wheel.read(name) == (ROOT / name).read_bytes()
