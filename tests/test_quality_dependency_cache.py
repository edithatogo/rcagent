"""Protect the bounded dependency-cache rollout and unchanged full gate."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from tools.json_shapes import JsonObject, object_rows, require_object

WORKFLOW = Path(__file__).parents[1] / ".github/workflows/quality.yml"


def _jobs() -> JsonObject:
    # Parse the jobs mapping independently of YAML 1.1's interpretation of "on".
    source = WORKFLOW.read_text(encoding="utf-8")
    return require_object(yaml.safe_load(source.split("\njobs:\n", 1)[1]), context="jobs")


def _steps() -> list[JsonObject]:
    job = require_object(_jobs()["validate"], context="validation")
    return object_rows(job["steps"])


def _step(name: str) -> JsonObject:
    matches = [step for step in _steps() if step.get("name") == name]
    assert len(matches) == 1, name
    return matches[0]


def test_cache_restore_is_exact_and_limited_to_qualified_environment() -> None:
    restore = _step("Restore exact locked package cache")
    assert restore["if"] == (
        "runner.os == 'Linux' && runner.arch == 'X64' && matrix.python == '3.15.2'"
    )
    assert restore["continue-on-error"] is True
    action = restore["uses"]
    assert isinstance(action, str)
    assert re.fullmatch(r"actions/cache/restore@[0-9a-f]{40}", action)
    config = require_object(restore["with"], context="restore inputs")
    assert set(config) == {"path", "key"}
    assert config["path"] == "${{ runner.temp }}/rcagent-uv-package-cache"
    key = config["key"]
    assert isinstance(key, str)
    assert key.startswith("rcagent-quality-v1-")
    assert all(
        token in key
        for token in (
            "runner.os",
            "runner.arch",
            "steps.python.outputs.python-version",
            "uv0.13.8",
            "validate-test-lint-assurance",
            "hashFiles('uv.lock', 'pyproject.toml')",
        )
    )
    assert _step("Set up Python")["id"] == "python"


def test_only_master_seeds_and_saves_dependency_only_cache() -> None:
    restore = _step("Restore exact locked package cache")
    seed = _step("Seed third-party package cache on master miss")
    save = _step("Save locked package cache on master")
    trusted = "github.event_name == 'push' && github.ref == 'refs/heads/master'"
    assert seed["if"] == (
        "steps.package-cache.outcome == 'success' && "
        "steps.package-cache.outputs.cache-hit != 'true' && "
        "steps.package-cache.outputs.cache-primary-key != '' && " + trusted
    )
    assert seed["continue-on-error"] is True
    assert seed["run"] == (
        "uv sync --locked --no-install-project --extra validate --extra test "
        "--extra lint --extra assurance"
    )
    env = require_object(seed["env"], context="seed environment")
    assert env == {
        "UV_CACHE_DIR": "${{ runner.temp }}/rcagent-uv-package-cache",
        "UV_PROJECT_ENVIRONMENT": "${{ runner.temp }}/rcagent-cache-seed-venv",
    }
    assert save["if"] == "steps.seed-package-cache.outcome == 'success' && " + trusted
    assert save["continue-on-error"] is True
    action = restore["uses"]
    assert isinstance(action, str)
    assert save["uses"] == action.replace("/restore@", "/save@")
    assert save["with"] == {
        "path": "${{ runner.temp }}/rcagent-uv-package-cache",
        "key": "${{ steps.package-cache.outputs.cache-primary-key }}",
    }


def test_cache_failure_or_miss_keeps_original_install_and_gate() -> None:
    use = _step("Use qualified package cache")
    assert use["if"] == (
        "steps.package-cache.outcome == 'success' && "
        "(steps.package-cache.outputs.cache-hit == 'true' || "
        "steps.seed-package-cache.outcome == 'success')"
    )
    assert use["run"] == (
        'echo "UV_CACHE_DIR=$RUNNER_TEMP/rcagent-uv-package-cache" >> "$GITHUB_ENV"'
    )
    install = _step("Install locked validation dependencies")
    assert install["run"] == (
        "uv sync --locked --extra validate --extra test --extra lint --extra assurance"
    )
    gate = _step("Run deterministic strict repository gate")
    assert "if" not in install
    assert "continue-on-error" not in install
    assert "if" not in gate
    assert "continue-on-error" not in gate
    steps = _steps()
    order = [
        _step("Restore exact locked package cache"),
        _step("Seed third-party package cache on master miss"),
        _step("Save locked package cache on master"),
        use,
        install,
        gate,
    ]
    indices = [steps.index(step) for step in order]
    assert indices == sorted(indices)
    aggregate = require_object(_jobs()["required-quality"], context="aggregate")
    assert aggregate["needs"] == ["validate", "mutation", "profile", "coverage"]
    assert aggregate["name"] == "validate (ubuntu-latest)"
