"""No-network regressions for the optional fixed public model experiment."""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from collections.abc import Callable
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import ModuleType
from typing import Protocol, cast

import pytest
import yaml

from tools import document_run
from tools.document_run import Attempt, AttemptDisposition
from tools.json_shapes import JsonObject, is_array, require_object

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CASES = ("native-prose", "image-only", "mixed-page", "literal-table")


class Harness(Protocol):
    REPO: Path

    def setup_commands(
        self, work: Path, python: str, uv: str
    ) -> list[tuple[str, list[str], int]]: ...
    def check_frozen(self, repo: Path) -> None: ...
    def make_attempts(
        self, repo: Path, work: Path, mode: str
    ) -> tuple[list[Attempt], list[JsonObject]]: ...
    def score_slot(self, repo: Path, work: Path, case_id: str, repeat: int) -> JsonObject: ...
    def check_runtime(self, observed: object, expected: object) -> None: ...
    def setup(self, work: Path) -> None: ...
    def check_model(self, work: Path) -> list[Path]: ...
    def execute_batch(self, work: Path, mode: str, files: list[Path]) -> JsonObject: ...
    def run(self, work: Path) -> None: ...
    def main(self) -> None: ...
    def capture_state(self, work: Path, mode: str, attempt_id: str) -> AttemptDisposition: ...


class FixtureModule(ModuleType):
    run: Callable[[str, list[str], int], JsonObject]
    main: Callable[[], None]


@pytest.fixture
def raw_harness() -> Harness:
    spec = importlib.util.spec_from_file_location("hosted_modality_composition", HERE / "hosted.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return cast("Harness", cast("object", module))


@pytest.fixture
def harness(raw_harness: Harness, monkeypatch: pytest.MonkeyPatch) -> Harness:
    """Unit producer/export controls also mock their successful capture boundary."""

    def captured(_work: Path, _mode: str, attempt_id: str) -> AttemptDisposition:
        return {
            "attempt_id": attempt_id,
            "disposition": "captured",
            "execution_observed": True,
            "result_sha256": "sha256:" + "0" * 64,
        }

    monkeypatch.setattr(raw_harness, "capture_state", captured)
    return raw_harness


def obj(value: object) -> JsonObject:
    return require_object(value, context="test receipt")


def read(path: Path) -> JsonObject:
    value: object = json.loads(path.read_bytes())
    return obj(value)


def write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def raw_output(work: Path, case: str, repeat: int, raw: bytes, *, ended: bool = True) -> Path:
    directory = work / "outputs" / f"infer-r{repeat}-{case}"
    directory.mkdir(parents=True)
    target = directory / "raw-doclang.txt"
    target.write_bytes(raw)
    png = REPO / "evaluation/results/document-modalities-20261220/fixtures" / f"{case}.png"
    write(
        directory / "receipt.json",
        {
            "mode": "infer",
            "status": "generation_completed",
            "model_executed": True,
            "input_sha256": sha256(png.read_bytes()).hexdigest(),
            "model_revision": "54ee27705cf09546fe711a6641a30fc65db52bf9",
            "ended_with_eos": ended,
            "hit_output_budget": not ended,
            "raw_doclang": {
                "filename": target.name,
                "bytes": len(raw),
                "sha256": sha256(raw).hexdigest(),
            },
            "wall_seconds": 12.0,
            "generation_seconds": 9.0,
            "generated_tokens": 90,
            "peak_rss_bytes": 123456,
        },
    )
    return directory


def test_setup_never_resolves_or_changes_existing_budgets(harness: Harness, tmp_path: Path) -> None:
    stages = harness.setup_commands(tmp_path, "/usr/bin/python3.12", "/usr/bin/uv")
    assert [name for name, _, _ in stages] == [
        "venv",
        "install",
        "freeze",
        "post-venv",
        "post-install",
        "post-freeze",
    ]
    assert [timeout for _, _, timeout in stages] == [30, 420, 30, 30, 420, 30]
    assert all("compile" not in argv for _, argv, _ in stages)
    installs = [argv for name, argv, _ in stages if name in ("install", "post-install")]
    assert all("--require-hashes" in argv for argv in installs)
    assert all("--no-cache" in argv for argv in installs)
    assert installs[0][-1] == "requirements.lock"
    assert installs[1][-1] == "requirements-post.lock"


def test_exact_frozen_sources_and_fixtures_are_accepted(harness: Harness) -> None:
    harness.check_frozen(REPO)


@pytest.mark.parametrize(
    "changed",
    [
        "evaluation/results/document-modalities-20261220/fixtures/literal-table.png",
        "evaluation/results/granite-docling-500m-20261202/requirements.lock",
        "tools/doclang_projection.py",
    ],
)
def test_frozen_byte_drift_is_rejected(harness: Harness, tmp_path: Path, changed: str) -> None:
    pins = read(HERE / "protocol.json")["pins"]
    assert is_array(pins)
    for row in pins:
        name = obj(row)["path"]
        assert isinstance(name, str)
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / name, target)
    path = tmp_path / changed
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="frozen input changed"):
        harness.check_frozen(tmp_path)


def test_eight_inference_slots_bind_exact_pngs_and_no_reference_arguments(
    harness: Harness, tmp_path: Path
) -> None:
    attempts, slots = harness.make_attempts(REPO, tmp_path, "infer")
    assert len(attempts) == len(slots) == 8
    assert [row["id"] for row in attempts] == [
        f"infer-r{repeat}-{case}" for repeat in (1, 2) for case in CASES
    ]
    assert len({row["argv"][row["argv"].index("--input-sha256") + 1] for row in attempts}) == 2
    for row in attempts:
        assert row["timeout_seconds"] == 120
        assert row["output_limit_bytes"] == 262144
        assert row["environment"]["HF_HUB_OFFLINE"] == "1"
        assert row["environment"]["OMP_NUM_THREADS"] == "4"
        assert "reference.json" not in " ".join(row["argv"])
        assert "-S" in row["argv"]
        source = Path(row["argv"][row["argv"].index("--input") + 1])
        assert source.suffix == ".png"
        assert (
            sha256(source.read_bytes()).hexdigest()
            == row["argv"][row["argv"].index("--input-sha256") + 1]
        )


def test_missing_post_inputs_keep_all_eight_unattempted_slots(
    harness: Harness, tmp_path: Path
) -> None:
    attempts, slots = harness.make_attempts(REPO, tmp_path, "post")
    assert attempts == []
    assert len(slots) == 8
    assert all(row["status"] == "not_invoked" for row in slots)
    assert all(row["remains_in_denominator"] is True for row in slots)


def test_truncated_raw_is_bound_to_one_strict_post_attempt(
    harness: Harness, tmp_path: Path
) -> None:
    raw_output(tmp_path, "native-prose", 1, b"<doclang><page>", ended=False)
    attempts, slots = harness.make_attempts(REPO, tmp_path, "post")
    assert len(slots) == 8
    assert len(attempts) == 1
    assert attempts[0]["id"] == "post-r1-native-prose"
    assert attempts[0]["timeout_seconds"] == 30
    assert sum(row["status"] == "not_invoked" for row in slots) == 7


def test_tampered_raw_is_not_admitted_to_post(harness: Harness, tmp_path: Path) -> None:
    directory = raw_output(tmp_path, "native-prose", 1, b"<doclang/>")
    (directory / "raw-doclang.txt").write_bytes(b"changed")
    attempts, slots = harness.make_attempts(REPO, tmp_path, "post")
    assert attempts == []
    assert slots[0]["reason"] == "raw_output_identity_mismatch"


def test_missing_output_keeps_nonzero_d1_and_d2_denominators(
    harness: Harness, tmp_path: Path
) -> None:
    scored = harness.score_slot(REPO, tmp_path, "native-prose", 1)
    assert scored["status"] == "missing"
    comparison = obj(scored["comparison"])
    features = obj(comparison["features"])
    assert obj(features["date"])["reference"] == 4
    assert obj(features["quantity_value"])["lost"] == 2
    assert obj(features["polarity"])["lost"] == 3
    assert obj(features["attribution"])["lost"] == 4
    assert obj(comparison["chronology"])["reference_pairs"] == 1
    assert obj(comparison["chronology"])["lost_pairs"] == 1


def test_truncation_is_not_scored_as_completed_text(harness: Harness, tmp_path: Path) -> None:
    raw_output(tmp_path, "native-prose", 1, b"<doclang><page>", ended=False)
    scored = harness.score_slot(REPO, tmp_path, "native-prose", 1)
    assert scored["status"] == "truncated"
    assert obj(scored["comparison"])["downstream_status"] == "not_attempted"


def test_runtime_uses_exact_distribution_versions(harness: Harness) -> None:
    expected = {
        "python": "3.12.16",
        "distributions": [{"name": "example", "version": "1.0", "verified_record_hashed_files": 1}],
    }
    harness.check_runtime(expected, expected)
    changed = {
        "python": "3.12.16",
        "distributions": [{"name": "example", "version": "1.1", "verified_record_hashed_files": 1}],
    }
    with pytest.raises(ValueError, match="runtime distribution identities changed"):
        harness.check_runtime(changed, expected)


def completed_output(work: Path, case: str, repeat: int, *, prose: str | None = None) -> Path:
    inferred = raw_output(work, case, repeat, b"<doclang><page/></doclang><|end_of_text|>")
    reference_rows = read(
        REPO / "evaluation/results/document-modalities-20261220/fixtures/reference.json"
    )["cases"]
    assert is_array(reference_rows)
    reference = next(obj(row) for row in reference_rows if obj(row)["id"] == case)
    content = reference["reference_text"] if prose is None else prose
    assert isinstance(content, str)
    export = read(
        REPO / "evaluation/results/granite-docling-500m-20261202/outputs/docling-document.json"
    )
    old_texts = export["texts"]
    assert is_array(old_texts)
    template = obj(old_texts[0])
    texts: list[JsonObject] = []
    children: list[JsonObject] = []
    for index, line in enumerate(content.split("\n")):
        item = deepcopy(template)
        item.update(self_ref=f"#/texts/{index}", text=line, orig=line)
        item["prov"] = [
            {
                "page_no": 1,
                "charspan": [0, len(line)],
                "bbox": {
                    "l": 10,
                    "t": 10 + index * 60,
                    "r": 500,
                    "b": 40 + index * 60,
                    "coord_origin": "TOPLEFT",
                },
            }
        ]
        texts.append(item)
        children.append({"$ref": f"#/texts/{index}"})
    export["texts"] = texts
    obj(export["body"])["children"] = children
    target = work / "outputs" / f"post-r{repeat}-{case}"
    target.mkdir(parents=True)
    raw = (json.dumps(export, ensure_ascii=False) + "\n").encode("utf-8")
    (target / "docling-document.json").write_bytes(raw)
    write(
        target / "receipt.json",
        {
            "mode": "post",
            "status": "upstream_deserialization_completed",
            "input_sha256": sha256((inferred / "raw-doclang.txt").read_bytes()).hexdigest(),
            "export": {
                "filename": "docling-document.json",
                "bytes": len(raw),
                "sha256": sha256(raw).hexdigest(),
            },
        },
    )
    return target


def test_completed_projection_preserves_literal_bytes_and_separate_metrics(
    harness: Harness, tmp_path: Path
) -> None:
    completed_output(tmp_path, "native-prose", 1)
    scored = harness.score_slot(REPO, tmp_path, "native-prose", 1)
    assert scored["status"] == "completed"
    assert obj(obj(scored["comparison"])["text_fidelity"])["exact"] is True
    assert obj(obj(scored["comparison"])["chronology"])["retained_pairs"] == 1
    assert scored["character_edit_distance"] == 0
    assert obj(scored["generation"])["tokens_per_second"] == 10
    assert obj(scored["inference_receipt"])["wall_seconds"] == 12
    assert obj(scored["profile"])["schema_version"] == "doclang-projection-profile-1.1"
    assert obj(scored["projection"])["prequantised_geometry_recovered"] is False


@pytest.mark.parametrize(
    ("fault", "status"),
    [
        ("wrong_inference_input", "failed"),
        ("wrong_post_input", "failed"),
        ("post_rejected", "unsupported"),
        ("changed_export", "failed"),
        ("unsupported_export", "unsupported"),
        ("missing_post", "missing"),
    ],
)
def test_unsuccessful_output_never_recovers_reference_fields(
    harness: Harness, tmp_path: Path, fault: str, status: str
) -> None:
    post = completed_output(tmp_path, "native-prose", 1)
    inferred = post.parent / "infer-r1-native-prose"
    if fault == "wrong_inference_input":
        receipt = read(inferred / "receipt.json")
        receipt["input_sha256"] = "0" * 64
        write(inferred / "receipt.json", receipt)
    elif fault == "wrong_post_input":
        receipt = read(post / "receipt.json")
        receipt["input_sha256"] = "0" * 64
        write(post / "receipt.json", receipt)
    elif fault == "post_rejected":
        receipt = read(post / "receipt.json")
        receipt["status"] = "failed"
        write(post / "receipt.json", receipt)
    elif fault == "changed_export":
        (post / "docling-document.json").write_bytes(b"changed")
    elif fault == "unsupported_export":
        export = read(post / "docling-document.json")
        export["version"] = "future"
        raw = json.dumps(export).encode()
        (post / "docling-document.json").write_bytes(raw)
        receipt = read(post / "receipt.json")
        obj(receipt["export"]).update(bytes=len(raw), sha256=sha256(raw).hexdigest())
        write(post / "receipt.json", receipt)
    else:
        (post / "receipt.json").unlink()
    scored = harness.score_slot(REPO, tmp_path, "native-prose", 1)
    assert scored["status"] == status
    assert obj(obj(obj(scored["comparison"])["features"])["date"])["lost"] == 4


def test_setup_failure_retains_all_uninvoked_slots(
    harness: Harness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    target = tmp_path / "optional-work"
    with pytest.raises(ValueError, match="only the fixed first public hosted attempt"):
        harness.setup(target)
    receipt = read(target / "receipts/setup.json")
    assert receipt["status"] == "failed"
    assert receipt["model_calls"] == 0
    assert receipt["planned_inference_slots"] == 8
    assert receipt["planned_strict_post_slots"] == 8
    assert (target / "capture").is_dir()
    with pytest.raises(FileExistsError):
        harness.setup(target)


@pytest.mark.parametrize("failure", [False, True])
def test_setup_calls_only_retained_bounded_stages_and_keeps_failure(
    harness: Harness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: bool
) -> None:
    for key, value in {
        "GITHUB_ACTIONS": "true",
        "GITHUB_REPOSITORY": "edithatogo/rcagent",
        "GITHUB_HEAD_REF": "codex/document-evidence-qualification-20261220",
        "GITHUB_RUN_ATTEMPT": "1",
    }.items():
        monkeypatch.setenv(key, value)
    target = tmp_path / "optional-work"
    calls: list[str] = []

    def stage(name: str, _command: list[str], _timeout: int) -> JsonObject:
        calls.append(name)
        if failure and name == "install":
            raise RuntimeError("test fixed setup failure")
        if name.endswith("runtime-inventory"):
            shutil.copyfile(
                REPO
                / "evaluation/results/document-timeline-pilot-20261213/setup"
                / (name + ".json"),
                target / "logs" / (name + ".log"),
            )
        return {"stage": name, "exit_code": 0}

    def download() -> None:
        calls.append("download-model")

    def fixture_module(path: Path) -> ModuleType:
        module = FixtureModule("unit_fixture_only")
        module.run = stage
        module.main = download
        assert path.name in ("setup_env.py", "download_model.py")
        return module

    monkeypatch.setattr(harness, "load", fixture_module)

    def no_model_check(_work: Path) -> list[Path]:
        return []

    monkeypatch.setattr(harness, "check_model", no_model_check)
    if failure:
        with pytest.raises(RuntimeError, match="test fixed setup failure"):
            harness.setup(target)
        assert calls == ["venv", "install"]
        assert read(target / "receipts/setup.json")["active_stage"] == "install"
    else:
        harness.setup(target)
        assert calls == [
            "venv",
            "install",
            "freeze",
            "post-venv",
            "post-install",
            "post-freeze",
            "runtime-inventory",
            "post-runtime-inventory",
            "download-model",
        ]
        assert read(target / "receipts/setup.json")["status"] == "completed"
        assert (target / "requirements.lock").read_bytes() == (
            REPO / "evaluation/results/granite-docling-500m-20261202/requirements.lock"
        ).read_bytes()


def test_standard_public_workflow_has_explicit_trigger_and_failure_artifacts() -> None:
    workflow = obj(
        yaml.load(
            (REPO / ".github/workflows/document-modalities-docling.yml").read_text(),
            Loader=yaml.BaseLoader,
        )
    )
    assert obj(workflow["on"]) == {"pull_request": {"types": ["labeled"]}}
    assert obj(workflow["permissions"]) == {"contents": "read"}
    job = obj(obj(workflow["jobs"])["qualify"])
    guard = job["if"]
    assert isinstance(guard, str)
    for condition in (
        "github.event.label.name == 'document-modality-cpu-qualification'",
        "github.event.repository.private == false",
        "github.event.pull_request.number == 294",
        "github.event.pull_request.head.repo.full_name == github.repository",
        "github.event.pull_request.head.repo.fork == false",
        "github.run_attempt == '1'",
    ):
        assert condition in guard
    assert job["runs-on"] == "ubuntu-24.04"
    assert "runner.temp" not in json.dumps(job["env"])
    steps = job["steps"]
    assert is_array(steps)
    uploads = [
        obj(step)
        for step in steps
        if str(obj(step).get("uses", "")).startswith("actions/upload-artifact@")
    ]
    assert len(uploads) == 1
    assert uploads[0]["if"] == "always()"
    paths = obj(uploads[0]["with"])["path"]
    assert isinstance(paths, str)
    assert "/model/" not in paths
    assert "/.venv/" not in paths
    assert "/receipts/" in paths


def test_distance_budget_does_not_discard_valid_projection(
    harness: Harness, tmp_path: Path
) -> None:
    prose = "[Patient A] received 5 mg on 2026-12-20. " + "x" * 4096
    completed_output(tmp_path, "native-prose", 1, prose=prose)
    scored = harness.score_slot(REPO, tmp_path, "native-prose", 1)
    assert scored["status"] == "completed"
    assert scored["character_edit_distance"] is None
    assert scored["character_edit_distance_reason"] == "existing_metric_4096_character_budget"
    assert obj(scored["comparison"])["downstream_status"] == "parsed"


def test_model_identity_verifies_every_file_without_model_loading(
    harness: Harness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository, work = tmp_path / "fixture-repository", tmp_path / "work"
    paths: list[Path] = []
    entries: list[JsonObject] = []
    for index in range(7):
        path = work / "model" / f"unit-file-{index}"
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = f"unit witness {index}".encode()
        path.write_bytes(raw)
        paths.append(path)
        entries.append(
            {"filename": path.name, "bytes": len(raw), "sha256": sha256(raw).hexdigest()}
        )
    receipt = {
        "failure": None,
        "revision": "54ee27705cf09546fe711a6641a30fc65db52bf9",
        "files": entries,
    }
    write(
        repository / "evaluation/results/document-timeline-pilot-20261213/setup/artifacts.json",
        receipt,
    )
    write(work / "receipts/artifacts.json", receipt)
    monkeypatch.setattr(harness, "REPO", repository)
    assert harness.check_model(work) == paths
    paths[3].write_bytes(b"changed")
    with pytest.raises(ValueError, match="pinned model bytes changed"):
        harness.check_model(work)
    receipt["revision"] = "0" * 40
    write(work / "receipts/artifacts.json", receipt)
    with pytest.raises(ValueError, match="pinned model acquisition changed"):
        harness.check_model(work)


def test_existing_runner_executes_only_the_unit_process_grid_once(
    raw_harness: Harness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    harness = raw_harness
    for name in ("plans", "capture"):
        (tmp_path / name).mkdir(mode=0o700)
    script = tmp_path / "unit-child.py"
    script.write_text("print('unit process only; no model')\n", encoding="utf-8")
    executable = Path(sys.executable).resolve()
    attempts: list[Attempt] = [
        {
            "id": f"unit-{index}",
            "argv": [str(executable), str(script)],
            "environment": {"PATH": "/usr/bin:/bin"},
            "timeout_seconds": 1,
            "output_limit_bytes": 1024,
        }
        for index in range(8)
    ]

    def unit_attempts(
        _repo: Path, _work: Path, _mode: str
    ) -> tuple[list[Attempt], list[JsonObject]]:
        return attempts, [{"id": row["id"], "status": "planned"} for row in attempts]

    monkeypatch.setattr(harness, "make_attempts", unit_attempts)
    result = harness.execute_batch(tmp_path, "infer", [script])
    assert result["invoked_commands"] == 8
    assert obj(result["inspection"])["all_results_retained"] is True
    records = list((tmp_path / "capture").glob("*/*.result.json"))
    assert len(records) == 8
    assert all(read(path)["disposition"] == "captured" for path in records)
    assert harness.capture_state(tmp_path, "infer", "unit-0")["disposition"] == "captured"
    with pytest.raises(ValueError, match="capture plan omitted the fixed attempt"):
        harness.capture_state(tmp_path, "infer", "absent-attempt")
    write(tmp_path / "plans/infer-plan-identity.json", {"fingerprint": "sha256:" + "0" * 64})
    with pytest.raises(ValueError, match="invalid synthetic document run plan"):
        harness.capture_state(tmp_path, "infer", "unit-0")
    with pytest.raises(FileExistsError):
        harness.execute_batch(tmp_path, "infer", [script])


def test_empty_post_batch_retains_slots_without_invoking_a_child(
    harness: Harness, tmp_path: Path
) -> None:
    (tmp_path / "plans").mkdir()
    result = harness.execute_batch(tmp_path, "post", [])
    assert result["invoked_commands"] == 0
    slots: object = json.loads((tmp_path / "plans/post-slots.json").read_bytes())
    assert is_array(slots)
    assert len(slots) == 8


def test_run_scores_all_eight_slots_after_mixed_unit_outcomes(
    harness: Harness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("receipts", "plans", "scored"):
        (tmp_path / name).mkdir()
    write(tmp_path / "receipts/setup.json", {"status": "completed"})
    phases: list[str] = []

    def unit_batch(_work: Path, mode: str, _files: list[Path]) -> JsonObject:
        phases.append(mode)
        if mode == "infer":
            completed_output(tmp_path, "native-prose", 1)
        return {"unit_fixture_only": True, "mode": mode}

    def no_model_check(_work: Path) -> list[Path]:
        return []

    monkeypatch.setattr(harness, "execute_batch", unit_batch)
    monkeypatch.setattr(harness, "check_model", no_model_check)
    harness.run(tmp_path)
    assert phases == ["infer", "post"]
    summary = read(tmp_path / "scored/summary.json")
    assert summary["scored_slots"] == 8
    assert summary["statuses"] == {"completed": 1, "missing": 7}
    assert summary["clinical_qualification"] is False
    assert summary["same_host_comparison_to_native_OCR"] is False
    assert (tmp_path / "scored/r1-native-prose.derived.txt").is_file()


@pytest.mark.parametrize("phase", ["setup", "run"])
def test_cli_only_selects_the_requested_phase(
    harness: Harness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, phase: str
) -> None:
    calls: list[tuple[str, Path]] = []

    def fixture_setup(path: Path) -> None:
        calls.append(("setup", path))

    def fixture_run(path: Path) -> None:
        calls.append(("run", path))

    monkeypatch.setattr(harness, "setup", fixture_setup)
    monkeypatch.setattr(harness, "run", fixture_run)
    monkeypatch.setattr(sys, "argv", ["hosted.py", phase, "--work", str(tmp_path)])
    harness.main()
    assert calls == [(phase, tmp_path.resolve())]


@pytest.mark.parametrize("fault", ["no_records", "nonarray_distributions", "nontext_name"])
def test_incomplete_runtime_evidence_is_rejected(harness: Harness, fault: str) -> None:
    expected: JsonObject = {
        "python": "3.12.16",
        "distributions": [{"name": "example", "version": "1.0", "verified_record_hashed_files": 1}],
    }
    observed = deepcopy(expected)
    entries = observed["distributions"]
    assert is_array(entries)
    if fault == "no_records":
        obj(entries[0])["verified_record_hashed_files"] = 0
        message = "runtime RECORD evidence missing"
    elif fault == "nonarray_distributions":
        observed["distributions"] = "unavailable"
        message = "expected receipt rows"
    else:
        obj(entries[0])["name"] = None
        message = "expected receipt text"
    with pytest.raises(ValueError, match=message):
        harness.check_runtime(observed, expected)


def test_frozen_protocol_substitution_is_rejected(
    harness: Harness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "protocol.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(harness, "HERE", tmp_path)
    with pytest.raises(ValueError, match="frozen protocol changed"):
        harness.check_frozen(REPO)


def test_an_unplanned_producer_mode_is_rejected(harness: Harness, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unsupported experiment phase"):
        harness.make_attempts(REPO, tmp_path, "native")


@pytest.mark.parametrize("fault", ["empty", "wrong_input"])
def test_nonusable_raw_outputs_keep_uninvoked_post_slots(
    harness: Harness, tmp_path: Path, fault: str
) -> None:
    directory = raw_output(tmp_path, "native-prose", 1, b"" if fault == "empty" else b"<doclang/>")
    if fault == "wrong_input":
        receipt = read(directory / "receipt.json")
        receipt["input_sha256"] = "0" * 64
        write(directory / "receipt.json", receipt)
    attempts, slots = harness.make_attempts(REPO, tmp_path, "post")
    assert attempts == []
    assert len(slots) == 8
    assert slots[0]["reason"] == "raw_output_identity_mismatch"


def test_malformed_inference_receipt_is_failed_evidence(harness: Harness, tmp_path: Path) -> None:
    target = tmp_path / "outputs/infer-r1-native-prose"
    target.mkdir(parents=True)
    (target / "receipt.json").write_bytes(b"[")
    row = harness.score_slot(REPO, tmp_path, "native-prose", 1)
    assert row["status"] == "failed"
    assert obj(obj(obj(row["comparison"])["features"])["date"])["lost"] == 4


def test_incomplete_setup_cannot_start_inference(harness: Harness, tmp_path: Path) -> None:
    write(tmp_path / "receipts/setup.json", {"status": "failed"})
    with pytest.raises(ValueError, match="hosted setup did not complete"):
        harness.run(tmp_path)
    assert not (tmp_path / "receipts/execution-started.json").exists()


def test_a_preinvocation_stop_is_not_counted_as_eight_commands(
    raw_harness: Harness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    harness = raw_harness
    for name in ("plans", "capture"):
        (tmp_path / name).mkdir(mode=0o700)
    script = tmp_path / "unit-child.py"
    script.write_text("print('must not run')\n", encoding="utf-8")
    executable = Path(sys.executable).resolve()
    attempts: list[Attempt] = [
        {
            "id": f"unit-{index}",
            "argv": [str(executable), str(script)],
            "environment": {"PATH": "/usr/bin:/bin"},
            "timeout_seconds": 1,
            "output_limit_bytes": 1024,
        }
        for index in range(8)
    ]

    def unit_attempts(
        _repo: Path, _work: Path, _mode: str
    ) -> tuple[list[Attempt], list[JsonObject]]:
        return attempts, [{"id": row["id"], "status": "planned"} for row in attempts]

    original_run = document_run.run_document_batch

    def change_before_verification(
        plan: object, *, expected_plan_fingerprint: object, output_root: Path
    ) -> document_run.RunInspection:
        script.write_text("print('changed')\n", encoding="utf-8")
        return original_run(
            plan, expected_plan_fingerprint=expected_plan_fingerprint, output_root=output_root
        )

    monkeypatch.setattr(harness, "make_attempts", unit_attempts)
    monkeypatch.setattr(document_run, "run_document_batch", change_before_verification)
    result = harness.execute_batch(tmp_path, "infer", [script])
    assert result["invoked_commands"] == 0
    assert result["prepared_commands"] == 8
    assert result["not_invoked_commands"] == 8
    assert result["execution_unknown_commands"] == 0
    assert harness.capture_state(tmp_path, "infer", "unit-0")["disposition"] == "not_invoked"


@pytest.mark.parametrize("phase", ["infer", "post"])
@pytest.mark.parametrize(
    "disposition", ["failed", "timed_out", "output_limited", "outcome_unknown", "not_invoked"]
)
def test_partial_files_from_unsuccessful_capture_are_not_completed(
    harness: Harness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, phase: str, disposition: str
) -> None:
    post = completed_output(tmp_path, "native-prose", 1)

    def observed(_work: Path, mode: str, attempt_id: str) -> AttemptDisposition:
        state = disposition if mode == phase else "captured"
        execution = None if state == "outcome_unknown" else state != "not_invoked"
        return {
            "attempt_id": attempt_id,
            "disposition": state,
            "execution_observed": execution,
            "result_sha256": None,
        }

    monkeypatch.setattr(harness, "capture_state", observed)
    result = harness.score_slot(REPO, tmp_path, "native-prose", 1)
    assert result["status"] == "failed"
    assert obj(obj(obj(result["comparison"])["features"])["date"])["lost"] == 4
    assert obj(obj(result["comparison"])["chronology"])["lost_pairs"] == 1
    assert (post / "docling-document.json").is_file()
    assert (post.parent / "infer-r1-native-prose/raw-doclang.txt").is_file()


def test_complete_files_without_capture_identity_are_unavailable(
    raw_harness: Harness, tmp_path: Path
) -> None:
    completed_output(tmp_path, "native-prose", 1)
    result = raw_harness.score_slot(REPO, tmp_path, "native-prose", 1)
    assert result["status"] == "missing"
    assert obj(obj(obj(result["comparison"])["features"])["date"])["lost"] == 4
