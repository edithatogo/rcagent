"""Admit the reviewed post-merge execution transition, using only the stdlib.

The original preparation workflow and all frozen sources remain unchanged.
This entrypoint never prepares a plan or calls a model. Its only successful
execution decision is an authorization-only child of the reviewed prepare head.
CI conclusions are independently reviewed evidence, not a live API assertion.
Authorization also selects one unique workflow run number. If another head
consumes that number, execution stays closed; this gate never advances it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import TypeAlias, cast

JsonObject: TypeAlias = dict[str, object]
ROOT = Path(__file__).resolve().parents[3]
STUDY = "cognitive-autopsy-structured-20261220"
REPOSITORY = "edithatogo/rcagent"
BRANCH = "codex/cognitive-autopsy-execution-20261220"
RECEIVING_BASE = "436edb770a58b550e4a7a50a179a9ebb1adbed07"
DIRECTORY = "evaluation/results/" + STUDY
AUTH_PATH = DIRECTORY + "/execute-authorization.json"
ENTRY_REVIEW = DIRECTORY + "/setup/receiving-review.json"
PLAN_REVIEW = DIRECTORY + "/setup/frozen-plan-review.json"
SOURCE_REVIEW = DIRECTORY + "/setup/pre-execution-review.json"
BUNDLE_RECEIPT = DIRECTORY + "/setup/hosted-prepare-bundle-receipt.json"
WORKFLOW = ".github/workflows/cognitive-autopsy-structured-execute.yml"
ENTRY_SOURCES = (WORKFLOW, DIRECTORY + "/receiving.py", DIRECTORY + "/receiving_check.py")
FROZEN_CHECKOUT = Path("/home/runner/work/rcagent/rcagent")
FROZEN_RUNNER_TEMP = Path("/home/runner/work/_temp")
BUNDLE_SHA256 = "a6c651c2bc523f4c996b29ffc593cbac1f7b08ebfdbb3bb7bebdabd026ec8378"
SOURCE_REVIEW_SHA256 = "b9fa07ee5417a52c9b35a9091c5bc06a0c0ea559838dbcbadf97575b53f46e4b"
PREPARATION_COMMIT = "182320732f032b6329fe8480503995348f48b3ab"
PREPARATION_RUN = "50595011843"
PREPARATION_JOB = "156117003749"
REQUIRED_CI = (
    "dependency-review",
    "validate (ubuntu-latest)",
    "validate (macos-latest)",
    "validate (windows-latest)",
    "execute",
)
PLAN_FINGERPRINTS = {
    "free": "sha256:4e3edeebc4c995ebedf8da5098d39f1b39c1d1cef8479153a61d4d9fac69e563",
    "constrained": "sha256:308a01dd6314e9594c0447d22cb0310c906ce89a3ea085fe53d67293f4cc6f32",
}
PREPARE: JsonObject = {"study_id": STUDY, "phase": "prepare", "model_calls_authorized": False}
ERROR = "receiving execution was not admitted"


def require(condition: bool, detail: str) -> None:
    if not condition:
        raise ValueError(ERROR + ": " + detail)


def object_row(value: object, keys: set[str] | None = None) -> JsonObject:
    require(type(value) is dict, "expected object")
    raw = cast("dict[object, object]", value)
    require(all(type(key) is str for key in raw), "non-string object key")
    row = cast("JsonObject", value)
    require(keys is None or set(row) == keys, "object fields changed")
    return row


def array(value: object, maximum: int) -> list[object]:
    require(type(value) is list, "expected array")
    result = cast("list[object]", value)
    require(len(result) <= maximum, "array exceeds bound")
    return result


def string(value: object) -> str:
    require(type(value) is str, "expected string")
    return cast("str", value)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def canonical(value: object) -> bytes:
    # Match the frozen evidence_core fingerprint without importing jsonschema.
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()


def unique_object(pairs: list[tuple[str, object]]) -> JsonObject:
    result: JsonObject = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def reject_constant(_value: str) -> None:
    raise ValueError(ERROR + ": nonfinite JSON")


def decode(raw: bytes) -> object:
    require(len(raw) <= 4 * 1024**2, "JSON exceeds bound")
    value: object = json.loads(
        raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant
    )
    return value


def file_bytes(root: Path, relative: str) -> bytes:
    path = PurePosixPath(relative)
    require(
        bool(relative)
        and not path.is_absolute()
        and path.as_posix() == relative
        and ".." not in path.parts
        and "\\" not in relative,
        "invalid repository path",
    )
    target = root
    for part in path.parts:
        target = target / part
        require(not target.is_symlink(), "symlink in reviewed path")
    require(target.is_file() and target.stat().st_size <= 4 * 1024**2, "missing or oversized file")
    return target.read_bytes()


def read(root: Path, relative: str) -> JsonObject:
    return object_row(decode(file_bytes(root, relative)))


def check_files(root: Path, rows: object, *, count: int) -> set[str]:
    records = array(rows, count)
    require(len(records) == count, "reviewed file roster changed")
    paths: set[str] = set()
    for item in records:
        row = object_row(item, {"path", "bytes", "sha256"})
        path = string(row["path"])
        require(path not in paths, "duplicate reviewed file")
        paths.add(path)
        raw = file_bytes(root, path)
        require(
            type(row["bytes"]) is int and len(raw) == row["bytes"] and digest(raw) == row["sha256"],
            "reviewed file bytes changed: " + path,
        )
    return paths


def verify_frozen(root: Path) -> None:
    """Check the received bundle and original source identities before imports."""
    source_raw = file_bytes(root, SOURCE_REVIEW)
    require(digest(source_raw) == SOURCE_REVIEW_SHA256, "source review changed")
    source_review = object_row(decode(source_raw))
    check_files(root, source_review["source_snapshot"], count=48)
    transport = read(root, BUNDLE_RECEIPT)
    require(
        transport["bundle_sha256"] == BUNDLE_SHA256
        and transport["source_commit"] == PREPARATION_COMMIT
        and str(transport["run_id"]) == PREPARATION_RUN
        and str(transport["job_id"]) == PREPARATION_JOB
        and transport["phase"] == "prepare"
        and type(transport["model_calls"]) is int
        and transport["model_calls"] == 0
        and type(transport["model_loads"]) is int
        and transport["model_loads"] == 0,
        "preparation transport identity changed",
    )
    paths = check_files(root / DIRECTORY, transport["files"], count=23)
    bundle = {path: file_bytes(root / DIRECTORY, path).decode("utf-8") for path in paths}
    raw = json.dumps(bundle, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
    require(len(raw) == 743713 and digest(raw) == BUNDLE_SHA256, "exact preparation bundle changed")
    matched = read(root, DIRECTORY + "/frozen/matched-plans.json")
    plans = object_row(matched["plans"], set(PLAN_FINGERPRINTS))
    for arm, expected in PLAN_FINGERPRINTS.items():
        folder = DIRECTORY + "/frozen/" + arm
        plan = read(root, folder + "/run-plan.json")
        pin = file_bytes(root, folder + "/run-plan.fingerprint").decode().strip()
        require(
            pin == expected == "sha256:" + digest(canonical(plan))
            and object_row(plans[arm])["fingerprint"] == expected,
            "original frozen plan changed",
        )


def verify_reviews(root: Path, authorization: JsonObject) -> None:
    """Require independent plan admission and a separately reviewed entrypoint."""
    verify_frozen(root)
    plan_raw = file_bytes(root, PLAN_REVIEW)
    require(digest(plan_raw) == authorization["review_sha256"], "plan review SHA changed")
    review = object_row(decode(plan_raw))
    required: JsonObject = {
        "status": "approved_for_execution",
        "model_calls": 0,
        "plan_fingerprints": PLAN_FINGERPRINTS,
        "preparation_source_commit": PREPARATION_COMMIT,
        "preparation_run_id": PREPARATION_RUN,
        "preparation_job_id": PREPARATION_JOB,
        "prepared_bundle_sha256": BUNDLE_SHA256,
        "source_review_sha256": SOURCE_REVIEW_SHA256,
    }
    require(
        canonical({key: review.get(key) for key in required}) == canonical(required),
        "exact frozen plans have no approved review",
    )
    entry_raw = file_bytes(root, ENTRY_REVIEW)
    require(
        digest(entry_raw) == authorization["receiving_review_sha256"],
        "entrypoint review SHA changed",
    )
    entry = object_row(decode(entry_raw))
    expected: JsonObject = {
        "schema_version": "cognitive-autopsy-receiving-review-1.0",
        "study_id": STUDY,
        "status": "approved_for_execution_entrypoint",
        "model_calls": 0,
        "plan_fingerprints": PLAN_FINGERPRINTS,
        "frozen_plan_review_sha256": digest(plan_raw),
        "prepared_bundle_sha256": BUNDLE_SHA256,
    }
    require(
        canonical({key: entry.get(key) for key in expected}) == canonical(expected),
        "receiving entrypoint has no approved review",
    )
    require(
        check_files(root, entry["source_snapshot"], count=3) == set(ENTRY_SOURCES),
        "entrypoint review covers another source roster",
    )


@dataclass(frozen=True)
class GitState:
    head: str
    parents: tuple[str, ...]
    changed_paths: tuple[str, ...]
    authorization_history: tuple[str, ...]
    receiving_base_is_ancestor: bool
    tracked_tree_clean: bool


def matching_scope(event: JsonObject, run_attempt: str) -> bool:
    if run_attempt != "1":
        return False
    repository = object_row(event.get("repository"))
    if repository.get("full_name") != REPOSITORY or repository.get("private") is not False:
        return False
    pr = object_row(event.get("pull_request"))
    head, base = object_row(pr.get("head")), object_row(pr.get("base"))
    return (
        object_row(head.get("repo")).get("full_name") == REPOSITORY
        and head.get("ref") == BRANCH
        and base.get("ref") == "master"
        and object_row(base.get("repo")).get("full_name") == REPOSITORY
    )


def matching_workflow(value: object) -> bool:
    prefix = REPOSITORY + "/" + WORKFLOW + "@"
    return type(value) is str and value.startswith(prefix) and len(value) > len(prefix)


def positive_run_number(value: object) -> str:
    number = string(value)
    require(re.fullmatch(r"[1-9][0-9]*", number) is not None, "invalid workflow run number")
    return number


def phase_for_event(
    event: JsonObject,
    authorization: JsonObject,
    previous: object,
    *,
    run_attempt: str,
    run_number: object,
    state: GitState,
) -> str:
    if not matching_scope(event, run_attempt) or event.get("action") != "synchronize":
        return "skip"
    if (
        canonical(previous) != canonical(PREPARE)
        or authorization.get("phase") != "execute"
        or authorization.get("model_calls_authorized") is not True
    ):
        return "skip"
    auth = object_row(
        authorization,
        {
            "study_id",
            "phase",
            "model_calls_authorized",
            "review_sha256",
            "plan_fingerprints",
            "prepared_head",
            "receiving_review_sha256",
            "prepared_ci",
            "authorized_run_number",
        },
    )
    # GITHUB_RUN_NUMBER is unique per workflow; reruns keep it but increment
    # RUN_ATTEMPT. A duplicated event in a new run cannot reuse this admission.
    bound_number = positive_run_number(auth["authorized_run_number"])
    actual_number = positive_run_number(run_number)
    if actual_number != bound_number:
        return "skip"
    before, after = string(event.get("before")), string(event.get("after"))
    require(
        re.fullmatch(r"[0-9a-f]{40}", before) is not None
        and re.fullmatch(r"[0-9a-f]{40}", after) is not None,
        "invalid event commit identity",
    )
    head = object_row(object_row(event["pull_request"])["head"])
    require(
        auth["study_id"] == STUDY
        and auth["plan_fingerprints"] == PLAN_FINGERPRINTS
        and auth["prepared_head"] == before
        and head["sha"] == after == state.head
        and state.parents == (before,)
        and state.changed_paths == (AUTH_PATH,)
        and state.receiving_base_is_ancestor
        and state.tracked_tree_clean
        and not state.authorization_history,
        "not the first authorization-only prepared child",
    )
    for key in ("review_sha256", "receiving_review_sha256"):
        require(re.fullmatch(r"[0-9a-f]{64}", string(auth[key])) is not None, "invalid review SHA")
    ci = object_row(auth["prepared_ci"], {"head_sha", "required_checks_passed", "checks"})
    require(
        ci["head_sha"] == before and ci["required_checks_passed"] is True,
        "required CI evidence does not bind the prepared head",
    )
    checks = array(ci["checks"], 128)
    require(bool(checks), "missing independently reviewed CI evidence")
    names: set[str] = set()
    for value in checks:
        row = object_row(value, {"name", "conclusion", "url"})
        name = string(row["name"])
        require(
            bool(name)
            and len(name) <= 256
            and name not in names
            and row["conclusion"] == "success"
            and re.fullmatch(
                r"https://github\.com/edithatogo/rcagent/actions/runs/[1-9][0-9]*(?:/job/[1-9][0-9]*)?",
                string(row["url"]),
            )
            is not None,
            "CI evidence is missing, duplicate or unsuccessful",
        )
        names.add(name)
    require(set(REQUIRED_CI) <= names, "a required prepared-head CI context is missing")
    return "execute"


def git(root: Path, *arguments: str) -> str:
    # Fixed argv, no shell; production callers only inspect the checked-out Git history.
    return subprocess.run(
        ["git", *arguments], cwd=root, check=True, capture_output=True, text=True, timeout=20
    ).stdout.strip()


def inspect_git(root: Path, before: str, *, receiving_base: str = RECEIVING_BASE) -> GitState:
    require(re.fullmatch(r"[0-9a-f]{40}", before) is not None, "invalid previous commit")
    row = git(root, "rev-list", "--parents", "-n", "1", "HEAD").split()
    return GitState(
        head=row[0],
        parents=tuple(row[1:]),
        changed_paths=tuple(
            item
            for item in git(
                root, "diff", "--name-only", "--no-renames", "-z", before, "HEAD", "--"
            ).split("\0")
            if item
        ),
        authorization_history=tuple(
            git(root, "rev-list", receiving_base + ".." + before, "--", AUTH_PATH).splitlines()
        ),
        receiving_base_is_ancestor=git(root, "merge-base", receiving_base, before)
        == receiving_base,
        tracked_tree_clean=git(root, "status", "--porcelain", "--untracked-files=no") == "",
    )


def gate() -> None:
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        print("phase=skip")
        return
    event = object_row(decode(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes()))
    attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "")
    authorization = read(ROOT, AUTH_PATH)
    if (
        not matching_scope(event, attempt)
        or event.get("action") != "synchronize"
        or authorization.get("phase") != "execute"
    ):
        print("phase=skip")
        return
    before = string(event.get("before"))
    state = inspect_git(ROOT, before)
    previous = decode(git(ROOT, "show", before + ":" + AUTH_PATH).encode())
    phase = phase_for_event(
        event,
        authorization,
        previous,
        run_attempt=attempt,
        run_number=os.environ.get("GITHUB_RUN_NUMBER"),
        state=state,
    )
    if phase == "execute":
        require(
            matching_workflow(os.environ.get("GITHUB_WORKFLOW_REF")),
            "unexpected receiving workflow",
        )
        require(
            os.environ.get("GITHUB_REPOSITORY") == REPOSITORY
            and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
            and os.environ.get("RUNNER_OS") == "Linux"
            and Path(os.environ.get("RUNNER_TEMP", "")) == FROZEN_RUNNER_TEMP
            and ROOT == FROZEN_CHECKOUT,
            "runner paths differ from the original freeze",
        )
        verify_reviews(ROOT, authorization)
    print("phase=" + phase)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("gate",))
    parser.parse_args()
    gate()


if __name__ == "__main__":
    main()
