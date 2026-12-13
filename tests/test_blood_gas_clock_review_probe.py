"""Controlled physical bundles only; no retained-study execution or OCR."""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

import pytest

from adapters.blood_gas_evidence import imaging
from adapters.blood_gas_evidence.adapter import build_receipt
from adapters.blood_gas_evidence.clock_review import ClockReviewReceipt, verify_clock_review
from adapters.blood_gas_evidence.contracts import Context, strict_json_loads
from tests.fixtures.synthetic_blood_gas import corrupt_ph
from tests.test_blood_gas_bundle import create_bundle
from tools import blood_gas_clock_review_probe as probe
from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, is_array, require_object


def _object(value: object) -> JsonObject:
    return require_object(value, context="controlled clock-study fixture")


def _rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [_object(row) for row in value]


def _read(path: Path) -> JsonObject:
    return _object(strict_json_loads(path.read_bytes()))


def _write(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _seal(value: JsonObject) -> None:
    body = {key: entry for key, entry in value.items() if key != "receipt_sha256"}
    value["receipt_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()


def _projection() -> JsonObject:
    # Literal clock expectation for the bundle's authored canonical timestamp and
    # identical second-precision note; never invoke the review implementation.
    return {
        "proposal_status": "unchanged",
        "candidate_timestamp": "2026-01-15T09:00:00+10:00",
        "comparison_basis": "original_receipt",
        "analyzer_status": "resolved",
        "analyzer_reason": None,
        "windows": [
            {
                "utc_start": "2026-01-14T23:00:00Z",
                "utc_end": "2026-01-14T23:00:00Z",
                "precision": "second",
            }
        ],
        "comparison_status": "within_threshold",
        "delta": [0.0, 0.0],
        "timeline_status": "candidate_bound",
        "timeline_windows": [
            {
                "utc_start": "2026-01-14T23:00:00Z",
                "utc_end": "2026-01-14T23:00:00Z",
                "precision": "second",
            }
        ],
    }


@dataclass(frozen=True)
class ControlledStudy:
    root: Path
    manifest: Path
    controls: Path
    original_manifest: Path
    original_report: Path
    source: Path
    evidence: Path
    results: dict[str, Path]
    parents: dict[str, Path]

    def reference(self, path: Path) -> JsonObject:
        return {"path": "../" + path.relative_to(self.root).as_posix(), "sha256": _digest(path)}


@pytest.fixture(autouse=True)
def _forbid_ocr(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> NoReturn:
        raise AssertionError("controlled clock studies must not execute OCR")

    monkeypatch.setattr(imaging, "run_ocr_process", forbidden)


@pytest.fixture
def study(tmp_path: Path) -> ControlledStudy:
    root = tmp_path / "inputs"
    root.mkdir()
    physical = root / "physical"
    physical.mkdir()
    bundle = create_bundle(physical)
    parent_values = {
        "native": bundle.receipt,
        "injected": build_receipt(
            corrupt_ph(bundle.extraction), Context.from_dict(bundle.receipt["context"])
        ),
    }
    original_directory = root / "original"
    original_directory.mkdir()
    manifest_directory = root / "study"
    manifest_directory.mkdir()
    fixture = ControlledStudy(
        root=root,
        manifest=manifest_directory / "manifest.json",
        controls=root / "controls.json",
        original_manifest=root / "original-manifest.json",
        original_report=root / "original-report.json",
        source=bundle.source,
        evidence=bundle.directory,
        results={
            name: original_directory / f"{name}-result.json"
            for name in ("native", "injected", "unavailable")
        },
        parents={name: original_directory / f"{name}-parent.json" for name in parent_values},
    )
    (root / "uv.lock").write_bytes(b"controlled locked dependency identity; no installation\n")
    _write(
        fixture.controls,
        {
            "schema_version": "blood-gas-clock-controls-1.0",
            "data_class": "generated_synthetic_only",
            "qualification": "post_observation_development",
            "default_context": bundle.receipt["context"],
            "cases": [
                {
                    "case_id": "controlled-canonical-clock",
                    "description": "Authored unit control, not OCR accuracy evidence",
                    "timestamp_lines": ["Timestamp: 2026-01-15T09:00:00+10:00"],
                    "timestamp_score": 98.0,
                    "context_overrides": {},
                    "expected": _projection(),
                }
            ],
        },
    )
    authored: list[JsonObject] = []
    originals: list[JsonObject] = []
    declared: list[JsonObject] = []
    for name in ("native", "injected", "unavailable"):
        mode = "injected_ph_digit_corruption" if name == "injected" else "native_ocr"
        parent = parent_values.get(name)
        if parent is not None:
            _write(fixture.parents[name], parent)
        authored.append(
            {
                "case_id": name,
                "mode": mode,
                "source_sha256": bundle.extraction.source_sha256,
                "context": bundle.receipt["context"],
            }
        )
        result: JsonObject = {
            "case_id": name,
            "mode": mode,
            "state": "execution_error" if parent is None else "completed",
            "source_path": "physical/source.png",
            "source_sha256": bundle.extraction.source_sha256,
            "receipt_path": None if parent is None else f"original/{name}-parent.json",
        }
        if parent is None:
            result["error"] = {"type": "ValueError", "message": "controlled original failure"}
        else:
            result["receipt_sha256"] = parent["receipt_sha256"]
        _write(fixture.results[name], result)
        originals.append(result)
        declared.append(
            {
                "case_id": name,
                "cohort": "injected_fault" if name == "injected" else "native_ocr",
                "parent_receipt": None
                if parent is None
                else fixture.reference(fixture.parents[name]),
                "source": fixture.reference(bundle.source),
                "evidence_directory": "../physical/evidence",
                "original_case_result": fixture.reference(fixture.results[name]),
                "expected": None if parent is None else _projection(),
                "expected_unavailable_reason": "original_ocr_failed_no_parent_receipt"
                if parent is None
                else None,
            }
        )
    _write(
        fixture.original_manifest,
        {"data_class": "generated_synthetic_only", "cases": authored},
    )
    original_report: JsonObject = {
        "data_class": "generated_synthetic_only",
        "qualification": "controlled_fixture_no_ocr_execution",
        "manifest_sha256": _digest(fixture.original_manifest),
        "cases": originals,
    }
    _seal(original_report)
    _write(fixture.original_report, original_report)
    _write(
        fixture.manifest,
        {
            "schema_version": "blood-gas-clock-study-1.0",
            "study_id": "controlled-clock-study",
            "profile": "iso-t-ascii-space-1.0",
            "data_class": "generated_synthetic_only",
            "qualification": "post_observation_development_replay",
            "execution_mode": "retained_receipts_no_ocr",
            "base_revision": "a" * 40,
            "controls": fixture.reference(fixture.controls),
            "original_manifest": fixture.reference(fixture.original_manifest),
            "original_report": fixture.reference(fixture.original_report),
            "cases": declared,
        },
    )
    return fixture


def _metrics(report: JsonObject, cohort: str) -> JsonObject:
    return _object(_object(report["metrics"])[cohort])


def _fail_native_verification(monkeypatch: pytest.MonkeyPatch) -> None:
    def controlled(
        value: object,
        *,
        source_path: Path,
        evidence_directory: Path,
        expected_source_sha256: str | None = None,
        expected_parent_receipt_sha256: str | None = None,
    ) -> ClockReviewReceipt:
        parent = _object(_object(value)["blood_gas"])
        if _object(parent["source"])["simulation"] == "none":
            raise ValueError("controlled physical verification failure")
        return verify_clock_review(
            value,
            source_path=source_path,
            evidence_directory=evidence_directory,
            expected_source_sha256=expected_source_sha256,
            expected_parent_receipt_sha256=expected_parent_receipt_sha256,
        )

    monkeypatch.setattr(probe, "verify_clock_review", controlled)


def test_controlled_physical_study_preserves_all_cases_and_separate_cohorts(
    study: ControlledStudy, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "output"
    before = {path: path.read_bytes() for path in study.root.rglob("*") if path.is_file()}
    assert (
        probe.main(
            [str(study.manifest), "--input-root", str(study.root), "--output-dir", str(output)]
        )
        == 0
    )
    report = _read(output / "study.json")
    summary = _object(strict_json_loads(capsys.readouterr().out))
    assert summary["receipt_sha256"] == report["receipt_sha256"]
    assert report["clinical_qualification"] is False
    assert report["interpretation_allowed"] is False
    results = _rows(report["cases"])
    assert [row["case_id"] for row in results] == ["native", "injected", "unavailable"]
    assert [row["status"] for row in results] == ["reviewed", "reviewed", "unavailable"]
    assert [row["physical_verified"] for row in results] == [True, True, False]
    assert all(row["expected_agreement"] is True for row in results)
    assert results[2]["reason"] == "original_ocr_failed_no_parent_receipt"
    assert results[2]["parent_receipt_sha256"] is None
    assert results[2]["review"] is None
    native = _metrics(report, "native_ocr")
    assert native["declared_cases"] == 2
    assert native["reviewed_cases"] == 1
    assert native["unavailable_cases"] == 1
    assert native["failed_cases"] == 0
    assert native["expectations_met"] == 2
    assert native["baseline_candidate_bindings"] == native["review_candidate_bindings"] == 1
    injected = _metrics(report, "injected_fault")
    assert injected["declared_cases"] == injected["reviewed_cases"] == 1
    assert injected["unavailable_cases"] == injected["failed_cases"] == 0
    for name, path in study.results.items():
        assert (output / name / "original-result.json").read_bytes() == path.read_bytes()
    assert not (output / "unavailable/review.json").exists()
    assert {path: path.read_bytes() for path in before} == before
    identities = _rows(report["inputs"])
    assert len(identities) == len({row["path"] for row in identities})
    assert {
        "path": "uv.lock",
        "sha256": _digest(study.root / "uv.lock"),
        "byte_count": (study.root / "uv.lock").stat().st_size,
    } in identities


def test_execution_failure_is_retained_without_dropping_later_cases(
    study: ControlledStudy, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fail_native_verification(monkeypatch)
    output = tmp_path / "output"
    report = probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    results = _rows(report["cases"])
    assert [row["status"] for row in results] == ["error", "reviewed", "unavailable"]
    assert results[0]["error_type"] == "ValueError"
    assert results[0]["reason"] == "review_execution_failed"
    assert results[0]["expected_agreement"] is False
    assert results[0]["physical_verified"] is False
    assert results[0]["review"] is None
    native = _metrics(report, "native_ocr")
    assert native["declared_cases"] == 2
    assert native["failed_cases"] == native["unavailable_cases"] == 1
    assert native["reviewed_cases"] == 0
    assert native["expectations_met"] == 1
    assert _metrics(report, "injected_fault")["reviewed_cases"] == 1
    assert (output / "native/original-result.json").read_bytes() == study.results[
        "native"
    ].read_bytes()
    assert not (output / "native/review.json").exists()


def test_study_digest_is_deterministic_and_runtime_is_separate(
    study: ControlledStudy, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ticks = iter([0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0])
    monkeypatch.setattr(probe.time, "monotonic", lambda: next(ticks))
    first = probe.run_clock_review_study(study.manifest, tmp_path / "one", input_root=study.root)
    second = probe.run_clock_review_study(study.manifest, tmp_path / "two", input_root=study.root)
    assert first == second
    expected_digest = first["receipt_sha256"]
    body = {key: value for key, value in first.items() if key != "receipt_sha256"}
    assert hashlib.sha256(canonical_bytes(body)).hexdigest() == expected_digest
    first_runtime = _read(tmp_path / "one/runtime.json")
    second_runtime = _read(tmp_path / "two/runtime.json")
    assert (
        first_runtime["study_receipt_sha256"]
        == second_runtime["study_receipt_sha256"]
        == expected_digest
    )
    assert first_runtime["case_wall_seconds"] == {
        "native": 1.0,
        "injected": 1.0,
        "unavailable": 1.0,
    }
    assert second_runtime["case_wall_seconds"] == {
        "native": 2.0,
        "injected": 2.0,
        "unavailable": 2.0,
    }
    assert first_runtime["uv_lock_sha256"] == _digest(study.root / "uv.lock")
    assert "tools/blood_gas_clock_review_probe.py" in _object(
        first_runtime["implementation_sha256"]
    )
    assert "case_wall_seconds" not in first
    assert "python_version" not in first


def _rewrite_history(
    study: ControlledStudy,
    *,
    manifest: JsonObject | None = None,
    authored: JsonObject | None = None,
    report: JsonObject | None = None,
) -> None:
    if authored is not None:
        _write(study.original_manifest, authored)
    current_report = _read(study.original_report) if report is None else report
    current_report["manifest_sha256"] = _digest(study.original_manifest)
    _seal(current_report)
    _write(study.original_report, current_report)
    current_manifest = _read(study.manifest) if manifest is None else manifest
    current_manifest["original_manifest"] = study.reference(study.original_manifest)
    current_manifest["original_report"] = study.reference(study.original_report)
    _write(study.manifest, current_manifest)


@pytest.mark.parametrize(
    "changed",
    ["controls", "original_manifest", "original_report", "source", "parent", "case_result", "tsv"],
)
def test_input_byte_mismatch_is_rejected_before_output_creation(
    study: ControlledStudy, tmp_path: Path, changed: str
) -> None:
    targets = {
        "controls": study.controls,
        "original_manifest": study.original_manifest,
        "original_report": study.original_report,
        "source": study.source,
        "parent": study.parents["native"],
        "case_result": study.results["native"],
        "tsv": study.evidence / "ocr.tsv",
    }
    target = targets[changed]
    target.write_bytes(target.read_bytes() + b"\ncontrolled changed bytes\n")
    output = tmp_path / "output"
    message = "sidecar bytes differ" if changed == "tsv" else "SHA-256 differs"
    with pytest.raises(ValueError, match=message):
        probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    assert not output.exists()


def test_report_canonical_digest_is_required_even_when_its_file_hash_is_rebound(
    study: ControlledStudy, tmp_path: Path
) -> None:
    report = _read(study.original_report)
    report["qualification"] = "changed without rehashing the original receipt"
    _write(study.original_report, report)
    manifest = _read(study.manifest)
    manifest["original_report"] = study.reference(study.original_report)
    _write(study.manifest, manifest)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="original report digest differs from its contents"):
        probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    assert not output.exists()


def test_case_result_must_equal_the_original_report_after_hash_rebinding(
    study: ControlledStudy, tmp_path: Path
) -> None:
    result = _read(study.results["native"])
    result["state"] = "execution_error"
    _write(study.results["native"], result)
    manifest = _read(study.manifest)
    _rows(manifest["cases"])[0]["original_case_result"] = study.reference(study.results["native"])
    _write(study.manifest, manifest)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="case result differs from the original report"):
        probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    assert not output.exists()


@pytest.mark.parametrize("changed", ["mode", "source", "context"])
def test_original_authored_case_identity_is_checked_beyond_rebound_file_hashes(
    study: ControlledStudy, tmp_path: Path, changed: str
) -> None:
    authored = _read(study.original_manifest)
    case = _rows(authored["cases"])[0]
    if changed == "mode":
        case["mode"] = "injected_ph_digit_corruption"
        message = "cohort differs from the original execution mode"
    elif changed == "source":
        case["source_sha256"] = "f" * 64
        message = "source differs from the original case result"
    else:
        _object(case["context"])["note_timestamp"] = "2026-01-15T09:01:00+10:00"
        message = "parent differs from the original completed case"
    _rewrite_history(study, authored=authored)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match=message):
        probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    assert not output.exists()


def test_injected_parent_cannot_be_relabelled_as_native_even_with_consistent_history_hashes(
    study: ControlledStudy, tmp_path: Path
) -> None:
    manifest = _read(study.manifest)
    authored = _read(study.original_manifest)
    report = _read(study.original_report)
    declared = _rows(manifest["cases"])[1]
    original = _rows(report["cases"])[1]
    declared["cohort"] = "native_ocr"
    _rows(authored["cases"])[1]["mode"] = "native_ocr"
    original["mode"] = "native_ocr"
    _write(study.results["injected"], original)
    declared["original_case_result"] = study.reference(study.results["injected"])
    _rewrite_history(study, manifest=manifest, authored=authored, report=report)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="cohort differs from the retained simulation declaration"):
        probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    assert not output.exists()


@pytest.mark.parametrize("changed", ["reason", "original_state"])
def test_unavailability_cannot_replace_an_original_completed_or_unexplained_case(
    study: ControlledStudy, tmp_path: Path, changed: str
) -> None:
    manifest = _read(study.manifest)
    declared = _rows(manifest["cases"])[2]
    if changed == "reason":
        declared["expected_unavailable_reason"] = None
        _write(study.manifest, manifest)
    else:
        report = _read(study.original_report)
        original = _rows(report["cases"])[2]
        original["state"] = "completed"
        _write(study.results["unavailable"], original)
        declared["original_case_result"] = study.reference(study.results["unavailable"])
        _rewrite_history(study, manifest=manifest, report=report)
    output = tmp_path / "output"
    with pytest.raises(
        ValueError, match="unavailable case must retain an original execution failure"
    ):
        probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    assert not output.exists()


@pytest.mark.parametrize("changed", ["omitted", "reordered", "duplicated", "reserved"])
def test_original_denominator_order_and_safe_case_identifiers_are_preflight_requirements(
    study: ControlledStudy, tmp_path: Path, changed: str
) -> None:
    manifest = _read(study.manifest)
    cases = _rows(manifest["cases"])
    message = "must preserve every original case in its declared order"
    if changed == "omitted":
        manifest["cases"] = cases[:-1]
    elif changed == "reordered":
        manifest["cases"] = list(reversed(cases))
    elif changed == "duplicated":
        manifest["cases"] = [*cases, deepcopy(cases[0])]
        message = "duplicate case identifiers"
    else:
        cases[0]["case_id"] = "con"
        message = "exact safe non-reserved syntax"
    _write(study.manifest, manifest)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match=message):
        probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    assert not output.exists()


@pytest.mark.parametrize("kind", ["escape", "absolute", "backslash", "drive"])
def test_references_must_be_relative_and_stay_inside_the_declared_input_root(
    study: ControlledStudy, tmp_path: Path, kind: str
) -> None:
    manifest = _read(study.manifest)
    reference = _object(manifest["controls"])
    message = "reference must be a relative path"
    if kind == "escape":
        outside = tmp_path / "outside.json"
        outside.write_bytes(study.controls.read_bytes())
        reference["path"] = "../../outside.json"
        message = "reference escapes the declared input root"
    elif kind == "absolute":
        reference["path"] = study.controls.resolve().as_posix()
    elif kind == "backslash":
        reference["path"] = "..\\controls.json"
    else:
        reference["path"] = "C:/controls.json"
    _write(study.manifest, manifest)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match=message):
        probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    assert not output.exists()


@pytest.mark.parametrize("location", ["input_file", "input_ancestor", "output"])
def test_symlink_indicators_on_inputs_ancestors_or_output_fail_closed(
    study: ControlledStudy, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, location: str
) -> None:
    output = tmp_path / "output"
    targets = {
        "input_file": study.controls,
        "input_ancestor": study.source.parent,
        "output": output,
    }
    target = targets[location]
    original = Path.is_symlink

    def reported_link(path: Path) -> bool:
        # Controlled filesystem indication avoids requiring Windows link
        # privileges; ordinary file reads and path handling remain real.
        return path.resolve() == target or original(path)

    monkeypatch.setattr(Path, "is_symlink", reported_link)
    with pytest.raises(ValueError, match="paths must not contain symlinks"):
        probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    assert not output.exists()


def test_missing_lock_identity_rejects_the_whole_preflight(
    study: ControlledStudy, tmp_path: Path
) -> None:
    (study.root / "uv.lock").unlink()
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="input must be a regular file"):
        probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    assert not output.exists()


@pytest.mark.parametrize("kind", ["file", "directory"])
def test_output_is_exclusive_and_preserves_existing_content(
    study: ControlledStudy, tmp_path: Path, kind: str
) -> None:
    output = tmp_path / "output"
    if kind == "file":
        output.write_bytes(b"preserved output")
        preserved = output
    else:
        output.mkdir()
        preserved = output / "keep.txt"
        preserved.write_bytes(b"preserved output")
    with pytest.raises(ValueError, match="output directory must be a fresh path"):
        probe.run_clock_review_study(study.manifest, output, input_root=study.root)
    assert preserved.read_bytes() == b"preserved output"
    if kind == "directory":
        assert list(output.iterdir()) == [preserved]


def test_cli_rejects_duplicate_manifest_keys_without_creating_output(
    study: ControlledStudy, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw = study.manifest.read_text("utf-8")
    study.manifest.write_text('{"study_id":"duplicate",' + raw[1:], encoding="utf-8")
    output = tmp_path / "output"
    with pytest.raises(SystemExit) as error:
        probe.main(
            [str(study.manifest), "--input-root", str(study.root), "--output-dir", str(output)]
        )
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert "duplicate JSON object key" in captured.err
    assert captured.out == ""
    assert not output.exists()


@pytest.mark.parametrize("failure", ["expectation_mismatch", "execution_failure"])
def test_cli_nonzero_keeps_complete_report_for_mismatch_or_execution_failure(
    study: ControlledStudy,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    failure: str,
) -> None:
    if failure == "expectation_mismatch":
        manifest = _read(study.manifest)
        expected = _object(_rows(manifest["cases"])[0]["expected"])
        expected["timeline_status"] = "withheld"
        expected["timeline_windows"] = []
        _write(study.manifest, manifest)
    else:
        _fail_native_verification(monkeypatch)
    output = tmp_path / "output"
    assert (
        probe.main(
            [str(study.manifest), "--input-root", str(study.root), "--output-dir", str(output)]
        )
        == 1
    )
    report = _read(output / "study.json")
    results = _rows(report["cases"])
    assert len(results) == 3
    assert results[0]["expected_agreement"] is False
    assert results[1]["status"] == "reviewed"
    assert results[2]["status"] == "unavailable"
    assert _metrics(report, "native_ocr")["declared_cases"] == 2
    assert _metrics(report, "injected_fault")["declared_cases"] == 1
    if failure == "expectation_mismatch":
        assert results[0]["status"] == "reviewed"
        assert _metrics(report, "native_ocr")["unexpected_candidate_bindings"] == 1
    else:
        assert results[0]["status"] == "error"
        assert _metrics(report, "native_ocr")["failed_cases"] == 1
    summary = _object(strict_json_loads(capsys.readouterr().out))
    assert summary["receipt_sha256"] == report["receipt_sha256"]


@pytest.mark.parametrize("field", ["delta", "proposal_status"])
def test_projection_mismatch_does_not_invent_an_unexpected_binding(
    study: ControlledStudy, tmp_path: Path, field: str
) -> None:
    manifest = _read(study.manifest)
    expected = _object(_rows(manifest["cases"])[0]["expected"])
    expected[field] = [99.0, 99.0] if field == "delta" else "proposed"
    _write(study.manifest, manifest)
    report = probe.run_clock_review_study(
        study.manifest, tmp_path / "output", input_root=study.root
    )
    result = _rows(report["cases"])[0]
    assert result["status"] == "reviewed"
    assert result["expected_agreement"] is False
    assert result["unexpected_candidate_binding"] is False
    assert _metrics(report, "native_ocr")["unexpected_candidate_bindings"] == 0
