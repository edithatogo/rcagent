"""Scoped PR289 role checks. Authored unit objects grant no execution authority."""

from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path('/workspace/scratch/abdfe2826e84/rcagent')
OUT = Path(__file__).resolve().parent
REVISION = '1806c4820492dd77e50dc1574fdec90ccca3d598'
TREE = 'fcf83e746c71bb7ef193f45fe13dfafa93a20680'
sys.path.insert(0, str(ROOT / 'evaluation/results/cognitive-autopsy-structured-20261220'))

import receiving as gate
import receiving_check as fixtures

checks = []


def check(name, action):
    try:
        result = action()
        if result is False:
            raise AssertionError('check returned false')
    except Exception as exc:
        checks.append({'name': name, 'status': 'failed', 'error': type(exc).__name__, 'detail': str(exc)})
    else:
        checks.append({'name': name, 'status': 'passed'})


def rejected(action):
    try:
        action()
    except ValueError as exc:
        return str(exc).startswith(gate.ERROR + ': ')
    return False


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


assert git('rev-parse', 'HEAD') == REVISION
assert git('rev-parse', REVISION + '^{tree}') == TREE
assert not git('status', '--porcelain')
assert Path(gate.__file__).resolve() == ROOT / gate.DIRECTORY / 'receiving.py'
before_snapshot = fixtures.snapshot(ROOT, gate.ENTRY_SOURCES)
actual_authorization_before = gate.file_bytes(ROOT, gate.AUTH_PATH)
actual_authorization = gate.read(ROOT, gate.AUTH_PATH)
check('actual_authorization_is_exact_prepare_false', lambda: gate.canonical(actual_authorization) == gate.canonical(gate.PREPARE))
check('actual_48_frozen_sources_23_file_bundle_and_both_plans_verify', lambda: gate.verify_frozen(ROOT))

review_bindings = {
    'review_sha256': gate.digest(gate.file_bytes(ROOT, gate.PLAN_REVIEW)),
    'receiving_review_sha256': gate.digest(gate.file_bytes(ROOT, gate.ENTRY_REVIEW)),
}
check('actual_plan_and_receiving_reviews_bind_exact_frozen_and_entry_sources', lambda: gate.verify_reviews(ROOT, review_bindings))

before, after = '1' * 40, '2' * 40
event = fixtures.event(before, after)
authorization = fixtures.authorization(before)
state = gate.GitState(after, (before,), (gate.AUTH_PATH,), (), True, True)


def phase(payload=event, current=authorization, previous=gate.PREPARE, attempt='1', number='7', history=state):
    return gate.phase_for_event(payload, current, previous, run_attempt=attempt, run_number=number, state=history)


check('authored_positive_transition_returns_execute_string_only', lambda: phase() == 'execute')
check('authored_prepare_update_stays_closed', lambda: phase(current=gate.PREPARE) == 'skip')
check('authored_opened_event_stays_closed', lambda: phase(payload={**event, 'action': 'opened'}) == 'skip')
check('authored_post_execution_update_stays_closed', lambda: phase(previous=authorization) == 'skip')
for number in ('6', '8'):
    check('another_run_number_' + number + '_stays_closed', lambda number=number: phase(number=number) == 'skip')
check('same_run_second_attempt_stays_closed', lambda: phase(attempt='2') == 'skip')
check('expected_receiving_workflow_path_accepted', lambda: gate.matching_workflow(gate.REPOSITORY + '/' + gate.WORKFLOW + '@refs/pull/289/merge'))
check('different_workflow_with_same_ordinal_rejected', lambda: not gate.matching_workflow(gate.REPOSITORY + '/.github/workflows/other.yml@refs/pull/289/merge'))
check('missing_workflow_ref_rejected', lambda: not gate.matching_workflow(None))

for name, location, key, value in (
    ('private_repository', 'repository', 'private', True),
    ('foreign_repository', 'repository', 'full_name', 'synthetic/other'),
    ('foreign_head', 'head_repo', 'full_name', 'synthetic/other'),
    ('other_branch', 'head', 'ref', 'synthetic-other-branch'),
    ('foreign_base', 'base_repo', 'full_name', 'synthetic/other'),
    ('other_base_branch', 'base', 'ref', 'synthetic-base'),
):
    changed = deepcopy(event)
    if location == 'repository':
        row = changed['repository']
    elif location.endswith('_repo'):
        row = changed['pull_request'][location.removesuffix('_repo')]['repo']
    else:
        row = changed['pull_request'][location]
    row[key] = value
    check(name + '_stays_closed', lambda changed=changed: phase(payload=changed) == 'skip')

for name, changed in (
    ('wrong_parent', replace(state, parents=('3' * 40,))),
    ('merge_child', replace(state, parents=(before, '3' * 40))),
    ('additional_source_edit', replace(state, changed_paths=(gate.AUTH_PATH, gate.ENTRY_SOURCES[1]))),
    ('prior_authorization_rearm', replace(state, authorization_history=('3' * 40,))),
    ('dirty_tracked_tree', replace(state, tracked_tree_clean=False)),
):
    check(name + '_rejected', lambda changed=changed: rejected(lambda: phase(history=changed)))

for name in gate.REQUIRED_CI:
    changed = deepcopy(authorization)
    changed['prepared_ci']['checks'] = [row for row in changed['prepared_ci']['checks'] if row['name'] != name]
    check('missing_required_ci_' + name + '_rejected', lambda changed=changed: rejected(lambda: phase(current=changed)))
changed = deepcopy(authorization)
changed['prepared_ci']['head_sha'] = '3' * 40
check('ci_for_another_prepared_head_rejected', lambda: rejected(lambda: phase(current=changed)))


def frozen_environment():
    allowed = {'DO_NOT_TRACK', 'HF_HOME', 'HF_HUB_DISABLE_TELEMETRY', 'HF_HUB_OFFLINE',
               'LANG', 'LC_ALL', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS',
               'PATH', 'PYTHONHASHSEED', 'PYTHONNOUSERSITE', 'PYTHONPATH', 'TMPDIR',
               'TOKENIZERS_PARALLELISM', 'TORCH_HOME', 'TRANSFORMERS_OFFLINE'}
    for arm in ('free', 'constrained'):
        plan = gate.read(ROOT, gate.DIRECTORY + '/frozen/' + arm + '/run-plan.json')
        settings = gate.read(ROOT, gate.DIRECTORY + '/frozen/' + arm + '/settings.json')
        assert plan['privacy_mode'] == 'generated-synthetic-only'
        assert len(plan['artifacts']) == 64 and len(plan['attempts']) == 5
        assert settings['device'] == 'cpu'
        assert settings['resource_limits']['minimum_host_available_bytes'] == 4294967296
        for attempt in plan['attempts']:
            env = attempt['environment']
            assert set(env) == allowed
            assert env['HF_HUB_OFFLINE'] == env['TRANSFORMERS_OFFLINE'] == '1'
            assert env['HF_HUB_DISABLE_TELEMETRY'] == env['DO_NOT_TRACK'] == '1'
            assert attempt['timeout_seconds'] == 120
    return True


check('all_ten_frozen_workers_keep_public_cpu_bounds_and_no_credential_environment', frozen_environment)


def actual_prepare_gate(action, event_name='pull_request'):
    payload = {**event, 'action': action}
    event_path = OUT / ('event-' + action + '.json')
    event_path.write_text(json.dumps(payload), encoding='utf-8')
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', GITHUB_EVENT_NAME=event_name,
               GITHUB_EVENT_PATH=str(event_path), GITHUB_RUN_ATTEMPT='1', GITHUB_RUN_NUMBER='7')
    command = [sys.executable, '-B', str(ROOT / gate.DIRECTORY / 'receiving.py'), 'gate']
    result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
    return result.returncode == 0 and result.stdout == 'phase=skip\n' and result.stderr == ''


check('actual_prepare_gate_opened_skips_before_runtime_or_review_calls', lambda: actual_prepare_gate('opened'))
check('actual_prepare_gate_synchronize_skips_before_runtime_or_review_calls', lambda: actual_prepare_gate('synchronize'))
check('actual_non_pr_event_skips', lambda: actual_prepare_gate('push', 'push'))
check('entry_source_bytes_unchanged_after_checks', lambda: fixtures.snapshot(ROOT, gate.ENTRY_SOURCES) == before_snapshot)
check('authorization_bytes_unchanged_after_checks', lambda: gate.file_bytes(ROOT, gate.AUTH_PATH) == actual_authorization_before)
check('reviewed_checkout_still_clean_at_exact_head', lambda: not git('status', '--porcelain') and git('rev-parse', 'HEAD') == REVISION)

receipt = {
    'schema_version': 'cognitive-autopsy-receiving-safety-check-1.0',
    'observed_at_utc': datetime.now(timezone.utc).isoformat(),
    'revision': REVISION, 'tree': TREE, 'command': [sys.executable, '-B', str(Path(__file__).resolve())],
    'runtime': {'executable': sys.executable, 'python_version': sys.version},
    'source_snapshot': before_snapshot,
    'status': 'passed' if all(row['status'] == 'passed' for row in checks) else 'failed',
    'checks_passed': sum(row['status'] == 'passed' for row in checks),
    'checks_failed': sum(row['status'] == 'failed' for row in checks), 'checks': checks,
    'scope': 'Selective stdlib safety checks. Positive authority objects are authored unit fixtures only; the actual authorization remains prepare/false.',
    'model_calls': 0, 'model_loads': 0, 'runtime_installs': 0, 'network_calls': 0,
    'workflow_triggers': 0, 'implementation_edits': 0, 'commits': 0,
}
path = OUT / 'safety-check-results.json'
path.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'path': str(path), 'sha256': sha256(path.read_bytes()).hexdigest(),
                  'status': receipt['status'], 'passed': receipt['checks_passed'],
                  'failed': receipt['checks_failed']}))
raise SystemExit(0 if receipt['status'] == 'passed' else 1)
