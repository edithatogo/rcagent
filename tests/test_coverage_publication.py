"""Protect the actual coverage publication boundary, not report discovery defaults."""

from pathlib import Path
from typing import cast

import yaml

ROOT = Path(__file__).parents[1]


def _mapping(value: object) -> dict[str, object]:
    assert isinstance(value, dict)
    return cast("dict[str, object]", value)


def _jobs() -> dict[str, object]:
    document: object = yaml.safe_load((ROOT / ".github/workflows/quality.yml").read_text())
    return _mapping(_mapping(document)["jobs"])


def _steps(job: object) -> list[dict[str, object]]:
    value = _mapping(job)["steps"]
    assert isinstance(value, list)
    return [_mapping(step) for step in cast("list[object]", value)]


def _publisher() -> tuple[str, dict[str, object], dict[str, object]]:
    matches = [
        (name, _mapping(job), step)
        for name, job in _jobs().items()
        for step in _steps(job)
        if str(step.get("uses", "")).startswith("codecov/codecov-action@")
    ]
    assert len(matches) == 1, "exactly one current-report publisher is required"
    return matches[0]


def test_historical_report_discovery_is_disabled() -> None:
    """The old step also uploaded a committed focused-coverage.json report."""
    _, _, step = _publisher()
    options = _mapping(step["with"])
    assert options.get("disable_search") is True, "historical reports must not be discovered"
    assert options.get("disable_file_fixes") is True
    assert options.get("plugins") == "noop"
    assert options.get("fail_ci_if_error") is True
    assert options.get("version") == "v11.3.2"
    assert options.get("use_oidc") is True
    assert options.get("override_commit") == "${{ needs.coverage.outputs.source-sha }}"


def test_oidc_publisher_never_checks_out_or_executes_source() -> None:
    name, job, _ = _publisher()
    assert name != "validate", "the test matrix must not own publication credentials"
    assert job["needs"] == ["coverage"]
    assert job["permissions"] == {"contents": "read", "id-token": "write"}
    assert "head.repo.fork" in str(job["if"])
    for step in _steps(job):
        assert not str(step.get("uses", "")).startswith("actions/checkout@")
        command = str(step.get("run", ""))
        assert "uv run" not in command
        assert "python -m tools." not in command
    authenticated: list[str] = []
    for key, value in _jobs().items():
        permissions = _mapping(value).get("permissions")
        if permissions is not None and _mapping(permissions).get("id-token") == "write":
            authenticated.append(key)
    assert authenticated == [name]


def test_publisher_downloads_the_one_producer_artifact() -> None:
    _, job, _ = _publisher()
    downloads = [
        step
        for step in _steps(job)
        if str(step.get("uses", "")).startswith("actions/download-artifact@")
    ]
    assert len(downloads) == 1
    options = _mapping(downloads[0]["with"])
    assert options.get("artifact-ids") == "${{ needs.coverage.outputs.artifact-id }}"
    assert "pattern" not in options


def test_required_matrix_and_native_coverage_gates_are_preserved() -> None:
    jobs = _jobs()
    validate = _mapping(jobs["validate"])
    matrix = _mapping(_mapping(validate["strategy"])["matrix"])
    assert matrix["os"] == ["ubuntu-latest", "macos-latest", "windows-latest"]
    assert matrix["python"] == ["3.15.2"]
    assert matrix["include"] == [{"os": "ubuntu-latest", "python": "3.11"}]
    commands = "\n".join(str(step.get("run", "")) for step in _steps(jobs["coverage"]))
    for command in (
        "uv run --no-sync python -m tools.coverage_inputs coverage-inputs",
        "uv run --no-sync python -m coverage combine --keep coverage-inputs/*/.coverage",
        "uv run --no-sync python -m coverage report --fail-under=90",
        "uv run --no-sync python -m coverage xml -o coverage-combined.xml",
    ):
        assert command in commands
    aggregate = _mapping(jobs["required-quality"])
    assert aggregate["needs"] == ["validate", "mutation", "profile", "coverage"]
