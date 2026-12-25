"""Model-free receiving-boundary checks, including actual temporary Git history.

Approved authorization/review objects below are authored unit fixtures confined
to a temporary checkout. They grant no authority in the real repository. This
script imports only the stdlib receiving gate and never invokes hosted execution.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from collections.abc import Callable
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import receiving as gate


def put(root: Path, relative: str, value: object) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def event(before: str, after: str) -> gate.JsonObject:
    return {
        "action": "synchronize",
        "before": before,
        "after": after,
        "repository": {"full_name": gate.REPOSITORY, "private": False},
        "pull_request": {
            "head": {"repo": {"full_name": gate.REPOSITORY}, "ref": gate.BRANCH, "sha": after},
            "base": {"repo": {"full_name": gate.REPOSITORY}, "ref": "master"},
        },
    }


def authorization(before: str) -> gate.JsonObject:
    return {
        "study_id": gate.STUDY,
        "phase": "execute",
        "model_calls_authorized": True,
        "review_sha256": "a" * 64,
        "plan_fingerprints": dict(gate.PLAN_FINGERPRINTS),
        "prepared_head": before,
        "receiving_review_sha256": "b" * 64,
        "authorized_run_number": "7",
        "prepared_ci": {
            "head_sha": before,
            "required_checks_passed": True,
            "checks": [
                {
                    "name": name,
                    "conclusion": "success",
                    "url": "https://github.com/edithatogo/rcagent/actions/runs/1/job/"
                    + str(index + 1),
                }
                for index, name in enumerate(gate.REQUIRED_CI)
            ],
        },
    }


def snapshot(root: Path, paths: tuple[str, ...]) -> list[gate.JsonObject]:
    result: list[gate.JsonObject] = []
    for path in paths:
        raw = gate.file_bytes(root, path)
        result.append({"path": path, "bytes": len(raw), "sha256": gate.digest(raw)})
    return result


def copy_review_fixture(destination: Path) -> gate.JsonObject:
    source = gate.read(gate.ROOT, gate.SOURCE_REVIEW)
    transport = gate.read(gate.ROOT, gate.BUNDLE_RECEIPT)
    paths = {gate.SOURCE_REVIEW, gate.PLAN_REVIEW, gate.BUNDLE_RECEIPT, *gate.ENTRY_SOURCES}
    paths.update(
        gate.string(gate.object_row(row)["path"])
        for row in gate.array(source["source_snapshot"], 48)
    )
    paths.update(
        gate.DIRECTORY + "/" + gate.string(gate.object_row(row)["path"])
        for row in gate.array(transport["files"], 23)
    )
    for relative in paths:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(gate.file_bytes(gate.ROOT, relative))
    plan_sha = gate.digest(gate.file_bytes(destination, gate.PLAN_REVIEW))
    entry: gate.JsonObject = {
        "schema_version": "cognitive-autopsy-receiving-review-1.0",
        "study_id": gate.STUDY,
        "status": "approved_for_execution_entrypoint",
        "model_calls": 0,
        "plan_fingerprints": dict(gate.PLAN_FINGERPRINTS),
        "frozen_plan_review_sha256": plan_sha,
        "prepared_bundle_sha256": gate.BUNDLE_SHA256,
        "source_snapshot": snapshot(destination, gate.ENTRY_SOURCES),
        "origin": "authored temporary review fixture; not repository approval",
    }
    put(destination, gate.ENTRY_REVIEW, entry)
    result = authorization("1" * 40)
    result["review_sha256"] = plan_sha
    result["receiving_review_sha256"] = gate.digest(gate.file_bytes(destination, gate.ENTRY_REVIEW))
    return result


def commit(root: Path, message: str) -> str:
    gate.git(root, "add", "--all")
    gate.git(
        root,
        "-c",
        "user.name=Receiving fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "--quiet",
        "-m",
        message,
    )
    return gate.git(root, "rev-parse", "HEAD")


def check() -> gate.JsonObject:
    passed: list[str] = []

    def accepted(name: str, condition: bool) -> None:
        gate.require(condition, "boundary check failed: " + name)
        passed.append(name)

    def rejected(name: str, action: Callable[[], object]) -> None:
        try:
            action()
        except ValueError as exc:
            gate.require(str(exc).startswith(gate.ERROR + ": "), "unexpected rejection: " + name)
            passed.append(name)
        else:
            raise ValueError("boundary fault was accepted: " + name)

    before, after = "1" * 40, "2" * 40
    original_event, auth = event(before, after), authorization(before)
    state = gate.GitState(after, (before,), (gate.AUTH_PATH,), (), True, True)

    def phase(
        payload: gate.JsonObject = original_event,
        current: gate.JsonObject = auth,
        previous: object = gate.PREPARE,
        attempt: str = "1",
        run_number: object = "7",
        history: gate.GitState = state,
    ) -> str:
        return gate.phase_for_event(
            payload, current, previous, run_attempt=attempt, run_number=run_number, state=history
        )

    accepted("eligible transition", phase() == "execute")
    accepted("identical event in a new workflow run skipped", phase(run_number="8") == "skip")
    missing_run = {key: value for key, value in auth.items() if key != "authorized_run_number"}
    rejected("missing authorized run number", lambda: phase(current=missing_run))
    invalid_numbers: tuple[object, ...] = (None, True, False, 7, "", "0", "07", "bad")
    for index, value in enumerate(invalid_numbers):
        rejected(
            "invalid authorized run number " + str(index),
            lambda value=value: phase(current={**auth, "authorized_run_number": value}),
        )
        rejected(
            "invalid actual run number " + str(index), lambda value=value: phase(run_number=value)
        )
    accepted(
        "fixed receiving workflow identity",
        gate.matching_workflow(gate.REPOSITORY + "/" + gate.WORKFLOW + "@refs/pull/289/merge"),
    )
    accepted(
        "different workflow rejected",
        not gate.matching_workflow(
            gate.REPOSITORY + "/.github/workflows/another.yml@refs/pull/289/merge"
        ),
    )
    accepted("missing workflow identity rejected", not gate.matching_workflow(None))
    for action in ("opened", "edited", "closed", "reopened"):
        accepted("skip action " + action, phase({**original_event, "action": action}) == "skip")
    accepted(
        "opened prepare does not reprepare",
        phase({**original_event, "action": "opened"}, gate.PREPARE) == "skip",
    )
    accepted("prepare update does not reprepare", phase(current=gate.PREPARE) == "skip")
    accepted("rerun skipped", phase(attempt="2") == "skip")
    accepted("post-execution update skipped", phase(previous=auth) == "skip")
    accepted(
        "altered previous prepare skipped",
        phase(previous={**gate.PREPARE, "extra": True}) == "skip",
    )
    for location, key, value in (
        ("repository", "private", True),
        ("repository", "full_name", "other/repository"),
        ("head", "ref", "unrelated-branch"),
        ("head-repo", "full_name", "fork/rcagent"),
        ("base", "ref", "other-base"),
        ("base-repo", "full_name", "other/repository"),
    ):
        payload = deepcopy(original_event)
        pr = gate.object_row(payload["pull_request"])
        if location == "repository":
            row = gate.object_row(payload["repository"])
        elif location.endswith("-repo"):
            row = gate.object_row(gate.object_row(pr[location.removesuffix("-repo")])["repo"])
        else:
            row = gate.object_row(pr[location])
        row[key] = value
        accepted("skip wrong " + location + "/" + key, phase(payload) == "skip")
    for name, changed in (
        ("wrong checkout", replace(state, head="3" * 40)),
        ("not direct child", replace(state, parents=("3" * 40,))),
        ("merge child", replace(state, parents=(before, "3" * 40))),
        ("additional edit", replace(state, changed_paths=(gate.AUTH_PATH, gate.ENTRY_SOURCES[1]))),
        ("empty transition", replace(state, changed_paths=())),
        ("previous authorization", replace(state, authorization_history=("3" * 40,))),
        ("foreign ancestry", replace(state, receiving_base_is_ancestor=False)),
        ("dirty tracked tree", replace(state, tracked_tree_clean=False)),
    ):
        rejected(name, lambda changed=changed: phase(history=changed))
    auth_faults: tuple[tuple[str, object], ...] = (
        ("prepared_head", "3" * 40),
        ("review_sha256", "bad"),
        ("receiving_review_sha256", "bad"),
        ("plan_fingerprints", {}),
        ("study_id", "another-study"),
    )
    for key, value in auth_faults:
        rejected("auth " + key, lambda key=key, value=value: phase(current={**auth, key: value}))
    ci_faults: tuple[tuple[str, object], ...] = (
        ("head_sha", "3" * 40),
        ("required_checks_passed", False),
        ("checks", []),
    )
    for key, value in ci_faults:
        altered = deepcopy(auth)
        gate.object_row(altered["prepared_ci"])[key] = value
        rejected("CI " + key, lambda altered=altered: phase(current=altered))
    for key, value in (
        ("conclusion", "failure"),
        ("url", "https://example.invalid/job"),
        ("name", ""),
    ):
        altered = deepcopy(auth)
        gate.object_row(gate.array(gate.object_row(altered["prepared_ci"])["checks"], 128)[0])[
            key
        ] = value
        rejected("CI row " + key, lambda altered=altered: phase(current=altered))
    for name in gate.REQUIRED_CI:
        altered = deepcopy(auth)
        ci = gate.object_row(altered["prepared_ci"])
        ci["checks"] = [
            row for row in gate.array(ci["checks"], 128) if gate.object_row(row)["name"] != name
        ]
        rejected("missing CI context " + name, lambda altered=altered: phase(current=altered))
    rejected("invalid event SHA", lambda: phase({**original_event, "before": "bad"}))
    wrong_head = deepcopy(original_event)
    gate.object_row(gate.object_row(wrong_head["pull_request"])["head"])["sha"] = "3" * 40
    rejected("event head disagreement", lambda: phase(wrong_head))
    rejected("duplicate JSON key", lambda: gate.decode(b'{"phase":"prepare","phase":"execute"}'))
    rejected("nonfinite JSON", lambda: gate.decode(b'{"score":NaN}'))

    gate.verify_frozen(gate.ROOT)
    passed.append("actual 48 sources and 23-file prepared bundle")
    with tempfile.TemporaryDirectory(prefix="rcagent-receiving-check-") as directory:
        temporary = Path(directory)
        fixture = temporary / "reviewed-checkout"
        fixture.mkdir()
        fixture_auth = copy_review_fixture(fixture)
        gate.verify_reviews(fixture, fixture_auth)
        passed.append("complete temporary reviewed authority")
        for relative in (
            gate.ENTRY_SOURCES[0],
            gate.ENTRY_SOURCES[1],
            gate.ENTRY_SOURCES[2],
            "tools/cognitive_autopsy_constraints.py",
            gate.DIRECTORY + "/frozen/free/policy.json",
        ):
            original = gate.file_bytes(fixture, relative)
            (fixture / relative).write_bytes(original + b"\n")
            rejected(
                "changed reviewed file " + relative,
                lambda: gate.verify_reviews(fixture, fixture_auth),
            )
            (fixture / relative).write_bytes(original)
        review_faults: tuple[tuple[str, str, object], ...] = (
            (gate.ENTRY_REVIEW, "status", "pending_review"),
            (gate.ENTRY_REVIEW, "source_snapshot", []),
            (gate.PLAN_REVIEW, "status", "not_approved"),
        )
        for path, field, value in review_faults:
            original = gate.file_bytes(fixture, path)
            document = gate.object_row(gate.decode(original))
            document[field] = value
            put(fixture, path, document)
            altered = dict(fixture_auth)
            altered["receiving_review_sha256" if path == gate.ENTRY_REVIEW else "review_sha256"] = (
                gate.digest(gate.file_bytes(fixture, path))
            )
            rejected(
                "review semantic " + path + "/" + field,
                lambda altered=altered: gate.verify_reviews(fixture, altered),
            )
            (fixture / path).write_bytes(original)
        rejected("path traversal", lambda: gate.file_bytes(fixture, "../outside"))
        rejected("absolute path", lambda: gate.file_bytes(fixture, "/etc/passwd"))
        link = fixture / "linked-review"
        link.symlink_to(fixture / gate.ENTRY_REVIEW)
        rejected("symlink file", lambda: gate.file_bytes(fixture, "linked-review"))

        repository = temporary / "git-boundary"
        repository.mkdir()
        gate.git(repository, "init", "--quiet")
        put(repository, gate.AUTH_PATH, gate.PREPARE)
        base = commit(repository, "authored receiving base")
        put(repository, "reviewed-driver.json", {"fixture": True})
        prepared = commit(repository, "authored prepared driver")
        actual_auth = authorization(prepared)
        put(repository, gate.AUTH_PATH, actual_auth)
        executed = commit(repository, "authored authorization-only transition")
        actual_state = gate.inspect_git(repository, prepared, receiving_base=base)
        accepted(
            "actual Git authorization-only direct child",
            gate.phase_for_event(
                event(prepared, executed),
                actual_auth,
                gate.PREPARE,
                run_attempt="1",
                run_number="7",
                state=actual_state,
            )
            == "execute",
        )
        put(repository, "reviewed-driver.json", {"fixture": "dirty"})
        dirty = gate.inspect_git(repository, prepared, receiving_base=base)
        rejected(
            "actual Git dirty checkout",
            lambda: gate.phase_for_event(
                event(prepared, executed),
                actual_auth,
                gate.PREPARE,
                run_attempt="1",
                run_number="7",
                state=dirty,
            ),
        )
        put(repository, gate.AUTH_PATH, gate.PREPARE)
        rearmed = commit(repository, "authored prohibited reset to prepare")
        repeated_auth = authorization(rearmed)
        put(repository, gate.AUTH_PATH, repeated_auth)
        repeated = commit(repository, "authored prohibited repeated authorization")
        repeated_state = gate.inspect_git(repository, rearmed, receiving_base=base)
        rejected(
            "actual Git rearming history",
            lambda: gate.phase_for_event(
                event(rearmed, repeated),
                repeated_auth,
                gate.PREPARE,
                run_attempt="1",
                run_number="7",
                state=repeated_state,
            ),
        )

    return {
        "schema_version": "cognitive-autopsy-receiving-check-1.0",
        "status": "passed",
        "checks_passed": len(passed),
        "checks": passed,
        "source_snapshot": snapshot(gate.ROOT, gate.ENTRY_SOURCES),
        "model_calls": 0,
        "model_loads": 0,
        "runtime_installed": False,
        "network_calls": 0,
        "hosted_workflows_invoked": 0,
        "scope": "Model-free boundary checks; temporary authored approvals do not authorize the real repository. CI URLs in these fixtures are not observed CI evidence.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = check()
    raw = json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
    if args.output is not None:
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(raw)
    print(raw, end="")


if __name__ == "__main__":
    main()
