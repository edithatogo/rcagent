"""No-overwrite synthetic process runs using the existing bounded child capture.

Plans and starts are persisted before invocation. Existing run identities are
never resumed or retried. This is single-owner local evidence, not a sandbox,
tamper-resistant ledger, model qualification or global exactly-once execution.
Raw argv, environment and child streams require review before publication.
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import stat
from collections.abc import Mapping
from pathlib import Path
from typing import Literal, NoReturn, TypedDict, cast

from tools import server_process
from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, require_object
from tools.prospective_observation_admission import read_owned_receipt
from tools.prospective_server_session import private_directory_identity
from tools.prospective_study_controller import sync_private_directory, write_result_exclusively

MAX_ATTEMPTS = 16
MAX_ARTIFACT_BYTES = 8 * 1024**3
MAX_RECORD_BYTES = 4 * 1024**2
MAX_PLAN_BYTES = 262_144
ERROR = "invalid synthetic document run plan"
_ID = re.compile(r"[a-z][a-z0-9-]{0,63}")
_SHA = re.compile(r"[0-9a-f]{64}")


class Artifact(TypedDict):
    id: str
    path: str
    sha256: str
    bytes: int


class Attempt(TypedDict):
    id: str
    argv: list[str]
    environment: dict[str, str]
    timeout_seconds: float
    output_limit_bytes: int


class RunPlan(TypedDict):
    schema_version: Literal["document-run-plan-1.0"]
    privacy_mode: Literal["generated-synthetic-only"]
    run_id: str
    artifacts: list[Artifact]
    attempts: list[Attempt]


class GenerationMeasurement(TypedDict):
    generation_status: Literal["completed"]
    output_base64: str
    output_sha256: str
    output_bytes: int
    generated_tokens: int
    duration_seconds: float | None
    tokens_per_second: float | None
    timing_reason: str | None


class AttemptDisposition(TypedDict):
    attempt_id: str
    disposition: str
    execution_observed: bool | None
    result_sha256: str | None


class RunInspection(TypedDict):
    schema_version: Literal["document-run-inspection-1.0"]
    run_id: str
    plan_fingerprint: str
    expected_attempts: int
    attempts: list[AttemptDisposition]
    all_results_retained: bool
    model_identity_verified: Literal[False]
    network_isolation_verified: Literal[False]
    descendant_containment_verified: Literal[False]
    hard_memory_limit_enforced: Literal[False]
    clinical_qualification: Literal["none"]


def generation_measurement(
    output: bytes, *, generated_tokens: object, duration_seconds: object
) -> GenerationMeasurement:
    """Retain completed generation bytes even when its timing is unusable.

    Completion and the token count are caller observations, not authenticated
    inference. This helper never changes them to a failure merely for a bad rate.
    """
    if (
        type(output) is not bytes
        or len(output) > 1_048_576
        or type(generated_tokens) is not int
        or not 0 <= generated_tokens <= 1_000_000_000
    ):
        raise ValueError("invalid generation observation")
    duration: float | None = None
    rate: float | None = None
    reason: str | None = None
    duration_kind = type(duration_seconds)
    if (duration_kind is not int and duration_kind is not float) or not isinstance(
        duration_seconds, (int, float)
    ):
        reason = "duration_not_numeric"
    else:
        try:
            duration = float(duration_seconds)
        except OverflowError:
            reason = "duration_nonfinite"
        if duration is not None:
            if not math.isfinite(duration):
                duration, reason = None, "duration_nonfinite"
            elif duration <= 0:
                reason = "duration_nonpositive"
            else:
                rate = generated_tokens / duration
                if not math.isfinite(rate):
                    rate, reason = None, "throughput_nonfinite"
    return {
        "generation_status": "completed",
        "output_base64": base64.b64encode(output).decode("ascii"),
        "output_sha256": hashlib.sha256(output).hexdigest(),
        "output_bytes": len(output),
        "generated_tokens": generated_tokens,
        "duration_seconds": duration,
        "tokens_per_second": rate,
        "timing_reason": reason,
    }


def _fields(value: object, keys: set[str]) -> JsonObject:
    kind = type(value)
    if kind is not dict:
        raise ValueError(ERROR)
    row = require_object(value, context="run object")
    if any(type(key) is not str for key in row) or set(row) != keys:
        raise ValueError(ERROR)
    return row


def _text(value: object, limit: int = 4096) -> str:
    if type(value) is not str or not value or len(value.encode("utf-8")) > limit or "\0" in value:
        raise ValueError(ERROR)
    return value


def _identity(value: object) -> str:
    value = _text(value, 64)
    if _ID.fullmatch(value) is None:
        raise ValueError(ERROR)
    return value


def _path(value: object) -> str:
    value = _text(value)
    path = Path(value)
    if not path.is_absolute() or ".." in path.parts or str(path) != value:
        raise ValueError(ERROR)
    return value


def _integer(value: object, maximum: int) -> int:
    if type(value) is not int or not 0 < value <= maximum:
        raise ValueError(ERROR)
    return value


def _rows(value: object, maximum: int) -> list[object]:
    kind = type(value)
    if kind is not list or not is_array(value) or not 0 < len(value) <= maximum:
        raise ValueError(ERROR)
    return value


def _artifact(value: object) -> Artifact:
    row = _fields(value, {"id", "path", "sha256", "bytes"})
    digest = _text(row["sha256"], 64)
    if _SHA.fullmatch(digest) is None:
        raise ValueError(ERROR)
    return {
        "id": _identity(row["id"]),
        "path": _path(row["path"]),
        "sha256": digest,
        "bytes": _integer(row["bytes"], MAX_ARTIFACT_BYTES),
    }


def _attempt(value: object, paths: set[str]) -> Attempt:
    row = _fields(value, {"id", "argv", "environment", "timeout_seconds", "output_limit_bytes"})
    argv = [_text(item) for item in _rows(row["argv"], 64)]
    if _path(argv[0]) not in paths:
        raise ValueError(ERROR)
    environment_kind = type(row["environment"])
    if environment_kind is not dict:
        raise ValueError(ERROR)
    environment = require_object(row["environment"], context="environment")
    if len(environment) > 32:
        raise ValueError(ERROR)
    env: dict[str, str] = {}
    for key, item in environment.items():
        key = _text(key, 128)
        if "=" in key:
            raise ValueError(ERROR)
        env[key] = _text(item)
    timeout = row["timeout_seconds"]
    timeout_kind = type(timeout)
    if (
        (timeout_kind is not int and timeout_kind is not float)
        or not isinstance(timeout, (int, float))
        or not 0 < timeout <= 120
    ):
        raise ValueError(ERROR)
    return {
        "id": _identity(row["id"]),
        "argv": argv,
        "environment": env,
        "timeout_seconds": timeout,
        "output_limit_bytes": _integer(row["output_limit_bytes"], 1_048_576),
    }


def _plan(value: object, expected: object) -> RunPlan:
    row = _fields(value, {"schema_version", "privacy_mode", "run_id", "artifacts", "attempts"})
    if (
        _text(row["schema_version"]) != "document-run-plan-1.0"
        or _text(row["privacy_mode"]) != "generated-synthetic-only"
    ):
        raise ValueError(ERROR)
    artifacts = [_artifact(item) for item in _rows(row["artifacts"], 64)]
    paths = {item["path"] for item in artifacts}
    if (
        len(paths) != len(artifacts)
        or len({item["id"] for item in artifacts}) != len(artifacts)
        or sum(item["bytes"] for item in artifacts) > MAX_ARTIFACT_BYTES
    ):
        raise ValueError(ERROR)
    attempts = [_attempt(item, paths) for item in _rows(row["attempts"], MAX_ATTEMPTS)]
    if len({item["id"] for item in attempts}) != len(attempts):
        raise ValueError(ERROR)
    plan: RunPlan = {
        "schema_version": "document-run-plan-1.0",
        "privacy_mode": "generated-synthetic-only",
        "run_id": _identity(row["run_id"]),
        "artifacts": artifacts,
        "attempts": attempts,
    }
    # The supplied exact primitives have been checked before hashing. Preserve
    # numeric representation in the external pin (10 and 10.0 are different).
    if (
        len(canonical_bytes(row)) + 1 > MAX_PLAN_BYTES
        or type(expected) is not str
        or fingerprint(row) != expected
    ):
        raise ValueError(ERROR)
    return plan


def _verify_artifacts(plan: RunPlan) -> None:
    for item in plan["artifacts"]:
        path = Path(item["path"])
        if path.resolve(strict=True) != path or not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError("artifact identity changed")
        before = path.stat()
        if before.st_size != item["bytes"]:
            raise ValueError("artifact identity changed")
        digest = hashlib.sha256()
        count = 0
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            for chunk in iter(lambda: stream.read(1_048_576), b""):
                count += len(chunk)
                if count > item["bytes"]:
                    raise ValueError("artifact identity changed")
                digest.update(chunk)
            closed = os.fstat(stream.fileno())
        after = path.stat()
        signatures = {
            (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns) for s in (before, opened, closed, after)
        }
        if len(signatures) != 1 or count != item["bytes"] or digest.hexdigest() != item["sha256"]:
            raise ValueError("artifact identity changed")


def _unique(pairs: list[tuple[str, object]]) -> JsonObject:
    result: JsonObject = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate receipt field")
        result[key] = value
    return result


def _nonfinite(_value: str) -> NoReturn:
    raise ValueError("nonfinite receipt")


def _read(path: Path, parent: tuple[int, int]) -> JsonObject:
    raw, _identity = read_owned_receipt(path, parent, MAX_RECORD_BYTES)
    value: object = json.loads(raw, object_pairs_hook=_unique, parse_constant=_nonfinite)
    return require_object(value, context="run receipt")


def _start(plan_pin: str, attempt: Attempt, ordinal: int) -> JsonObject:
    return {
        "event": "attempt-started",
        "plan_fingerprint": plan_pin,
        "attempt_id": attempt["id"],
        "ordinal": ordinal,
    }


def _write(path: Path, parent: tuple[int, int], value: Mapping[str, object]) -> None:
    write_result_exclusively(path, parent, value)
    sync_private_directory(path.parent, parent)


def _check_stream(capture: JsonObject, name: str, limit: int) -> None:
    encoded = capture.get(f"raw_{name}_base64")
    if type(encoded) is not str or len(encoded) > 4 * ((limit + 2) // 3):
        raise ValueError("invalid captured stream")
    raw = base64.b64decode(encoded, validate=True)
    retained = capture.get(f"{name}_bytes_retained")
    observed = capture.get(f"{name}_bytes_observed")
    complete, truncated = capture.get(f"{name}_complete"), capture.get(f"{name}_truncated")
    digest = hashlib.sha256(raw).hexdigest()
    if (
        type(retained) is not int
        or type(observed) is not int
        or not 0 <= retained == len(raw) <= limit
        or not retained <= observed <= limit + 1
        or type(complete) is not bool
        or type(truncated) is not bool
        or capture.get(f"{name}_retained_sha256") != digest
        or capture.get(f"{name}_sha256") != (digest if complete else None)
        or (
            complete
            and (
                truncated
                or observed != retained
                or capture.get("reaped") is not True
                or capture.get("cleanup_errors") != []
            )
        )
    ):
        raise ValueError("invalid captured stream")


def _result_state(result: JsonObject, attempt: Attempt) -> tuple[str, bool | None]:
    disposition, executed = result.get("disposition"), result.get("execution_observed")
    if (
        type(disposition) is not str
        or disposition
        not in {
            "captured",
            "failed",
            "timed_out",
            "output_limited",
            "not_invoked",
            "outcome_unknown",
        }
        or (type(executed) is not bool and executed is not None)
    ):
        raise ValueError("invalid result state")
    if disposition in {"not_invoked", "outcome_unknown"}:
        expected_execution = False if disposition == "not_invoked" else None
        errors = (
            {"artifact_verification_failed"}
            if disposition == "not_invoked"
            else {"capture_exception", "interrupted"}
        )
        error = result.get("error")
        if (
            result.get("capture") is not None
            or executed is not expected_execution
            or type(error) is not str
            or error not in errors
        ):
            raise ValueError("inconsistent unobserved result")
        return disposition, executed
    capture = require_object(result.get("capture"), context="captured result")
    if type(executed) is not bool or capture.get("execution_observed") is not executed:
        raise ValueError("inconsistent execution observation")
    for name in ("stdout", "stderr"):
        _check_stream(capture, name, attempt["output_limit_bytes"])
    error = capture.get("error")
    if type(error) is not str or result.get("error") != error:
        raise ValueError("inconsistent capture error")
    if disposition == "captured":
        if (
            executed is not True
            or capture.get("status") != "process_captured"
            or error != "none"
            or type(capture.get("returncode")) is not int
            or capture.get("returncode") != 0
            or capture.get("reaped") is not True
            or capture.get("cleanup_errors") != []
            or capture.get("stdout_complete") is not True
            or capture.get("stderr_complete") is not True
        ):
            raise ValueError("inconsistent completed capture")
    elif capture.get("status") != "capture_failed" or error == "none":
        raise ValueError("inconsistent failed capture")
    elif (
        (disposition == "timed_out" and error != "deadline_exceeded")
        or (
            disposition == "output_limited"
            and (
                error != "output_limit_exceeded"
                or not executed
                or not (
                    capture.get("stdout_truncated") is True
                    or capture.get("stderr_truncated") is True
                )
            )
        )
        or (disposition == "failed" and error in {"deadline_exceeded", "output_limit_exceeded"})
    ):
        raise ValueError("inconsistent failure disposition")
    return disposition, executed


def inspect_document_run(directory: Path, *, expected_plan_fingerprint: object) -> RunInspection:
    """Read a complete denominator, including crash/partial-file dispositions.

    No source artifacts or child processes are opened by inspection. It does not
    resume execution. An externally held plan pin detects a substituted plan;
    same-owner changes and recomputed result hashes remain outside attestation.
    """
    parent = private_directory_identity(directory)
    plan = _plan(_read(directory / "plan.json", parent), expected_plan_fingerprint)
    pin = cast("str", expected_plan_fingerprint)
    attempts: list[AttemptDisposition] = []
    for ordinal, attempt in enumerate(plan["attempts"]):
        start_path = directory / f"{attempt['id']}.started.json"
        result_path = directory / f"{attempt['id']}.result.json"
        disposition = "not_attempted"
        executed: bool | None = False
        digest: str | None = None
        if (
            start_path.exists()
            or start_path.is_symlink()
            or result_path.exists()
            or result_path.is_symlink()
        ):
            disposition, executed = "outcome_unknown", None
            try:
                if fingerprint(_read(start_path, parent)) != fingerprint(
                    _start(pin, attempt, ordinal)
                ):
                    raise ValueError("start identity changed")
                if result_path.exists() or result_path.is_symlink():
                    result = _read(result_path, parent)
                    unsigned = {k: v for k, v in result.items() if k != "result_fingerprint"}
                    if (
                        result.get("result_fingerprint") != fingerprint(unsigned)
                        or result.get("plan_fingerprint") != pin
                        or result.get("start_fingerprint")
                        != fingerprint(_start(pin, attempt, ordinal))
                        or result.get("attempt_id") != attempt["id"]
                    ):
                        raise ValueError("result identity changed")
                    disposition, executed = _result_state(result, attempt)
                    digest = cast("str", result["result_fingerprint"])
            except (OSError, ValueError, UnicodeError, RecursionError):
                disposition, executed = "invalid_record", None
        attempts.append(
            {
                "attempt_id": attempt["id"],
                "disposition": disposition,
                "execution_observed": executed,
                "result_sha256": digest,
            }
        )
    return {
        "schema_version": "document-run-inspection-1.0",
        "run_id": plan["run_id"],
        "plan_fingerprint": pin,
        "expected_attempts": len(attempts),
        "attempts": attempts,
        "all_results_retained": all(item["result_sha256"] is not None for item in attempts),
        "model_identity_verified": False,
        "network_isolation_verified": False,
        "descendant_containment_verified": False,
        "hard_memory_limit_enforced": False,
        "clinical_qualification": "none",
    }


def run_document_batch(
    plan: object, *, expected_plan_fingerprint: object, output_root: Path
) -> RunInspection:
    """Execute the authorised, frozen argv plan once on POSIX; never inherit env.

    The existing process primitive bounds direct-child time and retained streams.
    Artifacts are rehashed before every invocation. These are file snapshots, not
    loaded-code attestations. Input privacy and executable safety are caller duties.
    An existing run identity, even with an incomplete record, always refuses launch.
    """
    if not server_process.POSIX:
        raise ValueError("unsupported document run platform")
    admitted = _plan(plan, expected_plan_fingerprint)
    pin = cast("str", expected_plan_fingerprint)
    root_identity = private_directory_identity(output_root)
    directory = output_root / admitted["run_id"]
    directory.mkdir(mode=0o700)
    sync_private_directory(output_root, root_identity)
    parent = private_directory_identity(directory)
    _write(directory / "plan.json", parent, admitted)
    for ordinal, attempt in enumerate(admitted["attempts"]):
        start = _start(pin, attempt, ordinal)
        _write(directory / f"{attempt['id']}.started.json", parent, start)
        result: JsonObject = {
            "attempt_id": attempt["id"],
            "plan_fingerprint": pin,
            "start_fingerprint": fingerprint(start),
            "disposition": "not_invoked",
            "execution_observed": False,
            "capture": None,
            "error": None,
        }
        interrupted: KeyboardInterrupt | SystemExit | None = None
        capture_entered = False
        stop = False
        try:
            _verify_artifacts(admitted)
            capture_entered = True
            capture = server_process.capture_child(
                attempt["argv"],
                attempt["environment"],
                timeout=attempt["timeout_seconds"],
                output_limit=attempt["output_limit_bytes"],
            )
            result["capture"] = capture
            result["execution_observed"] = capture["execution_observed"]
            result["error"] = capture["error"]
            result["disposition"] = (
                "captured"
                if capture["status"] == "process_captured"
                else "timed_out"
                if capture["error"] == "deadline_exceeded"
                else "output_limited"
                if capture["error"] == "output_limit_exceeded"
                else "failed"
            )
        except (OSError, ValueError, RuntimeError):
            result["error"] = (
                "capture_exception" if capture_entered else "artifact_verification_failed"
            )
            if capture_entered:
                result.update(disposition="outcome_unknown", execution_observed=None)
            stop = True
        except (KeyboardInterrupt, SystemExit) as exc:
            result.update(
                disposition="outcome_unknown", execution_observed=None, error="interrupted"
            )
            interrupted, stop = exc, True
        result["result_fingerprint"] = fingerprint(result)
        _write(directory / f"{attempt['id']}.result.json", parent, result)
        if interrupted is not None:
            raise interrupted
        if stop:
            break
    return inspect_document_run(directory, expected_plan_fingerprint=pin)
