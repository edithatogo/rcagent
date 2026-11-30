
from quality.documentation_preview import commands


def test_reviewed_documentation_uses_native_repository_checks() -> None:
    result = commands("docs", "a" * 40, "b" * 40)
    assert result[0] == ("git", "diff", "--check", "a" * 40, "b" * 40, "--")
    assert {command[2] for command in result[1:]} == {"tools.check_gremlins", "tools.validate_repository", "pytest"}
    assert "tests/test_validate_repository.py" in result[-1]


def test_unclassified_scope_requires_original_full_validation() -> None:
    for route in ("full", "shadow", "unknown"):
        assert commands(route, "a" * 40, "b" * 40)[0][2:] == ("tools.full_validation",)
