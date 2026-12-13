"""Independent frozen denominators and controlled execution; no OCR accuracy claim."""

from __future__ import annotations

import hashlib
import json
import math
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from adapters.blood_gas_evidence import evaluation, evidence
from adapters.blood_gas_evidence.adapter import build_receipt, validate_receipt
from adapters.blood_gas_evidence.contracts import BloodGasEvidenceReceipt, strict_json_loads
from adapters.blood_gas_evidence.evaluation import run_evaluation, score_completed_receipt
from adapters.blood_gas_evidence.imaging import ImageExtraction
from tests.fixtures.synthetic_blood_gas import generate_evaluation_manifest, render_slip
from tests.test_blood_gas_evidence import LINES, context, extraction
from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, is_array, require_object

FROZEN = Path(__file__).parents[1] / "evaluation/blood-gas/thermal-development-v1"
FROZEN_SHA256 = "62fa5c91795087ee06eaccd0bfb1daf2650012e96246cdcea2db43c55505a1a8"


def _object(value: object) -> JsonObject:
    return require_object(value, context="evaluation test object")


def _rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [_object(row) for row in value]


def _frozen() -> JsonObject:
    return _object(strict_json_loads((FROZEN / "manifest.json").read_bytes()))


def _case(case_id: str) -> JsonObject:
    return next(row for row in _rows(_frozen()["cases"]) if row["case_id"] == case_id)


def _oracle(case_id: str = "clean") -> JsonObject:
    return _object(_case(case_id)["oracle"])


def _metrics(score: JsonObject) -> JsonObject:
    return _object(score["metrics"])


def _input_manifest(
    tmp_path: Path, ids: tuple[str, ...] = ("clean", "faded")
) -> tuple[Path, JsonObject]:
    directory = tmp_path / "inputs"
    (directory / "images").mkdir(parents=True)
    manifest = _frozen()
    manifest["cases"] = [_case(case_id) for case_id in ids]
    for case in _rows(manifest["cases"]):
        source_path = case["source_path"]
        assert isinstance(source_path, str)
        target = directory / source_path
        if not target.exists():
            shutil.copyfile(FROZEN / source_path, target)
    path = directory / "manifest.json"
    _save(path, manifest)
    return path, manifest


def _save(path: Path, value: object) -> None:
    path.write_text(json.dumps(value), encoding="utf-8")


def test_frozen_manifest_is_literal_complete_and_predeclared() -> None:
    raw = (FROZEN / "manifest.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == FROZEN_SHA256
    assert (FROZEN / "manifest.sha256").read_text().strip() == FROZEN_SHA256
    cases = _rows(_frozen()["cases"])
    assert [case["case_id"] for case in cases] == [
        "clean",
        "faded",
        "skew-left",
        "skew-right",
        "strong-fade",
        "local-fade-band",
        "blur",
        "downsample",
        "jpeg",
        "missing-pco2",
        "missing-specimen",
        "unrelated-text",
        "blank",
        "ph-injection",
    ]
    native = [case for case in cases if case["mode"] == "native_ocr"]
    injected = [case for case in cases if case["mode"] == "injected_ph_digit_corruption"]
    assert len(native) == 13
    assert len(injected) == 1
    assert sum(len(_rows(_object(case["oracle"])["expected_fields"])) for case in native) == 76
    assert len(_rows(_object(injected[0]["oracle"])["expected_fields"])) == 7
    assert _rows(_object(injected[0]["oracle"])["expected_fields"])[0]["raw_value"] == "7.18"
    for case in cases:
        source_path = case["source_path"]
        assert isinstance(source_path, str)
        assert (
            hashlib.sha256((FROZEN / source_path).read_bytes()).hexdigest() == case["source_sha256"]
        )
    assert _case("clean")["source_sha256"] == injected[0]["source_sha256"]


def test_fixture_generation_preserves_authored_expectations_and_existing_renderer(
    tmp_path: Path,
) -> None:
    generated = _object(
        strict_json_loads(generate_evaluation_manifest(tmp_path / "generated").read_bytes())
    )
    for wanted, actual in zip(_rows(_frozen()["cases"]), _rows(generated["cases"]), strict=True):
        for field in (
            "case_id",
            "family",
            "transformation",
            "authored_lines",
            "context",
            "oracle",
            "mode",
        ):
            assert actual[field] == wanted[field]
    with pytest.raises(FileExistsError):
        generate_evaluation_manifest(tmp_path / "generated")
    first = render_slip(tmp_path / "first.png")
    second = render_slip(
        tmp_path / "second.png", omit_labels=(), authored_lines=None, ink_level=None
    )
    assert first.read_bytes() == second.read_bytes()
    with pytest.raises(ValueError, match="synthetic ink must be an integer"):
        render_slip(tmp_path / "bad.png", ink_level=True)


def test_scorer_correct_positive_has_exact_and_useful_coverage() -> None:
    score = score_completed_receipt(_oracle(), build_receipt(extraction(), context()))
    metrics = _metrics(score)
    for field in (
        "expected_fields",
        "emitted_fields",
        "matched_fields",
        "exact_fields",
        "usable_fields",
        "usable_exact_fields",
    ):
        assert metrics[field] == 7
    assert (
        metrics["wrong_numeric_candidates"]
        == metrics["extra_fields"]
        == metrics["missing_fields"]
        == 0
    )
    assert metrics["exact_field_precision"] == metrics["useful_resolved_coverage"] == 1.0
    assert (
        metrics["specimen_correct"] == metrics["clock_correct"] == metrics["whole_slip_exact"] == 1
    )


def test_scorer_wrong_value_with_correct_analyte_is_not_exact_or_useful() -> None:
    lines = tuple(line.replace("pH 7.18", "pH 7.48") for line in LINES)
    score = score_completed_receipt(
        _oracle("ph-injection"), build_receipt(extraction(lines), context())
    )
    metrics = _metrics(score)
    assert metrics["matched_fields"] == 7
    assert metrics["exact_fields"] == 6
    assert metrics["usable_fields"] == 4
    assert metrics["wrong_numeric_candidates"] == 1
    assert metrics["correct_values_withheld"] == 2
    assert metrics["check_statuses_correct"] == 1
    assert metrics["whole_slip_exact"] == 0
    assert _object(score["field_errors"]) == {"candidate_value": 1, "raw_value": 1}


def test_scorer_empty_output_and_all_abstention_cannot_earn_recall() -> None:
    empty = build_receipt(extraction(("SYNTHETIC no readable values",)), context())
    metrics = _metrics(score_completed_receipt(_oracle(), empty))
    assert metrics["expected_fields"] == metrics["missing_fields"] == 7
    assert metrics["matched_fields"] == metrics["exact_fields"] == 0
    assert metrics["field_recall"] == metrics["useful_resolved_coverage"] == 0.0
    assert metrics["field_precision"] is None
    repeated = build_receipt(extraction((*LINES, "Specimen: Venous")), context())
    withheld = _metrics(score_completed_receipt(_oracle(), repeated))
    assert withheld["exact_fields"] == 7
    assert withheld["usable_fields"] == withheld["usable_exact_fields"] == 0
    assert withheld["correct_values_withheld"] == 7


def test_scorer_missing_duplicates_and_fabricated_fields_stay_in_denominator() -> None:
    lines = tuple(line for line in LINES if not line.startswith("pCO2"))
    missing = _metrics(
        score_completed_receipt(_oracle(), build_receipt(extraction(lines), context()))
    )
    assert missing["expected_fields"] == 7
    assert missing["missing_fields"] == 1
    assert missing["field_recall"] == 6 / 7
    more = (*LINES, "pH 7.18", "Glucose 5.5 mmol/L")
    duplicates = _metrics(
        score_completed_receipt(_oracle(), build_receipt(extraction(more), context()))
    )
    assert duplicates["emitted_fields"] == 9
    assert duplicates["duplicate_fields"] == 1
    assert duplicates["extra_fields"] == 2
    assert duplicates["field_precision"] == 7 / 9
    assert duplicates["useful_resolved_coverage"] == 0.0


@pytest.mark.parametrize("values", [("7.18", "7.48"), ("7.48", "7.18")])
def test_wrong_numeric_inventory_counts_duplicate_candidates_independent_of_order(
    values: tuple[str, str],
) -> None:
    lines = (
        *tuple(line for line in LINES if not line.startswith("pH ")),
        *(f"pH {value}" for value in values),
    )
    metrics = _metrics(
        score_completed_receipt(_oracle(), build_receipt(extraction(lines), context()))
    )
    assert metrics["wrong_numeric_candidates"] == 1
    assert metrics["expected_fields"] == 7
    assert metrics["emitted_fields"] == 8
    assert metrics["duplicate_fields"] == metrics["extra_fields"] == 1
    assert metrics["usable_fields"] == 0


def test_scorer_no_observation_controls_and_zero_denominators() -> None:
    empty = build_receipt(extraction(("SYNTHETIC administrative text",)), context())
    correct = _metrics(score_completed_receipt(_oracle("unrelated-text"), empty))
    assert correct["no_observation_cases"] == correct["no_observation_correct"] == 1
    assert correct["no_observation_false_positives"] == 0
    assert (
        correct["field_recall"]
        is correct["exact_field_precision"]
        is correct["useful_resolved_coverage"]
        is None
    )
    fabricated = _metrics(
        score_completed_receipt(_oracle("blank"), build_receipt(extraction(), context()))
    )
    assert fabricated["no_observation_false_positives"] == fabricated["extra_fields"] == 7
    assert fabricated["no_observation_correct"] == 0


def test_scorer_unit_specimen_and_clock_errors_are_separate() -> None:
    lines = tuple(
        line.replace("pCO2 40 mmHg", "pCO2 40 kPa")
        .replace("Arterial", "Venous")
        .replace("T09:00:00", "T10:00:00")
        for line in LINES
    )
    score = score_completed_receipt(_oracle(), build_receipt(extraction(lines), context()))
    metrics = _metrics(score)
    assert metrics["specimen_correct"] == metrics["clock_correct"] == 0
    assert metrics["wrong_numeric_candidates"] == 1
    assert _object(score["field_errors"])["raw_unit"] == 1
    assert _object(score["field_errors"])["candidate_value"] == 1


@pytest.mark.parametrize("kind", ["extra", "duplicate", "boolean", "nan", "bad-clock", "bad-field"])
def test_scorer_rejects_malformed_oracle_before_scoring(kind: str) -> None:
    oracle = _oracle()
    fields = _rows(oracle["expected_fields"])
    if kind == "extra":
        oracle["extra"] = True
    elif kind == "duplicate":
        oracle["expected_fields"] = [*fields, fields[0]]
    elif kind in {"boolean", "nan"}:
        fields[0]["candidate_value"] = True if kind == "boolean" else math.nan
    elif kind == "bad-clock":
        _object(oracle["clock"])["timeline_status"] = "verified"
    else:
        fields[0]["analyte"] = "invented"
    with pytest.raises(ValueError, match=r"evaluation (Oracle|oracle|input)"):
        score_completed_receipt(oracle, build_receipt(extraction(), context()))


def test_scorer_rejects_tampered_receipt_instead_of_scoring_it() -> None:
    receipt = build_receipt(extraction(), context())
    receipt["observations"][0]["candidate_value"] = 7.4
    with pytest.raises(ValueError, match="differs from deterministic source replay"):
        score_completed_receipt(_oracle(), receipt)


def _controlled_runtime(
    monkeypatch: pytest.MonkeyPatch, *, all_fail: bool = False, stub_runtime: bool = True
) -> list[str]:
    calls: list[str] = []

    def controlled(path: Path, *, evidence_directory: Path | None = None) -> ImageExtraction:
        case_id = path.parent.name
        calls.append(case_id)
        assert evidence_directory is not None
        evidence_directory.mkdir()
        (evidence_directory / "processed.png").write_bytes(b"controlled image bytes; no OCR")
        (evidence_directory / "ocr.tsv").write_bytes(b"controlled TSV bytes; no OCR")
        if all_fail or case_id == "blank":
            raise ValueError("controlled extraction failure with retained artifacts")
        lines = LINES
        if case_id == "missing-pco2":
            lines = tuple(line for line in LINES if not line.startswith("pCO2"))
        return replace(
            extraction(lines), source_sha256=hashlib.sha256(path.read_bytes()).hexdigest()
        )

    def controlled_verifier(
        value: object,
        *,
        source_path: Path,
        evidence_directory: Path,
        expected_source_sha256: str | None = None,
    ) -> BloodGasEvidenceReceipt:
        assert hashlib.sha256(source_path.read_bytes()).hexdigest() == expected_source_sha256
        assert (evidence_directory / "ocr.tsv").is_file()
        return validate_receipt(value, expected_source_sha256=expected_source_sha256)

    monkeypatch.setattr(evaluation, "extract_image", controlled)
    monkeypatch.setattr(evidence, "verify_evidence_bundle", controlled_verifier)

    def runtime(_root: Path) -> JsonObject:
        return {"engine_version": "controlled test; no actual OCR"}

    if stub_runtime:
        monkeypatch.setattr(evaluation, "_runtime_metadata", runtime)
    return calls


def test_runner_counts_all_cases_separates_injection_and_preserves_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest, _ = _input_manifest(tmp_path, ("clean", "missing-pco2", "blank", "ph-injection"))
    calls = _controlled_runtime(monkeypatch)
    output = tmp_path / "run"
    report = run_evaluation(manifest, output)
    assert calls == ["clean", "missing-pco2", "blank", "ph-injection"]
    cohorts = _object(report["metrics"])
    native = _object(cohorts["native_ocr"])
    injected = _object(cohorts["injected_ph_digit_corruption"])
    assert native["case_count"] == 3
    assert native["completed_cases"] == 2
    assert native["execution_failures"] == native["no_observation_cases"] == 1
    assert native["no_observation_correct"] == 0
    assert native["expected_fields"] == 13
    assert injected["case_count"] == 1
    assert injected["expected_fields"] == 7
    assert injected["wrong_numeric_candidates"] == 1
    assert injected["correct_values_withheld"] == 2
    assert (output / "blank/evidence/ocr.tsv").is_file()
    assert not (output / "blank/receipt.json").exists()
    assert (output / "ph-injection/parent-receipt.json").is_file()
    result = _object(strict_json_loads((output / "ph-injection/receipt.json").read_bytes()))
    assert _object(result["source"])["simulation"] == "ph_digit_corruption"
    assert _object(result["timeline"])["admitted_values"] == {}
    assert report["clinical_qualification"] is report["vendor_layout_qualification"] is False
    unsigned = {key: value for key, value in report.items() if key != "receipt_sha256"}
    assert report["receipt_sha256"] == hashlib.sha256(canonical_bytes(unsigned)).hexdigest()
    assert _object(strict_json_loads((output / "evaluation.json").read_bytes())) == report
    assert "case_wall_seconds" not in report
    assert "case_wall_seconds" in _object(strict_json_loads((output / "runtime.json").read_bytes()))
    assert run_evaluation(manifest, tmp_path / "repeat") == report


def test_runner_all_errors_retain_denominators_and_have_no_empty_output_reward(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest, _ = _input_manifest(tmp_path)
    _controlled_runtime(monkeypatch, all_fail=True)
    report = run_evaluation(manifest, tmp_path / "run")
    native = _object(_object(report["metrics"])["native_ocr"])
    assert native["case_count"] == native["execution_failures"] == 2
    assert native["expected_fields"] == native["missing_fields"] == 14
    assert native["field_recall"] == native["useful_resolved_coverage"] == 0.0
    assert native["field_precision"] is None
    assert native["specimen_accuracy"] == native["clock_accuracy"] == 0.0
    injection = _object(_object(report["metrics"])["injected_ph_digit_corruption"])
    assert injection["case_count"] == 0
    assert injection["field_recall"] is injection["specimen_accuracy"] is None


@pytest.mark.parametrize(
    "kind",
    [
        "privacy",
        "extra",
        "duplicate-case",
        "unknown-mode",
        "mode-family",
        "case-newline",
        "reserved-id",
        "traversal",
        "absolute",
        "backslash",
        "colon",
        "image-reserved",
        "zero-hash",
        "hash-newline",
        "duplicate-analyte",
        "non-finite",
        "bad-context",
        "missing-image",
        "empty-cases",
        "too-many",
        "bad-generator",
        "evaluation-newline",
    ],
)
def test_invalid_manifest_is_rejected_in_full_before_output_or_ocr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    path, manifest = _input_manifest(tmp_path)
    rows = _rows(manifest["cases"])
    last = rows[-1]
    if kind == "privacy":
        manifest["data_class"] = "private-patient"
    elif kind == "extra":
        last["extra"] = True
    elif kind == "duplicate-case":
        last["case_id"] = rows[0]["case_id"]
    elif kind == "unknown-mode":
        last["mode"] = "remote-ocr"
    elif kind == "mode-family":
        last["mode"] = "injected_ph_digit_corruption"
    elif kind == "case-newline":
        last["case_id"] = "faded\n"
    elif kind == "reserved-id":
        last["case_id"] = "con"
    elif kind in {"traversal", "absolute", "backslash", "colon", "image-reserved"}:
        last["source_path"] = {
            "traversal": "../clean.png",
            "absolute": "/clean.png",
            "backslash": "images\\clean.png",
            "colon": "C:clean.png",
            "image-reserved": "images/con.png",
        }[kind]
    elif kind == "zero-hash":
        last["source_sha256"] = "0" * 64
    elif kind == "hash-newline":
        last["source_sha256"] = "0" * 64 + "\n"
    elif kind == "duplicate-analyte":
        oracle = _object(last["oracle"])
        fields = _rows(oracle["expected_fields"])
        oracle["expected_fields"] = [*fields, fields[0]]
    elif kind == "non-finite":
        _rows(_object(last["oracle"])["expected_fields"])[0]["candidate_value"] = math.nan
    elif kind == "bad-context":
        _object(last["context"])["calibration_ref"] = None
    elif kind == "missing-image":
        last["source_path"] = "images/absent.png"
    elif kind == "empty-cases":
        manifest["cases"] = []
    elif kind == "too-many":
        manifest["cases"] = [last] * 33
    elif kind == "bad-generator":
        _object(manifest["generator"])["seed"] = True
    else:
        manifest["evaluation_id"] = "thermal-development-v1\n"
    _save(path, manifest)
    calls = _controlled_runtime(monkeypatch)
    output = tmp_path / "run"
    with pytest.raises(ValueError, match=r"evaluation|verified clock"):
        run_evaluation(path, output)
    assert calls == []
    assert not output.exists()


@pytest.mark.parametrize("kind", ["manifest", "image", "total", "duplicate-json"])
def test_manifest_read_and_snapshot_limits_precede_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    path, _ = _input_manifest(tmp_path)
    if kind == "manifest":
        path.write_bytes(b" " * (evaluation.MAX_MANIFEST_BYTES + 1))
    elif kind == "image":
        monkeypatch.setattr(evaluation, "MAX_SOURCE_BYTES", 1)
    elif kind == "total":
        monkeypatch.setattr(evaluation, "MAX_TOTAL_SOURCE_BYTES", 1)
    else:
        path.write_text('{"schema_version":"wrong",' + path.read_text()[1:])
    calls = _controlled_runtime(monkeypatch)
    with pytest.raises(ValueError, match=r"byte limit|64 MiB|duplicate JSON"):
        run_evaluation(path, tmp_path / "run")
    assert calls == []


def test_output_collisions_do_not_execute_or_overwrite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest, _ = _input_manifest(tmp_path)
    calls = _controlled_runtime(monkeypatch)
    output = tmp_path / "run"
    output.mkdir()
    sentinel = output / "existing"
    sentinel.write_bytes(b"preserve")
    with pytest.raises(ValueError, match="output directory must be a fresh path"):
        run_evaluation(manifest, output)
    assert calls == []
    assert sentinel.read_bytes() == b"preserve"


def test_symlinked_inputs_and_output_parents_are_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest, _ = _input_manifest(tmp_path)
    alias = tmp_path / "alias"
    try:
        alias.symlink_to(manifest.parent, target_is_directory=True)
    except OSError:
        pytest.skip("native directory symlinks unavailable on this runner")
    calls = _controlled_runtime(monkeypatch)
    with pytest.raises(ValueError, match="paths must not contain symlinks"):
        run_evaluation(alias / "manifest.json", tmp_path / "run")
    with pytest.raises(ValueError, match="paths must not contain symlinks"):
        run_evaluation(manifest, alias / "run")
    assert calls == []


def _available(_name: str) -> str:
    return "controlled-tesseract"


def _unavailable(_name: str) -> None:
    return None


def _failed_run_runtime(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> JsonObject:
    manifest, _ = _input_manifest(tmp_path)
    _controlled_runtime(monkeypatch, all_fail=True, stub_runtime=False)
    output = tmp_path / "run"
    report = run_evaluation(manifest, output)
    assert _object(_object(report["metrics"])["native_ocr"])["execution_failures"] == 2
    return _object(strict_json_loads((output / "runtime.json").read_bytes()))


def test_runtime_observes_engine_and_language_data_even_without_successful_cases(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    trained = tmp_path / "language"
    trained.mkdir()
    (trained / "eng.traineddata").write_bytes(b"invented-language-fixture-not-a-real-model")
    calls: list[str] = []

    def process(
        command: list[str], *, stdout: Path, stderr: Path, timeout_seconds: float = 30
    ) -> None:
        del timeout_seconds
        calls.append(command[1])
        stderr.write_bytes(b"")
        stdout.write_text(
            "tesseract 5.controlled\n"
            if command[1] == "--version"
            else f'List of available languages in "{trained}" (1):\neng\n'
        )

    monkeypatch.setattr(evaluation.shutil, "which", _available)
    monkeypatch.setattr(evaluation, "run_ocr_process", process)
    runtime = _failed_run_runtime(tmp_path, monkeypatch)
    assert calls == ["--version", "--list-langs"]
    assert runtime["engine_version"] == "tesseract 5.controlled"
    assert runtime["engine_version_status"] == "recorded"
    assert (
        _object(runtime["language_data"])["sha256"]
        == hashlib.sha256((trained / "eng.traineddata").read_bytes()).hexdigest()
    )
    hashes = _object(runtime["implementation_sha256"])
    assert {
        "tools/evidence_core.py",
        "tools/faw09_d2_clock.py",
        "tools/json_shapes.py",
    } <= hashes.keys()


def test_runtime_unavailability_is_explicit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(evaluation.shutil, "which", _unavailable)
    runtime = _failed_run_runtime(tmp_path, monkeypatch)
    assert runtime["engine_version"] is None
    assert runtime["engine_version_status"] == "unavailable"
    assert _object(runtime["language_data"])["status"] == "unavailable"


def test_runtime_metadata_process_failures_are_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(
        command: list[str], *, stdout: Path, stderr: Path, timeout_seconds: float = 30
    ) -> None:
        del command, stdout, stderr, timeout_seconds
        raise ValueError("controlled engine failure")

    monkeypatch.setattr(evaluation.shutil, "which", _available)
    monkeypatch.setattr(evaluation, "run_ocr_process", fail)
    runtime = _failed_run_runtime(tmp_path, monkeypatch)
    assert runtime["engine_version_status"] == "unavailable"
    assert runtime["engine_version_error"] == "controlled engine failure"
    assert _object(runtime["language_data"])["status"] == "unavailable"
