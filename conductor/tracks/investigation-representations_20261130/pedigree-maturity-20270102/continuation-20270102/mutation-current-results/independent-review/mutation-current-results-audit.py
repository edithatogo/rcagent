"""Independent read-only audit of the current 14-target functional replay."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess
import zipfile

ROOT = Path('/workspace/scratch/3dbb751abb4c/evidence/mutation-current-attempt-1')
REPO = Path('/tmp/pedigree-receiving-recovery-3dbb')
OWN = Path(__file__).parent
CONTINUATION = REPO / 'conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/continuation-20270102'
RETAINED = CONTINUATION / 'mutation-current-results'
failures = []

def read(path):
    return json.loads(path.read_text())

def sha(data):
    return hashlib.sha256(data).hexdigest()

def check(condition, label):
    if not condition:
        failures.append(label)

def date(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))

def named_result(text, name):
    lines = text.splitlines()
    indices = [i for i, line in enumerate(lines) if re.match(r'^(?:not ok|ok) \d+ - ', line) and line.split(' - ', 1)[1] == name]
    if len(indices) != 1:
        return None
    start = indices[0]
    end = next((i for i in range(start + 1, len(lines)) if re.match(r'^(?:not ok|ok) \d+ - ', lines[i])), len(lines))
    labels = []
    diagnostic = lines[start + 1:end]
    if '  ---' in diagnostic and '  ...' in diagnostic:
        for line in diagnostic[diagnostic.index('  ---') + 1:diagnostic.index('  ...')]:
            match = re.fullmatch(r"  (?:name|code): ['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?", line)
            if match:
                labels.append(match.group(1))
    return {'passed': lines[start].startswith('ok '), 'labels': labels}

manifest = read(ROOT / 'artifact-manifest.json')
frozen_bytes = (ROOT / 'frozen-manifest.json').read_bytes()
frozen = json.loads(frozen_bytes)
environment = read(ROOT / 'environment.json')
summary = read(ROOT / 'summary.json')
panel = read(OWN / 'mutation-v2-closure-panel.json')
check(sha(frozen_bytes) == '604c4c6115ea2e76ca0b2e1e0221f8a94863095bf2cdb23fc9b553f3cdf488d8', 'exact accepted freeze')
check(frozen_bytes == (CONTINUATION / 'mutation-current-v2/freeze-current.json').read_bytes(), 'retained preparation freeze equality')
check(frozen['runner_sha256'] == environment['runner_sha256'] == panel['runnerSha256'] == sha((CONTINUATION / 'mutation-current-v2/run-mutations.py').read_bytes()), 'reviewed runner binding')
check(date(frozen['frozen_at_utc']) < date(panel['reviewedAtUtc']) < date(environment['started_at_utc']) < date(summary['finished_at_utc']), 'prospective freeze and review ordering')
check(frozen['production_revision'] == frozen['oracle_revision'] == environment['production_revision'] == summary['production_revision'] == 'da2760e8381bcb409c442703941c242c178e1768', 'exact product/test revision')
check(frozen['oracle_overlay_paths'] == [], 'no historical test overlay')
check((ROOT / 'summary.json').read_bytes() == (RETAINED / 'summary.json').read_bytes(), 'committed summary equality')
check((ROOT / 'artifact-manifest.json').read_bytes() == (RETAINED / 'artifact-manifest.json').read_bytes(), 'committed manifest equality')

for item in frozen['inventory']:
    data = subprocess.check_output(['git', 'show', item['revision'] + ':' + frozen['package_path'] + '/' + item['path']], cwd=REPO)
    check(len(data) == item['bytes'] and sha(data) == item['sha256'], 'frozen Git inventory: ' + item['path'])

archive = RETAINED / 'attempt-1-raw.zip'
with zipfile.ZipFile(archive) as z:
    check(len(z.namelist()) == len(manifest['files']) + 1, 'raw archive denominator')
    for item in manifest['files']:
        data = (ROOT / item['path']).read_bytes()
        check(len(data) == item['bytes'] and sha(data) == item['sha256'], 'raw manifest: ' + item['path'])
        check(z.read(item['path']) == data, 'archived raw bytes: ' + item['path'])
    check(z.read('artifact-manifest.json') == (ROOT / 'artifact-manifest.json').read_bytes(), 'archived manifest bytes')

allowed = set(frozen['accepted_named_failure_labels'])
targets = []
process_count = 0
for target in frozen['targets']:
    root = ROOT / target['id']
    row = read(root / 'result.json')
    observations = {}
    for stage in ['baseline', 'syntax', 'mutant']:
        process = read(root / (stage + '.json'))
        process_count += 1
        check(process['stage'] == 'completed' and isinstance(process['pid'], int) and process['pid'] > 0 and process['timeout_seconds'] == 60 and process['timed_out'] is False, target['id'] + ': ' + stage + ' completion')
        check(date(process['started_at_utc']) < date(process['finished_at_utc']), target['id'] + ': ' + stage + ' time order')
        for stream in ['stdout', 'stderr']:
            data = (root / process[stream]['path']).read_bytes()
            check(len(data) == process[stream]['bytes'] and sha(data) == process[stream]['sha256'], target['id'] + ': ' + stage + ' ' + stream)
        expected_command = ['node', '--check', target['source_path']] if stage == 'syntax' else target['command']
        check(process['command'] == expected_command, target['id'] + ': exact ' + stage + ' command')
        text = (root / process['stdout']['path']).read_text()
        selected = named_result(text, target['test_name']) if stage != 'syntax' else None
        if stage == 'baseline':
            check(process['exit_code'] == 0 and selected is not None and selected['passed'], target['id'] + ': passing exact selected baseline')
        elif stage == 'syntax':
            check(process['exit_code'] == 0, target['id'] + ': syntax acceptance')
        else:
            check(process['exit_code'] == 1 and selected is not None and not selected['passed'] and bool(set(selected['labels']) & allowed), target['id'] + ': accepted top-level named failure')
        observations[stage] = {'exitCode': process['exit_code'], 'pid': process['pid'], 'namedResult': selected, 'elapsedSeconds': process['elapsed_seconds']}
    mutated = root / (Path(target['source_path']).stem + '.mutated.mjs')
    check(sha(mutated.read_bytes()) == target['mutated_source_sha256'] == row['mutated_source_sha256'], target['id'] + ': exact frozen replacement')
    check(row['classification'] == 'killed' and row['baseline_classification'] == 'baseline_passed', target['id'] + ': recorded classification agrees')
    check(row == next(x for x in summary['results'] if x['id'] == target['id']), target['id'] + ': summary row equality')
    targets.append({'id': target['id'], 'group': target['group'], 'classificationReconciled': 'killed', 'processes': observations})

planned = read(ROOT / 'planned-targets.json')
check(planned['denominator'] == frozen['planned_targets'] == len(targets) == summary['frozen_denominator'] == summary['observed_targets'] == 14, 'full frozen denominator')
check([x['id'] for x in planned['targets']] == [x['id'] for x in frozen['targets']], 'planned target identities')
check(summary['counts'] == {'killed': 14} and summary['passing_baselines'] == 14 and summary['gate_passed'] is True, 'summary total')
check(summary['original_protocol_counts'] == {'killed': 12} and summary['oracle_control_counts'] == {'killed': 2}, '12 plus 2 reporting')
audit = {'schemaVersion': 1, 'scope': 'Independent read-only audit; no product or mutation rerun',
         'recordedAtUtc': datetime.now(timezone.utc).isoformat(), 'status': 'pass' if not failures else 'fail',
         'productionRevision': frozen['production_revision'], 'freezeSha256': sha(frozen_bytes),
         'runnerSha256': frozen['runner_sha256'], 'frozenGitFilesRehashed': len(frozen['inventory']),
         'rawFilesRehashedAndZipCompared': len(manifest['files']), 'archiveBytes': archive.stat().st_size,
         'archiveSha256': sha(archive.read_bytes()), 'processReceiptsRehashed': process_count,
         'targets': targets, 'failures': failures, 'productInvocationsByAudit': 0,
         'limits': ['Hand-selected functional-fault sensitivity only; not general mutation coverage.',
                    'Thirteen accepted failures are assertion errors; the non-genetic analytical exclusion target is an accepted domain exception.',
                    'Results do not erase separate held-out failures or establish 1.0, human or clinical acceptance.']}
(OWN / 'mutation-current-results-audit.json').write_text(json.dumps(audit, indent=2) + '\n')
print(json.dumps({k: audit[k] for k in ['status', 'productionRevision', 'frozenGitFilesRehashed', 'rawFilesRehashedAndZipCompared', 'processReceiptsRehashed', 'archiveSha256', 'failures']}, indent=2))
raise SystemExit(0 if not failures else 1)
