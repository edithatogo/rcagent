"""Keep the optional Colab and deterministic maintenance callers bounded."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from tools.json_shapes import JsonObject, is_array, object_rows, require_object

WORKFLOWS = Path(__file__).parents[1] / ".github/workflows"
STANDARDS = "32e2544bd6097713662168dd97ba19c784e5bde0"
COLAB_SOURCE = "43b8ae016f57a61779b6a6916c8625f49efa9f3c"


def _workflow(name: str) -> JsonObject:
    raw = (WORKFLOWS / name).read_text(encoding="utf-8")
    # Quote the Actions trigger key for YAML 1.1 readers.
    value: object = yaml.safe_load(raw.replace("\non:\n", "\n'on':\n", 1))
    return require_object(value, context="workflow")


def _job(workflow: JsonObject, name: str) -> JsonObject:
    jobs = require_object(workflow["jobs"], context="jobs")
    assert set(jobs) == {name}
    return require_object(jobs[name], context="job")


def _pinned_steps(job: JsonObject) -> list[JsonObject]:
    assert not {"environment", "container", "services", "strategy", "secrets", "env"} & job.keys()
    steps = object_rows(job["steps"])
    for step in steps:
        action = step.get("uses")
        if action is not None:
            assert isinstance(action, str)
            assert re.fullmatch(r"[\w/-]+@[0-9a-f]{40}", action)
        assert "continue-on-error" not in step
        assert "secrets." not in str(step)
        assert "inputs." not in str(step)
    return steps


def test_colab_preflight_is_manual_opt_in_and_credential_free() -> None:
    workflow = _workflow("colab-qualification-preflight.yml")
    assert workflow["on"] == {"workflow_dispatch": None}
    assert workflow["permissions"] == {"contents": "read"}
    job = _job(workflow, "preflight")
    assert job["if"] == (
        "github.repository == 'edithatogo/rcagent' && github.ref == 'refs/heads/master' && "
        "github.event_name == 'workflow_dispatch' && github.run_attempt == 1 && "
        "vars.COLAB_PREFLIGHT_ENABLED == 'true'"
    )
    assert job["timeout-minutes"] == 8
    assert "permissions" not in job
    assert workflow["concurrency"] == {
        "group": "optional-colab-qualification-preflight",
        "cancel-in-progress": False,
    }
    steps = _pinned_steps(job)
    assert len(steps) == 3
    assert all("env" not in step for step in steps)
    assert steps[0]["with"] == {
        "repository": "edithatogo/liquid-finetune",
        "ref": COLAB_SOURCE,
        "path": "colab-qualification",
        "persist-credentials": False,
        "submodules": False,
        "fetch-depth": 1,
    }
    python_setup = require_object(steps[1]["with"], context="Python setup")
    assert set(python_setup) == {"python-version"}
    python_version = python_setup["python-version"]
    assert isinstance(python_version, str)
    # Permit stable patch pins from Renovate within the qualified Python minor.
    assert re.fullmatch(r"3\.12(?:\.(?:0|[1-9][0-9]*))?", python_version)
    assert steps[2]["working-directory"] == "colab-qualification"
    assert steps[2]["shell"] == "bash"
    assert steps[2]["run"] == "\n".join(
        [
            "set -euo pipefail",
            "umask 077",
            f"test \"$(git rev-parse HEAD)\" = '{COLAB_SOURCE}'",
            "printf 'Qualification source: %s\\n' \"$(git rev-parse HEAD)\"",
            "python --version",
            "for suite in test_colab_ci.py test_public_lifecycle.py test_cpu_qualification.py; do",
            '  env -i PATH="$PATH" HOME="$RUNNER_TEMP" TMPDIR="$RUNNER_TEMP" PYTHONNOUSERSITE=1 \\',
            '    timeout --kill-after=10s 180s python -B "fork-qualification/$suite" -v',
            "done",
            "",
        ]
    )


def test_maintenance_plan_reuses_pinned_central_code_without_write_authority() -> None:
    workflow = _workflow("pr-integration-plan.yml")
    assert workflow["on"] == {
        "schedule": [{"cron": "17 */6 * * *"}],
        "workflow_dispatch": None,
        "push": {"branches": ["master"]},
    }
    assert workflow["permissions"] == {"contents": "read"}
    job = _job(workflow, "plan")
    assert job["if"] == (
        "github.repository == 'edithatogo/rcagent' && github.ref == 'refs/heads/master' && "
        "github.event.repository.default_branch == 'master'"
    )
    assert job["permissions"] == {
        "contents": "read",
        "pull-requests": "read",
        "checks": "read",
        "statuses": "read",
    }
    assert job["timeout-minutes"] == 10
    assert workflow["concurrency"] == {
        "group": "pr-integration-plan",
        "cancel-in-progress": False,
    }
    steps = _pinned_steps(job)
    assert len(steps) == 6
    assert steps[0]["with"] == {
        "repository": "edithatogo/repository-standards",
        "ref": STANDARDS,
        "persist-credentials": False,
        "submodules": False,
        "fetch-depth": 1,
        "path": "standards",
    }
    assert steps[2]["run"] == (
        "set -euo pipefail\n"
        f"test \"$(git -C standards rev-parse HEAD)\" = '{STANDARDS}'\n"
        "PYTHONPATH=standards/scripts python -m unittest discover -s standards/tests "
        "-p test_pr_integration_plan.py -v\n"
    )
    assert steps[3]["env"] == {"GH_TOKEN": "${{ github.token }}"}
    observation = steps[3]["run"]
    assert isinstance(observation, str)
    assert 'gh pr list --repo "$GITHUB_REPOSITORY" --state open --limit 101' in observation
    assert 'head -c 4194305 > "$RUNNER_TEMP/pr-observations.json"' in observation
    assert steps[4]["env"] == {"DEFAULT_BRANCH": "${{ github.event.repository.default_branch }}"}
    plan = steps[4]["run"]
    assert isinstance(plan, str)
    assert "python standards/scripts/pr_integration_plan.py" in plan
    assert '--revision "$(git -C standards rev-parse HEAD)"' in plan
    assert '--default-branch "$DEFAULT_BRANCH"' in plan
    for step in steps:
        assert "gh pr merge" not in str(step)
        assert "gh run rerun" not in str(step)
        assert "git push" not in str(step)
    assert require_object(steps[5]["with"], context="artifact")["path"] == (
        "${{ runner.temp }}/pr-integration-plan.json"
    )


def test_owner_maintenance_is_manual_and_defaults_to_a_preview() -> None:
    workflow = _workflow("local-agent-maintenance.yml")
    assert workflow["permissions"] == {}
    events = require_object(workflow["on"], context="triggers")
    assert set(events) == {"workflow_dispatch"}
    dispatch = require_object(events["workflow_dispatch"], context="dispatch")
    inputs = require_object(dispatch["inputs"], context="inputs")
    for name, default in (("dry_run", True), ("allow_write_branch", False)):
        option = require_object(inputs[name], context=name)
        assert option["type"] == "boolean"
        assert option["default"] is default

    job = _job(workflow, "maintain")
    pin = "06cbb4d763719f0ef00ea22b519c9f496482b8de"
    assert job["uses"] == (
        "edithatogo/repository-standards/.github/workflows/local-agent-maintenance.yml@" + pin
    )
    assert job["if"] == (
        "github.event.repository.private == false && "
        "github.repository_owner_id == '15080672' && "
        "github.actor_id == github.repository_owner_id && "
        "github.triggering_actor == github.repository_owner && "
        "github.ref == format('refs/heads/{0}', github.event.repository.default_branch)"
    )
    assert job["cache-mode"] == "read"
    assert "secrets" not in job
    assert job["permissions"] == {
        "contents": "write",
        "issues": "read",
        "pull-requests": "read",
    }
    options = require_object(job["with"], context="maintenance inputs")
    assert options["standards_ref"] == pin
    assert options["runner_os"] == "ubuntu-latest"
    assert options["dry_run"] == "${{ inputs.dry_run != false }}"
    assert options["allow_write_branch"] == "${{ inputs.allow_write_branch == true }}"
    assert "allow_write_pr" not in options
    assert (
        options["precheck_command"] == "python3 -B -m tools.validate_repository && git diff --check"
    )


def test_conflict_observer_keeps_completed_only_wakeup_and_read_only_pin() -> None:
    workflow = _workflow("merge-conflict-reconcile.yml")
    triggers = require_object(workflow["on"], context="triggers")
    assert not {"pull_request", "pull_request_target"} & triggers.keys()
    wakeup = require_object(triggers["workflow_run"], context="wakeup")
    assert wakeup["types"] == ["completed"]
    subscriptions = wakeup["workflows"]
    assert is_array(subscriptions)
    names = [name for name in subscriptions if isinstance(name, str)]
    assert names
    assert len(set(names)) == len(subscriptions)
    assert "Quality" in names
    assert all(not any(character in name for character in "*?[]") for name in names)
    available = {_workflow(path.name).get("name") for path in WORKFLOWS.glob("*.yml")}
    assert set(names) <= available
    assert not {
        "Merge conflict reconciliation",
        "Estate merge conflict reconciliation",
        "Reusable merge conflict reconciliation",
    } & set(names)
    assert workflow["permissions"] == {"contents": "read", "pull-requests": "read"}
    job = _job(workflow, "reconcile")
    assert set(job) == {"if", "uses", "with", "cache-mode"}
    assert job["cache-mode"] == "none"
    pin = require_object(job["with"], context="pin")["standards_revision"]
    assert isinstance(pin, str)
    assert re.fullmatch(r"[0-9a-f]{40}", pin)
    assert job["uses"] == (
        "edithatogo/repository-standards/.github/workflows/reusable-merge-conflict-reconcile.yml@"
        + pin
    )
    guard = job["if"]
    assert isinstance(guard, str)
    assert "github.event.workflow_run.name != 'Merge conflict reconciliation'" in guard
