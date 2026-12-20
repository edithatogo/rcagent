"""Two-phase, once-authorized public-runner execution and bounded log retention."""

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import zlib
from datetime import UTC, datetime
from pathlib import Path

from study import ARMS, HERE, ROOT, read, write

STUDY = "cognitive-autopsy-structured-20261220"
BRANCH = "codex/cognitive-autopsy-structured-20261220"
AUTH_PATH = "evaluation/results/" + STUDY + "/execute-authorization.json"


def git(*arguments):
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True, capture_output=True, text=True, timeout=20
    ).stdout.strip()


def phase_for_event(event, authorization, previous, *, run_attempt):
    """Only the owned PR opening or one prepare→execute transition is eligible."""
    if (
        run_attempt != "1"
        or event["repository"]["full_name"] != "edithatogo/rcagent"
        or event["repository"]["private"] is not False
    ):
        return "skip"
    pr = event["pull_request"]
    if (
        pr["head"]["repo"]["full_name"] != "edithatogo/rcagent"
        or pr["head"]["ref"] != BRANCH
        or pr["base"]["ref"] != "master"
    ):
        return "skip"
    if authorization.get("study_id") != STUDY:
        raise ValueError("wrong authorization study identity")
    if event["action"] == "opened" and authorization == {
        "study_id": STUDY,
        "phase": "prepare",
        "model_calls_authorized": False,
    }:
        return "prepare"
    if (
        event["action"] == "synchronize"
        and previous == {"study_id": STUDY, "phase": "prepare", "model_calls_authorized": False}
        and authorization.get("phase") == "execute"
        and authorization.get("model_calls_authorized") is True
    ):
        return "execute"
    return "skip"


def gate():
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        print("phase=skip")
        return
    event = read(Path(os.environ["GITHUB_EVENT_PATH"]))
    previous = None
    if event["action"] == "synchronize":
        before = event.get("before", "")
        if not re.fullmatch("[0-9a-f]{40}", before):
            raise ValueError("synchronize event has no exact previous commit")
        previous = json.loads(git("show", before + ":" + AUTH_PATH))
    phase = phase_for_event(
        event,
        read(HERE / "execute-authorization.json"),
        previous,
        run_attempt=os.environ["GITHUB_RUN_ATTEMPT"],
    )
    print("phase=" + phase)


def task_path():
    if (
        os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
        or os.environ.get("GITHUB_REPOSITORY") != "edithatogo/rcagent"
    ):
        raise ValueError("this study executes only on the authorized public hosted runner")
    return Path(os.environ["RUNNER_TEMP"]) / ("rcagent-" + STUDY)


def run_phase(phase):
    task = task_path()
    runtime = task / "runtime/bin/python"
    task.mkdir(exist_ok=True)
    stamp = {
        "schema_version": "cognitive-autopsy-hosted-phase-1.0",
        "phase": phase,
        "started_at_utc": datetime.now(UTC).isoformat(),
        "repository": os.environ["GITHUB_REPOSITORY"],
        "run_id": os.environ["GITHUB_RUN_ID"],
        "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "source_commit": git("rev-parse", "HEAD"),
        "runner_environment": os.environ["RUNNER_ENVIRONMENT"],
        "runner_os": os.environ["RUNNER_OS"],
        "completed_commands": [],
        "status": "started",
    }
    os.environ["CA20_SOURCE_COMMIT"] = stamp["source_commit"]
    try:
        commands = [[str(runtime), str(HERE / "acquire.py"), "--output", str(task / "acquisition")]]
        if phase == "prepare":
            commands.extend(
                [
                    [
                        str(runtime),
                        str(HERE / "replay_check.py"),
                        "--model",
                        str(task / "acquisition/model"),
                    ],
                    [
                        str(runtime),
                        str(HERE / "integration_check.py"),
                        "--output",
                        str(task / "integration-check.json"),
                    ],
                ]
            )
            commands.append(
                [
                    str(runtime),
                    str(HERE / "prepare.py"),
                    "--model",
                    str(task / "acquisition/model"),
                    "--acquisition",
                    str(task / "acquisition/acquisition.json"),
                    "--work",
                    str(task / "work"),
                    "--freeze",
                    str(HERE / "frozen"),
                ]
            )
        elif phase == "execute":
            commands += [
                [str(runtime), str(HERE / "execute.py"), "--freeze", str(HERE / "frozen")],
                [
                    str(runtime),
                    str(HERE / "evaluate.py"),
                    "--freeze",
                    str(HERE / "frozen"),
                    "--output",
                    str(HERE / "observed"),
                ],
            ]
        else:
            raise ValueError("invalid hosted phase")
        for command in commands:
            if Path(command[1]).name == "replay_check.py":
                with (task / "native-decoder-check.log").open("x") as stream:
                    subprocess.run(
                        command, cwd=ROOT, check=True, stdout=stream, stderr=subprocess.STDOUT
                    )
            else:
                subprocess.run(
                    command,
                    cwd=ROOT,
                    check=True,
                    timeout=900 if Path(command[1]).name == "acquire.py" else None,
                )
            stamp["completed_commands"].append(Path(command[1]).name)
        stamp["status"] = "completed"
    except Exception as exc:
        stamp["status"] = "failed"
        stamp["error"] = type(exc).__name__ + ": " + str(exc)
        raise
    finally:
        stamp["finished_at_utc"] = datetime.now(UTC).isoformat()
        write(task / (phase + "-phase.json"), stamp)


def retained_files(phase):
    task = task_path()
    files = {}
    for directory in (HERE / "frozen", HERE / "observed"):
        if directory.exists():
            for path in sorted(directory.rglob("*")):
                if path.is_file():
                    if path.is_symlink() or path.suffix not in (".json", ".fingerprint", ".txt"):
                        raise ValueError("unexpected evidence file type")
                    files[str(path.relative_to(HERE))] = path.read_text(encoding="utf-8")
    # Preserve raw work even if the evaluator fails before writing an output.
    for arm in ARMS:
        for name in ("runs", "outputs"):
            directory = task / "work" / arm / name
            if directory.exists():
                for path in sorted(directory.rglob("*")):
                    if path.is_file():
                        if path.is_symlink() or path.suffix not in (".json", ".txt"):
                            raise ValueError("unexpected raw evidence file type")
                        files["raw-execution/" + str(path.relative_to(task / "work"))] = (
                            path.read_text(encoding="utf-8")
                        )
    for filename, path in (
        ("setup/hosted-" + phase + "-acquisition.json", task / "acquisition/acquisition.json"),
        ("setup/hosted-" + phase + "-phase.json", task / (phase + "-phase.json")),
        ("setup/hosted-" + phase + "-native-decoder-check.log", task / "native-decoder-check.log"),
        ("setup/hosted-" + phase + "-integration-check.json", task / "integration-check.json"),
    ):
        if path.is_file():
            files[filename] = path.read_text(encoding="utf-8")
    for name in (
        "acquisition-start.json",
        "publisher-api.json",
        "artifact-events.jsonl",
        "acquisition-failure.json",
    ):
        path = task / "acquisition" / name
        if path.is_file():
            files["setup/hosted-" + phase + "-" + name] = path.read_text(encoding="utf-8")
    return files


def retain(phase):
    """Small public JSON/text evidence only; no weight/cache/artifact upload."""
    raw = json.dumps(
        retained_files(phase), ensure_ascii=False, sort_keys=True, allow_nan=False
    ).encode()
    if len(raw) > 32 * 1024**2:
        raise ValueError("evidence bundle exceeds its declared 32 MiB bound")
    packed = zlib.compress(raw, level=9)
    encoded = base64.b64encode(packed).decode("ascii")
    chunks = [encoded[i : i + 4000] for i in range(0, len(encoded), 4000)]
    print(
        "CA20_BUNDLE "
        + json.dumps(
            {
                "sha256": hashlib.sha256(raw).hexdigest(),
                "raw_bytes": len(raw),
                "compressed_bytes": len(packed),
                "chunks": len(chunks),
                "phase": phase,
            }
        )
    )
    for index, chunk in enumerate(chunks):
        print(f"CA20_PART {index:06d} {chunk}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("gate", "prepare", "execute", "retain"))
    parser.add_argument("--phase", choices=("prepare", "execute"))
    args = parser.parse_args()
    if args.action == "gate":
        gate()
    elif args.action == "retain":
        if args.phase is None:
            raise ValueError("retention requires the actual phase")
        retain(args.phase)
    else:
        run_phase(args.action)


if __name__ == "__main__":
    main()
