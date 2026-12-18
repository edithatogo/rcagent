"""Exercise real coverage data, colliding basenames and the publication export."""

from __future__ import annotations

import copy
import hashlib
import json
import ntpath
import os
import shutil
import subprocess
import sys
from collections.abc import Generator
from contextlib import contextmanager, redirect_stdout
from io import StringIO
from pathlib import Path, PureWindowsPath
from types import SimpleNamespace
from typing import cast
from xml.etree import ElementTree as ET

import pytest
import yaml
from coverage import Coverage, CoverageData
from coverage import files as coverage_files
from hypothesis import given, settings
from hypothesis import strategies as st

from tools import coverage_report

ROOT = Path(__file__).parents[1]
EXPORTER = ROOT / "tools/coverage_report.py"
PROGRAM = "def choose(flag):\n    if flag:\n        return 1\n    return 0\n\nchoose(True)\n"
SOURCE_PATHS = ("tools/model.py", "adapters/blood_gas_evidence/model.py")


def _run(root: Path, *arguments: str) -> str:
    environment = {
        key: value for key, value in os.environ.items() if not key.startswith("COVERAGE_")
    }
    result = subprocess.run(
        arguments, cwd=root, env=environment, check=True, capture_output=True, text=True
    )
    return result.stdout


def _object(value: object) -> dict[str, object]:
    assert isinstance(value, dict)
    return cast("dict[str, object]", value)


@contextmanager
def _analysis_directory(repository: Path) -> Generator[None, None, None]:
    previous_directory = Path.cwd()
    active_collector = Coverage.current()
    try:
        os.chdir(repository)
        yield
    finally:
        os.chdir(previous_directory)
        # Public load() resets coverage.py's relative analysis directory. A
        # diskless, unstarted analyser neither collects nor replaces the parent.
        Coverage(data_file=None, config_file=False).load()
        assert Coverage.current() is active_collector


@pytest.fixture(scope="module")
def measured(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("measured-source")
    for name in SOURCE_PATHS:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(PROGRAM)
    (root / "tools/empty.py").write_text("")
    (root / "runner.py").write_text(
        "import runpy\n"
        "runpy.run_path('tools/model.py')\n"
        "runpy.run_path('adapters/blood_gas_evidence/model.py')\n"
    )
    (root / "pyproject.toml").write_text(
        "[tool.coverage.run]\nbranch=true\nrelative_files=true\n"
        'source=["tools", "adapters/blood_gas_evidence"]\n'
        "[tool.coverage.report]\nfail_under=0\n"
    )
    _run(root, "git", "init", "--quiet")
    _run(root, "git", "config", "core.autocrlf", "false")
    _run(root, "git", "add", ".")
    _run(
        root,
        "git",
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "-qm",
        "fixture",
    )
    _run(root, sys.executable, "-m", "coverage", "run", "runner.py")
    _run(root, sys.executable, "-m", "coverage", "json", "-o", "raw.json")
    _run(root, sys.executable, "-m", "coverage", "xml", "-o", "native.xml")
    return root


@pytest.fixture
def repository(measured: Path, tmp_path: Path) -> Path:
    destination = tmp_path / "repository"
    shutil.copytree(measured, destination)
    return destination


def _load(repository: Path) -> dict[str, object]:
    return _object(coverage_report.read_report(repository / "raw.json"))


def _export(repository: Path, *, commit: str | None = None) -> subprocess.CompletedProcess[str]:
    revision = commit or _run(repository, "git", "rev-parse", "HEAD").strip()
    # Exercise the public API under the ordinary parent collector. The synthetic
    # fixture's independent coverage capture still runs only in child processes.
    api_error: str | None = None
    with _analysis_directory(repository):
        try:
            with redirect_stdout(StringIO()):
                assert (
                    coverage_report.main(
                        [
                            "--input",
                            "raw.json",
                            "--source-sha",
                            revision,
                            "--output",
                            "api-artifact",
                        ]
                    )
                    == 0
                )
        except ValueError as error:
            api_error = str(error)
    environment = {
        key: value for key, value in os.environ.items() if not key.startswith("COVERAGE_")
    }
    result = subprocess.run(
        [
            sys.executable,
            str(EXPORTER),
            "--input",
            "raw.json",
            "--source-sha",
            revision,
            "--output",
            "artifact",
        ],
        cwd=repository,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )
    if api_error is None:
        assert result.returncode == 0, result.stderr
        for name in ("coverage.xml", "receipt.json"):
            assert (repository / "api-artifact" / name).read_bytes() == (
                repository / "artifact" / name
            ).read_bytes()
    else:
        assert result.returncode != 0
        assert api_error in result.stderr
        assert not (repository / "api-artifact").exists()
    return result


def _write(repository: Path, value: object) -> None:
    (repository / "raw.json").write_text(json.dumps(value))


def _reject(repository: Path, message: str) -> None:
    result = _export(repository)
    assert result.returncode != 0
    assert message in result.stderr
    assert not (repository / "artifact").exists()


def test_real_native_basename_collision_is_preserved_losslessly(repository: Path) -> None:
    """Negative control reproduces the existing XML loss using pinned coverage."""
    native = ET.parse(repository / "native.xml").getroot()
    classes = native.findall(".//class")
    assert {item.get("filename") for item in classes} == {"empty.py", "model.py"}
    assert int(native.get("lines-valid", "0")) > len(native.findall(".//line"))
    result = _export(repository)
    assert result.returncode == 0, result.stderr
    output = ET.parse(repository / "artifact/coverage.xml").getroot()
    assert {item.get("filename") for item in output.findall(".//class")} == {
        *SOURCE_PATHS,
        "tools/empty.py",
    }
    assert int(output.get("lines-valid", "0")) == 10
    assert len(output.findall(".//line")) == 10
    assert output.get("lines-covered") == "8"
    assert output.get("branches-valid") == "4"
    assert output.get("branches-covered") == "2"
    for item in output.findall(".//class"):
        line = item.find("./lines/line[@number='2']")
        if line is not None:
            assert line.get("hits") == "1"
            assert line.get("condition-coverage") == "50% (1/2)"
    receipt = _object(json.loads((repository / "artifact/receipt.json").read_text()))
    report = _object(receipt["report"])
    assert (
        report["sha256"]
        == hashlib.sha256((repository / "artifact/coverage.xml").read_bytes()).hexdigest()
    )
    assert (
        receipt["combined_database_sha256"]
        == hashlib.sha256((repository / ".coverage").read_bytes()).hexdigest()
    )


def test_historical_decoy_cannot_supply_missing_branches(repository: Path) -> None:
    decoy = repository / "evaluation/results/historical/focused-coverage.json"
    decoy.parent.mkdir(parents=True)
    value = _load(repository)
    files = _object(value["files"])
    sample = _object(files[SOURCE_PATHS[0]])
    sample["executed_branches"] = [[2, 3], [2, 4]]
    sample["missing_branches"] = []
    decoy.write_text(json.dumps(value))
    result = _export(repository)
    assert result.returncode == 0, result.stderr
    output = ET.parse(repository / "artifact/coverage.xml").getroot()
    line = output.find(".//class[@filename='tools/model.py']/lines/line[@number='2']")
    assert line is not None
    assert line.get("condition-coverage") == "50% (1/2)"
    assert sorted(path.name for path in (repository / "artifact").iterdir()) == [
        "coverage.xml",
        "receipt.json",
    ]


def test_native_windows_report_paths_preserve_source_and_measurements(
    repository: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Emulate pinned coverage's native Windows names, not a Windows test run."""
    report = _load(repository)
    revision = _run(repository, "git", "rev-parse", "HEAD").strip()
    with _analysis_directory(repository):
        expected_xml, expected_receipt = coverage_report.normalise(
            report, repository=repository, commit=revision
        )
    windows = copy.deepcopy(report)
    files = _object(windows["files"])
    prefix = "C:\\measured-source\\"
    with monkeypatch.context() as context:
        # Invoke the supplier implementation with its Windows path operations.
        # Replacing only this module's os reference leaves the host os intact.
        context.setattr(coverage_files, "os", SimpleNamespace(path=ntpath))
        context.setattr(coverage_files, "RELATIVE_DIR", ntpath.normcase(prefix))
        native_files = {
            coverage_files.relative_filename(str(PureWindowsPath(prefix) / name)): value
            for name, value in files.items()
        }
    assert set(native_files) == {name.replace("/", "\\") for name in files}
    windows["files"] = native_files
    _write(repository, windows)
    result = _export(repository)
    assert result.returncode == 0, result.stderr
    assert (repository / "artifact/coverage.xml").read_bytes() == expected_xml
    assert json.loads((repository / "artifact/receipt.json").read_text()) == expected_receipt
    assert set(
        _object(_object(coverage_report.read_report(repository / "raw.json"))["files"])
    ) == set(files)
    with _analysis_directory(repository):
        actual_xml, actual_receipt = coverage_report.normalise(
            windows, repository=repository, commit=revision
        )
    assert actual_xml == expected_xml
    assert actual_receipt == expected_receipt
    assert set(_object(windows["files"])) == set(native_files)


@pytest.mark.parametrize(
    "name",
    [
        "C:\\tools\\model.py",
        "C:tools\\model.py",
        "\\tools\\model.py",
        "\\\\server\\share\\tools\\model.py",
        "tools\\..\\model.py",
        "tools\\.\\model.py",
        "tools\\\\model.py",
        "tools/model.py:stream",
    ],
)
def test_rejects_noncanonical_windows_paths(repository: Path, name: str) -> None:
    report = _load(repository)
    files = _object(report["files"])
    files[name] = files.pop(SOURCE_PATHS[0])
    _write(repository, report)
    _reject(repository, "complete tracked source inventory")


def test_rejects_duplicate_cross_platform_source_aliases(repository: Path) -> None:
    report = _load(repository)
    files = _object(report["files"])
    files["tools\\model.py"] = copy.deepcopy(files[SOURCE_PATHS[0]])
    _write(repository, report)
    _reject(repository, "complete tracked source inventory")


def test_real_protocol_eof_exclusion_is_not_an_executable_line(repository: Path) -> None:
    """Coverage's virtual EOF exclusion is source analysis, not a measured line."""
    source = repository / "tools/protocol.py"
    source.write_text(
        "from typing import Protocol\n\nclass Example(Protocol):\n    def run(self) -> None: ...\n"
    )
    _run(repository, "git", "add", "tools/protocol.py")
    _run(
        repository,
        "git",
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "-qm",
        "protocol fixture",
    )
    _run(repository, sys.executable, "-m", "coverage", "run", "runner.py")
    _run(repository, sys.executable, "-m", "coverage", "json", "-o", "raw.json")
    sample = _object(_object(_load(repository)["files"])["tools/protocol.py"])
    physical_lines = len(source.read_text().splitlines())
    assert physical_lines + 1 in cast("list[int]", sample["excluded_lines"])
    result = _export(repository)
    assert result.returncode == 0, result.stderr
    output = ET.parse(repository / "artifact/coverage.xml").getroot()
    element = output.find(".//class[@filename='tools/protocol.py']")
    assert element is not None
    assert all(
        0 < int(line.get("number", "0")) <= physical_lines
        for line in element.findall("./lines/line")
    )


@settings(max_examples=20, deadline=None)
@given(line=st.integers(min_value=1, max_value=2**63 - 1))
def test_fabricated_exclusions_never_reach_publication(
    measured: Path, tmp_path_factory: pytest.TempPathFactory, line: int
) -> None:
    """Generated exclusion claims cannot widen the authoritative source analysis."""
    repository = tmp_path_factory.mktemp("invented-exclusion") / "repository"
    shutil.copytree(measured, repository)
    value = _load(repository)
    sample = _object(_object(value["files"])[SOURCE_PATHS[0]])
    sample["excluded_lines"] = [line]
    _object(sample["summary"])["excluded_lines"] = 1
    _object(value["totals"])["excluded_lines"] = 1
    _write(repository, value)
    result = _export(repository)
    assert result.returncode != 0
    assert not (repository / "artifact").exists()


def test_rejects_invented_virtual_eof_exclusion(repository: Path) -> None:
    value = _load(repository)
    sample = _object(_object(value["files"])[SOURCE_PATHS[0]])
    sample["excluded_lines"] = [len(PROGRAM.splitlines()) + 1]
    _write(repository, value)
    _reject(repository, "report lines differ from executable source statements")


@pytest.mark.parametrize(
    "name",
    [
        "/tools/model.py",
        "../tools/model.py",
        "tools/../model.py",
        "tools\\model.py",
        "tests/model.py",
    ],
)
def test_rejects_wrong_or_test_only_source_paths(repository: Path, name: str) -> None:
    value = _load(repository)
    files = _object(value["files"])
    files[name] = files.pop(SOURCE_PATHS[0])
    _write(repository, value)
    _reject(repository, "complete tracked source inventory")


def test_rejects_omitted_unexecuted_source(repository: Path) -> None:
    value = _load(repository)
    del _object(value["files"])["tools/empty.py"]
    _write(repository, value)
    _reject(repository, "complete tracked source inventory")


def test_rejects_untracked_source(repository: Path) -> None:
    value = _load(repository)
    files = _object(value["files"])
    files["tools/generated.py"] = copy.deepcopy(files[SOURCE_PATHS[0]])
    (repository / "tools/generated.py").write_text(PROGRAM)
    _write(repository, value)
    _reject(repository, "complete tracked source inventory")


def test_rejects_modified_source(repository: Path) -> None:
    (repository / SOURCE_PATHS[0]).write_text(PROGRAM + "# changed\n")
    _reject(repository, "source bytes differ")


def test_rejects_line_ending_changes_under_git_filters(repository: Path) -> None:
    """Git checkout filters must not conceal changes to measured source bytes."""
    path = repository / SOURCE_PATHS[0]
    original = path.read_bytes()
    changed = original.replace(b"\r\n", b"\n")
    if changed == original:
        changed = original.replace(b"\n", b"\r\n")
    assert changed != original
    path.write_bytes(changed)
    _run(repository, "git", "config", "core.autocrlf", "true")
    _reject(repository, "source bytes differ")


def test_rejects_source_symlink(repository: Path) -> None:
    path = repository / SOURCE_PATHS[0]
    path.unlink()
    try:
        path.symlink_to(repository / SOURCE_PATHS[1])
    except OSError as error:
        pytest.skip(f"local symlink creation unavailable: {error}")
    _reject(repository, "contained regular file")


@pytest.mark.parametrize("value", [True, -1, 2**63, 1.5, "1"])
def test_rejects_invalid_counters(repository: Path, value: object) -> None:
    report = _load(repository)
    _object(report["totals"])["num_statements"] = value
    _write(repository, report)
    _reject(repository, "bounded integer")


@pytest.mark.parametrize(
    "field",
    [
        "num_statements",
        "covered_lines",
        "missing_lines",
        "excluded_lines",
        "num_branches",
        "covered_branches",
        "missing_branches",
    ],
)
def test_rejects_false_totals(repository: Path, field: str) -> None:
    report = _load(repository)
    _object(report["totals"])[field] = 1000
    _write(repository, report)
    _reject(repository, "differs from measurements")


@pytest.mark.parametrize("lines", [[1, 1], [0], [1000], [True]])
def test_rejects_invalid_statement_lines(repository: Path, lines: list[object]) -> None:
    report = _load(repository)
    sample = _object(_object(report["files"])[SOURCE_PATHS[0]])
    sample["executed_lines"] = lines
    _write(repository, report)
    _reject(repository, "executed_lines")


def test_rejects_blank_line_claimed_as_executable(repository: Path) -> None:
    report = _load(repository)
    sample = _object(_object(report["files"])[SOURCE_PATHS[0]])
    sample["executed_lines"] = [1, 2, 3, 5, 6]
    _write(repository, report)
    _reject(repository, "executable source statements")


def test_rejects_fabricated_execution_against_real_database(repository: Path) -> None:
    report = _load(repository)
    sample = _object(_object(report["files"])[SOURCE_PATHS[0]])
    sample["executed_lines"] = [1, 2, 3, 4, 6]
    sample["missing_lines"] = []
    _write(repository, report)
    _reject(repository, "execution differs from combined coverage database")


def test_rejects_historical_full_branch_claim_against_current_database(repository: Path) -> None:
    report = _load(repository)
    sample = _object(_object(report["files"])[SOURCE_PATHS[0]])
    sample["executed_branches"] = [[2, 3], [2, 4]]
    sample["missing_branches"] = []
    summary = _object(sample["summary"])
    summary["covered_branches"] = 2
    summary["missing_branches"] = 0
    _write(repository, report)
    _reject(repository, "branches differ from combined coverage database")


@pytest.mark.parametrize(
    "arcs", [[[2, 3], [2, 3]], [[2, 0]], [[2, 1000]], [[5, 6]], [[2]], [[True, 3]]]
)
def test_rejects_invalid_branch_pairs(repository: Path, arcs: object) -> None:
    report = _load(repository)
    sample = _object(_object(report["files"])[SOURCE_PATHS[0]])
    sample["executed_branches"] = arcs
    _write(repository, report)
    _reject(repository, "executed_branches")


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ('{"files":{},"files":{}}', "duplicate JSON key"),
        ('{"value":NaN}', "non-finite JSON"),
        ("[]", "coverage report must be an object"),
    ],
)
def test_rejects_invalid_json(repository: Path, content: str, message: str) -> None:
    (repository / "raw.json").write_text(content)
    _reject(repository, message)


def test_public_api_rejects_non_string_mapping_keys(repository: Path) -> None:
    revision = _run(repository, "git", "rev-parse", "HEAD").strip()
    with (
        _analysis_directory(repository),
        pytest.raises(ValueError, match="keys must be strings"),
    ):
        coverage_report.normalise({1: "invalid"}, repository=repository, commit=revision)


def test_public_api_requires_the_tested_working_directory(repository: Path) -> None:
    revision = _run(repository, "git", "rev-parse", "HEAD").strip()
    assert Path.cwd() != repository
    with pytest.raises(ValueError, match="tested repository root"):
        coverage_report.normalise(_load(repository), repository=repository, commit=revision)


def test_public_reader_rejects_missing_report(repository: Path) -> None:
    with pytest.raises(ValueError, match="report must be a regular file"):
        coverage_report.read_report(repository / "missing.json")


@pytest.mark.parametrize("size", [0, coverage_report.MAX_REPORT_BYTES + 1])
def test_public_reader_bounds_report_bytes_before_parsing(repository: Path, size: int) -> None:
    path = repository / "raw.json"
    with path.open("wb") as output:
        output.truncate(size)
    with pytest.raises(ValueError, match="report size is invalid"):
        coverage_report.read_report(path)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("format", True, "coverage JSON format 3"),
        ("format", 4, "coverage JSON format 3"),
        ("version", None, "coverage version is invalid"),
        ("version", "7.15", "coverage version is invalid"),
    ],
)
def test_rejects_unsupported_report_metadata(
    repository: Path, field: str, value: object, message: str
) -> None:
    report = _load(repository)
    _object(report["meta"])[field] = value
    _write(repository, report)
    _reject(repository, message)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("executed_lines", None, "executed_lines must be a list"),
        ("executed_branches", "2->3", "executed_branches must be a list"),
        ("executed_branches", [{"from": 2}], "must contain branch pairs"),
    ],
)
def test_rejects_malformed_measurement_containers(
    repository: Path, field: str, value: object, message: str
) -> None:
    report = _load(repository)
    _object(_object(report["files"])[SOURCE_PATHS[0]])[field] = value
    _write(repository, report)
    _reject(repository, message)


def test_rejects_conflicting_branch_states(repository: Path) -> None:
    report = _load(repository)
    sample = _object(_object(report["files"])[SOURCE_PATHS[0]])
    sample["executed_branches"] = copy.deepcopy(sample["missing_branches"])
    _write(repository, report)
    _reject(repository, "executed and missing branch measurements conflict")


def test_rejects_malformed_source_revision(repository: Path) -> None:
    result = _export(repository, commit="master")
    assert result.returncode != 0
    assert "source revision must be a full Git SHA" in result.stderr


def test_rejects_line_only_database_behind_branch_report(repository: Path) -> None:
    database = repository / ".coverage"
    database.unlink()
    data = CoverageData(basename=str(database))
    data.add_lines({SOURCE_PATHS[0]: [1]})
    data.write()
    _reject(repository, "combined coverage database lacks branch measurements")


def test_rejects_unexecuted_source_inventory(repository: Path) -> None:
    """Executing only an empty module cannot qualify the untouched source."""
    _run(repository, sys.executable, "-m", "coverage", "run", "tools/empty.py")
    _run(repository, sys.executable, "-m", "coverage", "json", "-o", "raw.json")
    assert _object(_load(repository)["totals"])["covered_lines"] == 0
    _reject(repository, "report lacks nonempty executed source and branch coverage")


def test_rejects_wrong_source_revision(repository: Path) -> None:
    result = _export(repository, commit="0" * 40)
    assert result.returncode != 0
    assert "source revision differs from tested checkout" in result.stderr
    assert not (repository / "artifact").exists()


def test_rejects_line_only_report(repository: Path) -> None:
    report = _load(repository)
    _object(report["meta"])["branch_coverage"] = False
    _write(repository, report)
    _reject(repository, "executed branch coverage is required")


def test_rejects_missing_database(repository: Path) -> None:
    (repository / ".coverage").unlink()
    _reject(repository, "combined coverage database must be a regular file")


def test_rejects_changed_measurement_configuration(repository: Path) -> None:
    configuration = repository / "pyproject.toml"
    configuration.write_text(configuration.read_text() + "\n# changed\n")
    _reject(repository, "source bytes differ from tested Git tree")


def _verifier() -> str:
    document: object = yaml.safe_load((ROOT / ".github/workflows/quality.yml").read_text())
    jobs = _object(_object(document)["jobs"])
    steps = _object(jobs["publish-coverage"])["steps"]
    assert isinstance(steps, list)
    selected = [
        _object(value)
        for value in cast("list[object]", steps)
        if _object(value).get("id") == "verified"
    ]
    assert len(selected) == 1
    command = selected[0]["run"]
    assert isinstance(command, str)
    prefix = "python3 - <<'PY'\n"
    assert command.startswith(prefix)
    assert command.endswith("PY\n")
    return command[len(prefix) :].removesuffix("PY\n")


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("valid", ""),
        ("report_digest", "report digest mismatch"),
        ("receipt_commit", "wrong source revision"),
        ("extra_file", "unexpected artifact files"),
        ("boolean_schema", "invalid receipt schema"),
        ("false_source_lines", "source line count mismatch"),
        ("false_totals", "coverage totals mismatch"),
        ("out_of_scope", "out-of-scope source"),
        ("duplicate_source", "duplicate source"),
        ("invalid_database_hash", "invalid measurement identity"),
        ("wrong_report_path", "unexpected or duplicate reported source"),
        ("invalid_branch", "invalid branch counters"),
        ("existing_work_directory", "FileExistsError"),
    ],
)
def test_actual_inline_artifact_verifier(repository: Path, mutation: str, message: str) -> None:
    result = _export(repository)
    assert result.returncode == 0, result.stderr
    directory = repository / "artifact"
    report_path = directory / "coverage.xml"
    receipt_path = directory / "receipt.json"
    receipt = _object(json.loads(receipt_path.read_text()))
    environment = os.environ.copy()
    environment.update(
        {
            "ARTIFACT_DIRECTORY": str(directory),
            "EMPTY_WORKING_DIRECTORY": str(repository / "empty-publisher"),
            "EXPECTED_SOURCE_SHA": str(receipt["source_sha"]),
            "EXPECTED_REPORT_SHA256": str(_object(receipt["report"])["sha256"]),
            "GITHUB_OUTPUT": str(repository / "job-output"),
        }
    )
    sources = receipt["source_files"]
    assert isinstance(sources, list)
    source_list = cast("list[object]", sources)
    if mutation == "report_digest":
        report_path.write_bytes(report_path.read_bytes() + b"\n")
    elif mutation == "receipt_commit":
        receipt["source_sha"] = "0" * 40
    elif mutation == "extra_file":
        (directory / "focused-coverage.json").write_text("{}")
    elif mutation == "boolean_schema":
        receipt["schema_version"] = True
    elif mutation == "false_source_lines":
        _object(source_list[0])["executable_lines"] = 4
    elif mutation == "false_totals":
        _object(receipt["totals"])["covered_lines"] = 1
    elif mutation == "out_of_scope":
        _object(source_list[0])["path"] = "tests/model.py"
    elif mutation == "duplicate_source":
        source_list.append(copy.deepcopy(source_list[0]))
    elif mutation == "invalid_database_hash":
        receipt["combined_database_sha256"] = "invalid"
    elif mutation in {"wrong_report_path", "invalid_branch"}:
        document = ET.parse(report_path)
        if mutation == "wrong_report_path":
            element = document.find(".//class")
            assert element is not None
            element.set("filename", "../../outside.py")
        else:
            line = document.find(".//line[@branch='true']")
            assert line is not None
            line.set("condition-coverage", "0% (0/0)")
        document.write(report_path, encoding="utf-8", xml_declaration=True)
        data = report_path.read_bytes()
        report_info = _object(receipt["report"])
        report_info["sha256"] = hashlib.sha256(data).hexdigest()
        report_info["bytes"] = len(data)
        environment["EXPECTED_REPORT_SHA256"] = str(report_info["sha256"])
    elif mutation == "existing_work_directory":
        (repository / "empty-publisher").mkdir()
    receipt_path.write_text(json.dumps(receipt))
    verified = subprocess.run(
        [sys.executable, "-c", _verifier()],
        cwd=repository,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )
    if mutation == "valid":
        assert verified.returncode == 0, verified.stderr
        output = (repository / "job-output").read_text()
        assert f"report-path={report_path}\n" in output
        assert (repository / "empty-publisher").is_dir()
        assert not list((repository / "empty-publisher").iterdir())
    else:
        assert verified.returncode != 0
        assert message in verified.stderr
        assert not (repository / "job-output").exists()
