from __future__ import annotations

import json
from http.client import HTTPMessage
from io import BytesIO
from pathlib import Path
from types import TracebackType
from typing import NoReturn, Self
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request

import pytest

from tools import check_skill_drift as drift
from tools.check_skill_drift import Opener, check_drift, main


@pytest.fixture(autouse=True)
def _isolate_job_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """Synthetic request tests never consume an ambient credential."""
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)


def _baseline(path: Path) -> Path:
    path.write_text(
        json.dumps(
            {
                "upstream_revision": "expected",
                "sources": ["https://agentskills.io/specification"],
            }
        ),
        encoding="utf-8",
    )
    return path


class _Response:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_value: BaseException | None,
        _traceback: TracebackType | None,
    ) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


def test_offline_mode_cannot_claim_current(tmp_path: Path) -> None:
    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), offline=True)
    assert code == 0
    assert receipt["status"] == "offline_not_current"
    assert receipt["current_conformance"] is False


def test_matching_live_revision_is_current(tmp_path: Path) -> None:
    def opener(_request: Request, *, timeout: float) -> _Response:
        return _Response({"sha": "expected"})

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), opener=opener)
    assert code == 0
    assert receipt["status"] == "current"
    assert receipt["current_conformance"] is True


def _changed_opener(paths: list[str]) -> Opener:
    def opener(request: Request, *, timeout: float) -> _Response:
        if "/commits/main" in request.full_url:
            return _Response({"sha": "changed"})
        return _Response({"status": "ahead", "files": [{"filename": path} for path in paths]})

    return opener


def test_changed_revision_requires_normative_review(tmp_path: Path) -> None:

    code, receipt = check_drift(
        _baseline(tmp_path / "baseline.json"),
        opener=_changed_opener(["docs/specification.mdx"]),
    )
    assert code == 1
    assert receipt["status"] == "normative_review_required"
    assert receipt["current_conformance"] is False


def test_validator_change_requires_normative_review(tmp_path: Path) -> None:
    code, receipt = check_drift(
        _baseline(tmp_path / "baseline.json"),
        opener=_changed_opener(["skills-ref/src/skills_ref/validator.py"]),
    )
    assert code == 1
    assert receipt["status"] == "normative_review_required"


def test_guidance_change_is_advisory(tmp_path: Path) -> None:
    code, receipt = check_drift(
        _baseline(tmp_path / "baseline.json"),
        opener=_changed_opener(["docs/skill-creation/best-practices.mdx"]),
    )
    assert code == 0
    assert receipt["status"] == "guidance_review_advised"
    assert receipt["current_conformance"] is True


def test_unrelated_change_does_not_block_conformance(tmp_path: Path) -> None:
    code, receipt = check_drift(
        _baseline(tmp_path / "baseline.json"),
        opener=_changed_opener(["docs/client-showcase.mdx"]),
    )
    assert code == 0
    assert receipt["status"] == "upstream_change_irrelevant"
    assert receipt["current_conformance"] is True


def test_compare_failure_is_upstream_unavailable(tmp_path: Path) -> None:
    def opener(request: Request, *, timeout: float) -> _Response:
        if "/commits/main" in request.full_url:
            return _Response({"sha": "changed"})
        raise OSError("comparison unavailable")

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), opener=opener)
    assert code == 2
    assert receipt["status"] == "upstream_unavailable"


def test_upstream_failure_is_not_specification_failure(tmp_path: Path) -> None:
    def opener(_request: Request, *, timeout: float) -> NoReturn:
        raise OSError("network unavailable")

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), opener=opener)
    assert code == 2
    assert receipt["status"] == "upstream_unavailable"
    assert receipt["current_conformance"] is False


def test_cli_writes_honest_offline_receipt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    baseline = _baseline(tmp_path / "baseline.json")
    output = tmp_path / "receipt.json"
    monkeypatch.setattr(
        "sys.argv",
        [
            "check_skill_drift",
            "--baseline",
            str(baseline),
            "--offline",
            "--output",
            str(output),
        ],
    )
    assert main() == 0
    receipt = json.loads(output.read_text(encoding="utf-8"))
    assert receipt["status"] == "offline_not_current"
    assert receipt["current_conformance"] is False


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "ahead", "files": [None]},
        {"status": "ahead", "files": [{"filename": ""}]},
        {"status": "ahead", "files": [{"filename": "other", "previous_filename": None}]},
        {"status": "ahead", "files": "not-a-list"},
        {"status": "diverged", "files": []},
        {"files": []},
        {"status": "ahead", "files": [{"filename": "unrelated"}] * 300},
    ],
)
def test_incomplete_or_untrusted_comparison_never_passes(tmp_path: Path, payload: object) -> None:
    def opener(request: Request, *, timeout: float) -> _Response:
        return _Response({"sha": "changed"} if "/commits/main" in request.full_url else payload)

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), opener=opener)
    assert code == 2
    assert receipt["current_conformance"] is False


def test_renaming_normative_file_is_not_irrelevant(tmp_path: Path) -> None:
    def opener(request: Request, *, timeout: float) -> _Response:
        return _Response(
            {"sha": "changed"}
            if "/commits/main" in request.full_url
            else {
                "status": "ahead",
                "files": [
                    {
                        "filename": "elsewhere/spec.mdx",
                        "previous_filename": "docs/specification.mdx",
                    }
                ],
            }
        )

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), opener=opener)
    assert code == 1
    assert receipt["status"] == "normative_review_required"


@pytest.mark.parametrize("payload", [None, {}, {"upstream_revision": "x", "sources": []}])
def test_invalid_baseline_has_failed_receipt(tmp_path: Path, payload: object) -> None:
    path = tmp_path / "baseline.json"
    path.write_text(json.dumps(payload))
    code, receipt = check_drift(path, offline=True)
    assert code == 2
    assert receipt["current_conformance"] is False


@pytest.mark.parametrize("revision", [None, [], 0, ""])
def test_malformed_upstream_revision_fails_closed(tmp_path: Path, revision: object) -> None:
    def opener(_request: Request, *, timeout: float) -> _Response:
        return _Response({"sha": revision})

    code, receipt = check_drift(
        _baseline(tmp_path / "baseline.json"),
        opener=opener,
    )
    assert code == 2
    assert receipt["status"] == "upstream_unavailable"
    assert receipt["current_conformance"] is False


def test_cli_prints_failed_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        "sys.argv", ["check_skill_drift", "--baseline", str(tmp_path / "missing.json"), "--offline"]
    )
    assert main() == 2
    assert json.loads(capsys.readouterr().out)["status"] == "baseline_invalid"


@pytest.mark.parametrize("token", [None, ""])
def test_absent_or_empty_token_preserves_unauthenticated_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, token: str | None
) -> None:
    if token is not None:
        monkeypatch.setenv("GITHUB_TOKEN", token)
    calls: list[str] = []

    def opener(request: Request, *, timeout: float) -> _Response:
        calls.append(request.full_url)
        assert request.get_header("Authorization") is None
        assert request.get_header("Accept") == "application/vnd.github+json"
        assert request.get_header("User-agent") == "rca-workbench"
        assert timeout == 30
        return _Response({"sha": "expected"})

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), opener=opener)
    assert code == 0
    assert receipt["current_conformance"] is True
    assert calls == [drift.UPSTREAM_API]


def test_job_token_authenticates_both_fixed_requests_without_entering_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = "synthetic-job-token-for-contract-only"
    monkeypatch.setenv("GITHUB_TOKEN", token)
    calls: list[str] = []

    def opener(request: Request, *, timeout: float) -> _Response:
        calls.append(request.full_url)
        assert request.get_header("Authorization") == "Bearer " + token
        assert "Authorization" not in request.headers
        assert dict(request.header_items())["Authorization"] == "Bearer " + token
        assert timeout == 30
        if request.full_url == drift.UPSTREAM_API:
            return _Response({"sha": "changed"})
        return _Response({"status": "ahead", "files": [{"filename": "README.md"}]})

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), opener=opener)
    assert code == 0
    assert receipt["status"] == "upstream_change_irrelevant"
    assert calls == [drift.UPSTREAM_API, drift.COMPARE_API.format(base="expected", head="changed")]
    assert token not in json.dumps(receipt)
    assert "Authorization" not in json.dumps(receipt)


@pytest.mark.parametrize(
    "url",
    [
        "http://api.github.com/repos/agentskills/agentskills/commits/main",
        "https://example.invalid/repos/agentskills/agentskills/commits/main",
        "https://api.github.com.example.invalid/repos/agentskills/agentskills/commits/main",
        "https://api.github.com:443/repos/agentskills/agentskills/commits/main",
        "https://synthetic-user@api.github.com/repos/agentskills/agentskills/commits/main",
    ],
)
def test_job_token_is_not_consumed_for_other_schemes_or_authorities(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    # An invalid synthetic token also demonstrates that this branch does not validate/use it.
    monkeypatch.setenv("GITHUB_TOKEN", "synthetic token with spaces")
    monkeypatch.setattr(drift, "UPSTREAM_API", url)

    def opener(request: Request, *, timeout: float) -> _Response:
        assert request.full_url == url
        assert request.get_header("Authorization") is None
        return _Response({"sha": "expected"})

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), opener=opener)
    assert code == 0
    assert receipt["status"] == "current"


@pytest.mark.parametrize(
    "target",
    [
        "https://api.github.com/repos/agentskills/agentskills/commits/redirected",
        "https://example.invalid/redirected",
    ],
)
def test_standard_redirected_request_omits_job_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, target: str
) -> None:
    token = "synthetic-job-token-for-redirect-contract"
    monkeypatch.setenv("GITHUB_TOKEN", token)

    def opener(request: Request, *, timeout: float) -> _Response:
        assert request.get_header("Authorization") == "Bearer " + token
        redirected = HTTPRedirectHandler().redirect_request(
            request, BytesIO(), 302, "Found", HTTPMessage(), target
        )
        assert redirected is not None
        assert redirected.full_url == target
        assert redirected.get_header("Authorization") is None
        assert "Authorization" not in dict(redirected.header_items())
        assert redirected.get_header("Accept") == "application/vnd.github+json"
        return _Response({"sha": "expected"})

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), opener=opener)
    assert code == 0
    assert token not in json.dumps(receipt)


@pytest.mark.parametrize(
    "token",
    [
        "synthetic token",
        "synthetic\ntoken",
        "synthetic\rtoken",
        "synthetic\x7ftoken",
        "syntheticé-token",
    ],
)
def test_malformed_job_token_fails_before_transport_without_echoing_its_value(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, token: str
) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", token)

    def opener(_request: Request, *, timeout: float) -> NoReturn:
        raise AssertionError("malformed job token must fail before transport")

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), opener=opener)
    assert code == 2
    assert receipt["status"] == "upstream_unavailable"
    assert receipt["current_conformance"] is False
    assert receipt["message"] == "GITHUB_TOKEN must contain only non-whitespace printable ASCII."
    assert token not in json.dumps(receipt, ensure_ascii=False)


@pytest.mark.parametrize("fail_compare", [False, True])
def test_authenticated_http_failure_remains_unavailable_without_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, fail_compare: bool
) -> None:
    token = "synthetic-job-token-for-failed-request"
    monkeypatch.setenv("GITHUB_TOKEN", token)
    calls: list[str] = []

    def opener(request: Request, *, timeout: float) -> _Response:
        calls.append(request.full_url)
        assert request.get_header("Authorization") == "Bearer " + token
        if fail_compare and request.full_url == drift.UPSTREAM_API:
            return _Response({"sha": "changed"})
        raise HTTPError(request.full_url, 403, "rate limit exceeded", HTTPMessage(), None)

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), opener=opener)
    assert code == 2
    assert receipt["status"] == "upstream_unavailable"
    assert receipt["current_conformance"] is False
    assert len(calls) == (2 if fail_compare else 1)
    expected_message = "HTTP Error 403: rate limit exceeded"
    if fail_compare:
        expected_message = "Unable to classify upstream changes: " + expected_message
    assert receipt["message"] == expected_message
    assert token not in json.dumps(receipt)


def test_offline_mode_does_not_consume_a_supplied_job_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "synthetic token with spaces")

    def opener(_request: Request, *, timeout: float) -> NoReturn:
        raise AssertionError("offline mode must not open an upstream request")

    code, receipt = check_drift(_baseline(tmp_path / "baseline.json"), offline=True, opener=opener)
    assert code == 0
    assert receipt["status"] == "offline_not_current"
    assert receipt["current_conformance"] is False
