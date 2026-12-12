"""Exercise real child failures, exclusive claims and recoverable attempt counts."""

from __future__ import annotations

import base64
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from typing import cast

import pytest

from tools import document_run as runner
from tools import server_process
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

POSIX_ONLY = pytest.mark.skipif(
    os.name != "posix", reason="existing direct-child/persistence primitive is POSIX-only"
)


def _plan(tmp_path: Path) -> runner.RunPlan:
    executable = Path(sys.executable).resolve()
    source = tmp_path / "invented-source.txt"
    source.write_bytes(b"[Case ID] invented source")
    artifacts: list[runner.Artifact] = [
        {
            "id": name,
            "path": str(path),
            "bytes": path.stat().st_size,
            "sha256": sha256(path.read_bytes()).hexdigest(),
        }
        for name, path in [("python", executable), ("input", source)]
    ]
    return {
        "schema_version": "document-run-plan-1.0",
        "privacy_mode": "generated-synthetic-only",
        "run_id": "test-run",
        "artifacts": artifacts,
        "attempts": [
            {
                "id": "first",
                "argv": [str(executable), "-c", "print('[Case ID]')"],
                "environment": {},
                "timeout_seconds": 5,
                "output_limit_bytes": 4096,
            }
        ],
    }


def _root(tmp_path: Path) -> Path:
    root = (tmp_path / "runs").resolve()
    root.mkdir(mode=0o700)
    return root


def _read(path: Path) -> JsonObject:
    value: object = json.loads(path.read_bytes())
    return require_object(value, context="test receipt")


def _add(
    plan: runner.RunPlan, name: str, script: str, timeout: float = 5, limit: int = 4096
) -> None:
    plan["attempts"].append(
        {
            "id": name,
            "argv": [plan["artifacts"][0]["path"], "-c", script],
            "environment": {},
            "timeout_seconds": timeout,
            "output_limit_bytes": limit,
        }
    )


@pytest.mark.parametrize(
    ("duration", "reason"),
    [
        (4.0, None),
        (0, "duration_nonpositive"),
        (-1, "duration_nonpositive"),
        (float("inf"), "duration_nonfinite"),
        (float("-inf"), "duration_nonfinite"),
        (float("nan"), "duration_nonfinite"),
        (10**1000, "duration_nonfinite"),
        (5e-324, "throughput_nonfinite"),
        (True, "duration_not_numeric"),
        (None, "duration_not_numeric"),
        ("4", "duration_not_numeric"),
    ],
)
def test_timing_never_discards_completed_output(duration: object, reason: str | None) -> None:
    output = "Café 🩺".encode()
    result = runner.generation_measurement(output, generated_tokens=28, duration_seconds=duration)
    assert result["generation_status"] == "completed"
    assert base64.b64decode(result["output_base64"]) == output
    assert result["output_sha256"] == sha256(output).hexdigest()
    assert result["generated_tokens"] == 28
    assert result["timing_reason"] == reason
    assert result["tokens_per_second"] == (7 if reason is None else None)
    json.dumps(result, allow_nan=False)


def test_zero_token_completion_has_measured_zero_rate() -> None:
    result = runner.generation_measurement(b"", generated_tokens=0, duration_seconds=2)
    assert result["tokens_per_second"] == 0
    assert result["timing_reason"] is None


@pytest.mark.parametrize("count", [-1, True, 1.5, None, 1_000_000_001])
def test_invalid_generation_token_observations_reject(count: object) -> None:
    with pytest.raises(ValueError, match=r"^invalid generation observation$"):
        runner.generation_measurement(b"output", generated_tokens=count, duration_seconds=1)


def test_oversized_generation_output_rejects() -> None:
    with pytest.raises(ValueError, match=r"^invalid generation observation$"):
        runner.generation_measurement(b"x" * 1_048_577, generated_tokens=1, duration_seconds=1)


@POSIX_ONLY
def test_actual_process_outcomes_are_retained_and_cannot_repeat(tmp_path: Path) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    _add(plan, "nonzero", "import sys; print('retained failure'); sys.exit(3)")
    _add(plan, "timeout", "import time; print('prefix', flush=True); time.sleep(10)", timeout=0.2)
    _add(plan, "overflow", "print('x' * 100000)", limit=16)
    pin = fingerprint(plan)
    result = runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)
    assert [item["disposition"] for item in result["attempts"]] == [
        "captured",
        "failed",
        "timed_out",
        "output_limited",
    ]
    assert result["expected_attempts"] == 4
    assert result["all_results_retained"] is True
    assert all(item["execution_observed"] for item in result["attempts"])
    failure = require_object(
        _read(root / "test-run/nonzero.result.json")["capture"], context="capture"
    )
    assert base64.b64decode(cast("str", failure["raw_stdout_base64"])) == b"retained failure\n"
    assert failure["returncode"] == 3
    overflow = require_object(
        _read(root / "test-run/overflow.result.json")["capture"], context="capture"
    )
    assert overflow["stdout_bytes_retained"] == 16
    assert overflow["stdout_truncated"] is True
    assert overflow["stdout_sha256"] is None
    before = {p.name: p.read_bytes() for p in (root / "test-run").iterdir()}
    with pytest.raises(FileExistsError):
        runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)
    assert before == {p.name: p.read_bytes() for p in (root / "test-run").iterdir()}
    assert runner.inspect_document_run(root / "test-run", expected_plan_fingerprint=pin) == result
    assert result["network_isolation_verified"] is False
    assert result["hard_memory_limit_enforced"] is False


@POSIX_ONLY
def test_start_is_persisted_before_invocation_and_environment_is_explicit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    monkeypatch.setenv("RCAGENT_TEST_INHERITED", "do not inherit")
    plan["attempts"][0]["argv"][2] = "import os; print('RCAGENT_TEST_INHERITED' in os.environ)"
    plan["attempts"][0]["environment"] = {"PYTHONNOUSERSITE": "1"}
    actual = server_process.capture_child
    seen: list[object] = []

    def capture(
        argv: object, environment: object, **kwargs: object
    ) -> server_process.CaptureResult:
        assert (root / "test-run/plan.json").is_file()
        start = _read(root / "test-run/first.started.json")
        assert start["event"] == "attempt-started"
        assert start["ordinal"] == 0
        assert (root / "test-run/first.started.json").stat().st_mode & 0o777 == 0o600
        seen.append(environment)
        return actual(argv, environment, **kwargs)

    monkeypatch.setattr(server_process, "capture_child", capture)
    runner.run_document_batch(plan, expected_plan_fingerprint=fingerprint(plan), output_root=root)
    assert seen == [{"PYTHONNOUSERSITE": "1"}]
    capture_result = require_object(
        _read(root / "test-run/first.result.json")["capture"], context="capture"
    )
    assert base64.b64decode(cast("str", capture_result["raw_stdout_base64"])) == b"False\n"


@POSIX_ONLY
def test_changed_artifact_is_accounted_without_invocation(tmp_path: Path) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    _add(plan, "second", "raise RuntimeError('must not execute')")
    Path(plan["artifacts"][1]["path"]).write_bytes(b"different")
    result = runner.run_document_batch(
        plan, expected_plan_fingerprint=fingerprint(plan), output_root=root
    )
    assert [item["disposition"] for item in result["attempts"]] == ["not_invoked", "not_attempted"]
    assert all(item["execution_observed"] is False for item in result["attempts"])
    assert result["all_results_retained"] is False


@POSIX_ONLY
@pytest.mark.parametrize("interrupted", [False, True])
def test_capture_exception_retains_unknown_outcome_and_remaining_denominator(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, interrupted: bool
) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    _add(plan, "second", "print('not executed')")

    def capture(*_args: object, **_kwargs: object) -> server_process.CaptureResult:
        if interrupted:
            raise KeyboardInterrupt
        raise RuntimeError("sensitive exception detail must not enter receipt")

    monkeypatch.setattr(server_process, "capture_child", capture)
    pin = fingerprint(plan)
    if interrupted:
        with pytest.raises(KeyboardInterrupt):
            runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)
    else:
        runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)
    result = runner.inspect_document_run(root / "test-run", expected_plan_fingerprint=pin)
    assert [item["disposition"] for item in result["attempts"]] == [
        "outcome_unknown",
        "not_attempted",
    ]
    assert result["attempts"][0]["execution_observed"] is None
    assert "sensitive exception" not in (root / "test-run/first.result.json").read_text()


@POSIX_ONLY
def test_result_storage_failure_is_inspectable_but_never_retried(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    actual = runner.write_result_exclusively

    def write(path: Path, parent: tuple[int, int], value: JsonObject) -> None:
        if path.name.endswith(".result.json"):
            raise OSError("simulated full disk")
        actual(path, parent, value)

    monkeypatch.setattr(runner, "write_result_exclusively", write)
    pin = fingerprint(plan)
    with pytest.raises(OSError, match=r"^simulated full disk$"):
        runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)
    inspection = runner.inspect_document_run(root / "test-run", expected_plan_fingerprint=pin)
    assert inspection["attempts"][0]["disposition"] == "outcome_unknown"
    with pytest.raises(FileExistsError):
        runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)


@POSIX_ONLY
@pytest.mark.parametrize("target", ["first.result.json", "first.started.json"])
def test_corrupt_record_stays_in_denominator(tmp_path: Path, target: str) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    pin = fingerprint(plan)
    runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)
    (root / "test-run" / target).write_bytes(b'{"partial":')
    result = runner.inspect_document_run(root / "test-run", expected_plan_fingerprint=pin)
    assert result["expected_attempts"] == 1
    assert result["attempts"][0]["disposition"] == "invalid_record"
    assert result["attempts"][0]["execution_observed"] is None
    assert result["all_results_retained"] is False


@POSIX_ONLY
def test_two_concurrent_callers_claim_one_run(tmp_path: Path) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    pin = fingerprint(plan)

    def invoke(_index: int) -> str:
        try:
            return runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)[
                "attempts"
            ][0]["disposition"]
        except FileExistsError:
            return "already_exists"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(invoke, range(2)))
    assert sorted(results) == ["already_exists", "captured"]


def _set(value: object, path: tuple[str | int, ...], replacement: object) -> None:
    owner = value
    for key in path[:-1]:
        if isinstance(key, int):
            if not is_array(owner):
                raise ValueError("test needs array")
            owner = owner[key]
        else:
            owner = require_object(owner, context="path")[key]
    last = path[-1]
    if isinstance(last, int):
        if not is_array(owner):
            raise ValueError("test needs array")
        owner[last] = replacement
    else:
        require_object(owner, context="path")[last] = replacement


PLAN_MUTATIONS: list[tuple[tuple[str | int, ...], object]] = [
    (("schema_version",), "wrong"),
    (("privacy_mode",), "clinical"),
    (("run_id",), "../escape"),
    (("run_id",), ""),
    (("extra",), True),
    (("artifacts",), []),
    (("attempts",), []),
    (("attempts",), {}),
    (("artifacts", 0, "id"), "input"),
    (("artifacts", 0, "sha256"), "Z" * 64),
    (("artifacts", 0, "path"), "relative/python"),
    (("artifacts", 0, "bytes"), True),
    (("artifacts", 0, "bytes"), 0),
    (("artifacts", 0, "bytes"), runner.MAX_ARTIFACT_BYTES + 1),
    (("attempts", 0, "argv"), []),
    (("attempts", 0, "argv"), ["/unbound"]),
    (("attempts", 0, "argv", 1), "nul\0arg"),
    (("attempts", 0, "environment"), []),
    (("attempts", 0, "environment"), {"bad=key": "value"}),
    (("attempts", 0, "environment"), {"good": True}),
    (("attempts", 0, "timeout_seconds"), 0),
    (("attempts", 0, "timeout_seconds"), 121),
    (("attempts", 0, "timeout_seconds"), True),
    (("attempts", 0, "timeout_seconds"), float("inf")),
    (("attempts", 0, "output_limit_bytes"), 0),
    (("attempts", 0, "output_limit_bytes"), 1_048_577),
]


@POSIX_ONLY
@pytest.mark.parametrize(("path", "replacement"), PLAN_MUTATIONS)
def test_invalid_plan_has_no_persistent_effect(
    tmp_path: Path, path: tuple[str | int, ...], replacement: object
) -> None:
    original, root = _plan(tmp_path), _root(tmp_path)
    value: object = deepcopy(original)
    _set(value, path, replacement)
    try:
        pin = fingerprint(value)
    except ValueError:
        pin = fingerprint(original)
    with pytest.raises(ValueError, match=f"^{runner.ERROR}$"):
        runner.run_document_batch(value, expected_plan_fingerprint=pin, output_root=root)
    assert list(root.iterdir()) == []


@POSIX_ONLY
def test_duplicate_attempt_and_stale_plan_pins_reject(tmp_path: Path) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    pin = fingerprint(plan)
    plan["attempts"].append(deepcopy(plan["attempts"][0]))
    with pytest.raises(ValueError, match=f"^{runner.ERROR}$"):
        runner.run_document_batch(
            plan, expected_plan_fingerprint=fingerprint(plan), output_root=root
        )
    plan["attempts"].pop()
    plan["attempts"][0]["argv"][2] = "print('changed')"
    with pytest.raises(ValueError, match=f"^{runner.ERROR}$"):
        runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)


def test_unsupported_platform_refuses_before_creating_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(server_process, "POSIX", False)
    with pytest.raises(ValueError, match=r"^unsupported document run platform$"):
        runner.run_document_batch({}, expected_plan_fingerprint="", output_root=tmp_path)


@POSIX_ONLY
def test_shared_or_symlinked_output_root_rejects(tmp_path: Path) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    pin = fingerprint(plan)
    root.chmod(0o755)
    with pytest.raises(ValueError, match=r"^unsafe_session_directory$"):
        runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)
    root.chmod(0o700)
    link = tmp_path / "link"
    link.symlink_to(root, target_is_directory=True)
    with pytest.raises(ValueError, match=r"^unsafe_session_directory$"):
        runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=link)


RESULT_MUTATIONS: list[tuple[tuple[str | int, ...], object]] = [
    (("disposition",), []),
    (("disposition",), {}),
    (("capture",), None),
    (("execution_observed",), False),
    (("capture", "raw_stdout_base64"), "%invalid%"),
    (("capture", "stdout_retained_sha256"), "0" * 64),
    (("capture", "stdout_bytes_retained"), 999),
    (("capture", "stdout_complete"), False),
    (("capture", "returncode"), 17),
    (("capture", "status"), "capture_failed"),
    (("error",), "nonzero_exit"),
]


@POSIX_ONLY
@pytest.mark.parametrize(("path", "replacement"), RESULT_MUTATIONS)
def test_hash_rebound_inconsistent_result_is_invalid(
    tmp_path: Path, path: tuple[str | int, ...], replacement: object
) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    pin = fingerprint(plan)
    runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)
    destination = root / "test-run/first.result.json"
    result = _read(destination)
    _set(result, path, replacement)
    result["result_fingerprint"] = fingerprint(
        {key: value for key, value in result.items() if key != "result_fingerprint"}
    )
    destination.write_text(json.dumps(result) + "\n")
    observed = runner.inspect_document_run(root / "test-run", expected_plan_fingerprint=pin)
    assert observed["attempts"][0]["disposition"] == "invalid_record"
    assert observed["all_results_retained"] is False


@POSIX_ONLY
def test_false_is_not_start_ordinal_zero(tmp_path: Path) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    pin = fingerprint(plan)
    runner.run_document_batch(plan, expected_plan_fingerprint=pin, output_root=root)
    path = root / "test-run/first.started.json"
    value = _read(path)
    value["ordinal"] = False
    path.write_text(json.dumps(value) + "\n")
    assert (
        runner.inspect_document_run(root / "test-run", expected_plan_fingerprint=pin)["attempts"][
            0
        ]["disposition"]
        == "invalid_record"
    )


@POSIX_ONLY
def test_serialized_plan_limit_precedes_directory_creation(tmp_path: Path) -> None:
    plan, root = _plan(tmp_path), _root(tmp_path)
    plan["attempts"][0]["argv"] = [plan["artifacts"][0]["path"], *(["x" * 4096] * 63)]
    second = deepcopy(plan["attempts"][0])
    second["id"] = "second"
    plan["attempts"].append(second)
    with pytest.raises(ValueError, match=f"^{runner.ERROR}$"):
        runner.run_document_batch(
            plan, expected_plan_fingerprint=fingerprint(plan), output_root=root
        )
    assert list(root.iterdir()) == []


def test_custom_duration_type_is_not_called() -> None:
    calls: list[str] = []

    class AlteredType(type):
        def __eq__(cls, other: object) -> bool:
            calls.append("type-equality")
            return other is int

    class AlteredNumber(int, metaclass=AlteredType):
        __slots__ = ()

        def __float__(self) -> float:
            calls.append("float")
            return 1.0

    observed = runner.generation_measurement(
        b"output", generated_tokens=1, duration_seconds=AlteredNumber(4)
    )
    assert observed["timing_reason"] == "duration_not_numeric"
    assert observed["tokens_per_second"] is None
    assert calls == []
