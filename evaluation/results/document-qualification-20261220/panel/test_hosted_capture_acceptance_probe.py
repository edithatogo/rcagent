"""Independent capture-disposition acceptance probe; synthetic files, no models.

The child processes only exit with declared unit-test return codes. Complete
looking synthetic producer files deliberately remain after a failed capture.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest

from tools.document_run import run_document_batch
from tools.evidence_core import fingerprint


REPO = Path(__file__).resolve().parents[4]
HERE = REPO / "evaluation/results/document-modalities-docling-20261220"
FIXTURES = REPO / "evaluation/results/document-modalities-20261220/fixtures"
CASES = ("native-prose", "image-only", "mixed-page", "literal-table")


def _write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value) + "\n", encoding="utf-8")


def _identity(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    return {"filename": path.name, "bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _complete_looking_files(work: Path) -> None:
    inferred = work / "outputs/infer-r1-native-prose"
    inferred.mkdir(parents=True)
    raw_path = inferred / "raw-doclang.txt"
    raw_path.write_bytes(b"<doclang><page/></doclang><|end_of_text|>")
    _write(
        inferred / "receipt.json",
        {
            "mode": "infer", "status": "generation_completed", "model_executed": True,
            "input_sha256": sha256((FIXTURES / "native-prose.png").read_bytes()).hexdigest(),
            "model_revision": "54ee27705cf09546fe711a6641a30fc65db52bf9",
            "ended_with_eos": True, "hit_output_budget": False,
            "raw_doclang": _identity(raw_path), "wall_seconds": 12.0,
            "generation_seconds": 9.0, "generated_tokens": 90, "peak_rss_bytes": 123456,
        },
    )
    references = json.loads((FIXTURES / "reference.json").read_bytes())
    content = next(row["reference_text"] for row in references["cases"] if row["id"] == "native-prose")
    historical = REPO / "evaluation/results/granite-docling-500m-20261202/outputs/docling-document.json"
    export = json.loads(historical.read_bytes())
    template = export["texts"][0]
    texts, children = [], []
    for index, line in enumerate(content.split("\n")):
        item = deepcopy(template)
        item.update(self_ref=f"#/texts/{index}", text=line, orig=line)
        item["prov"] = [{"page_no": 1, "charspan": [0, len(line)], "bbox": {
            "l": 10, "t": 10 + index * 60, "r": 500, "b": 40 + index * 60,
            "coord_origin": "TOPLEFT",
        }}]
        texts.append(item)
        children.append({"$ref": f"#/texts/{index}"})
    export["texts"] = texts
    export["body"]["children"] = children
    processed = work / "outputs/post-r1-native-prose"
    _write(processed / "docling-document.json", export)
    _write(processed / "receipt.json", {
        "mode": "post", "status": "upstream_deserialization_completed",
        "input_sha256": sha256(raw_path.read_bytes()).hexdigest(),
        "export": _identity(processed / "docling-document.json"),
    })


def _captured_batches(work: Path, failed_phase: str | None) -> None:
    child = work / "unit-exit.py"
    child.write_text("import sys\nraise SystemExit(int(sys.argv[1]))\n", encoding="utf-8")
    (work / "capture").mkdir(mode=0o700)
    executable = Path(sys.executable).resolve()
    for phase in ("infer", "post"):
        attempts = [
            {
                "id": f"{phase}-r{repeat}-{case}",
                "argv": [str(executable), str(child), "7" if phase == failed_phase and repeat == 1 and case == "native-prose" else "0"],
                "environment": {"PATH": "/usr/bin:/bin"},
                "timeout_seconds": 2, "output_limit_bytes": 1024,
            }
            for repeat in (1, 2) for case in CASES
        ]
        plan = {
            "schema_version": "document-run-plan-1.0",
            "privacy_mode": "generated-synthetic-only",
            "run_id": "document-modalities-docling-20261220-" + phase,
            "artifacts": [
                {"id": name, "path": str(path), "bytes": path.stat().st_size,
                 "sha256": sha256(path.read_bytes()).hexdigest()}
                for name, path in (("unit-child", child), ("python", executable))
            ],
            "attempts": attempts,
        }
        pin = fingerprint(plan)
        _write(work / "plans" / (phase + "-plan.json"), plan)
        _write(work / "plans" / (phase + "-plan-identity.json"), {"fingerprint": pin})
        result = run_document_batch(plan, expected_plan_fingerprint=pin, output_root=work / "capture")
        _write(work / "plans" / (phase + "-inspection.json"), {"inspection": result})
        target = next(row for row in result["attempts"] if row["attempt_id"] == phase + "-r1-native-prose")
        assert target["execution_observed"] is True
        assert target["disposition"] == ("failed" if phase == failed_phase else "captured")


@pytest.mark.parametrize("failed_phase", [None, "infer", "post"])
def test_complete_looking_files_require_both_successful_captures(tmp_path: Path, failed_phase: str | None) -> None:
    spec = importlib.util.spec_from_file_location("hosted_capture_acceptance_subject", HERE / "hosted.py")
    assert spec is not None and spec.loader is not None
    subject = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(subject)
    _complete_looking_files(tmp_path)
    _captured_batches(tmp_path, failed_phase)
    result = subject.score_slot(REPO, tmp_path, "native-prose", 1)
    if failed_phase is None:
        assert result["status"] == "completed"
        assert result["comparison"]["features"]["date"]["lost"] == 0
    else:
        assert result["status"] != "completed", f"{failed_phase} failed capture was credited as completed"
        assert result["comparison"]["features"]["date"]["lost"] == 4
