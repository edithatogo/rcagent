"""Keep dependency pinning separate from the supported Python contract."""

import json
import tomllib
from pathlib import Path

import pytest
from packaging.specifiers import SpecifierSet

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("version", ["3.14.0", "3.14.11", "3.15.2"])
def test_dependency_pins_preserve_supported_python(version: str) -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    constraint = project["project"]["requires-python"]
    assert version in SpecifierSet(constraint)
    assert lock["requires-python"] == constraint


@pytest.mark.parametrize("version", ["3.11.0", "3.12.16", "3.13.15"])
def test_dependency_pins_reject_obsolete_python(version: str) -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    constraint = project["project"]["requires-python"]
    assert version not in SpecifierSet(constraint)
    assert lock["requires-python"] == constraint


def test_renovate_does_not_pin_python_compatibility_floor() -> None:
    config = json.loads((ROOT / "renovate.json").read_text())
    rules = config["packageRules"]
    assert any(
        rule.get("matchManagers") == ["pep621"]
        and rule.get("matchDepTypes") == ["requires-python"]
        and rule.get("enabled") is False
        for rule in rules
    )
    assert config["rangeStrategy"] == "pin"
    assert config["minimumReleaseAge"] == "7 days"
