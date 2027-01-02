"""Verify retained manifests and archive bytes. Executes no evidence producer."""
import collections
import io
import json
from pathlib import Path
import zipfile
from audit_support import CBASE, E, F, P, PINS, Evidence, blob_id, digest, now, save

ev = Evidence()
rows = []
exceptions = []
archive_rows = []
initial = {r: ev.snapshot(r) for r in ['R', 'M', 'C']}


def check(group, location, data, expected):
    if isinstance(expected, str):
        expected = {'sha256': expected}
    wanted = {k: expected[k] for k in ['sha256', 'bytes', 'git_blob_sha1'] if k in expected}
    row = {'group': group, 'location': location, 'expected': wanted,
           'actual': {'bytes': len(data), 'sha256': digest(data)}}
    checks = [row['actual']['sha256'] == expected['sha256']]
    if 'bytes' in expected:
        checks.append(len(data) == expected['bytes'])
    if 'git_blob_sha1' in expected:
        row['actual']['git_blob_sha1'] = blob_id(data)
        checks.append(row['actual']['git_blob_sha1'] == expected['git_blob_sha1'])
    row['passed'] = all(checks)
    rows.append(row)


def filemap(group, repo, base, mapping, rev=None):
    if isinstance(mapping, list):
        mapping = {x['path']: x for x in mapping}
    for name, expected in mapping.items():
        rel = str(Path(base) / name) if base else name
        location = {'repo': repo, 'revision': rev or PINS[repo], 'path': rel}
        try:
            check(group, location, ev.read(repo, rel, rev), expected)
        except (FileNotFoundError, RuntimeError) as error:
            exceptions.append({'group': group, 'location': location, 'error': str(error)})


for repo in ['R', 'M']:
    filemap(repo + '_research_manifest', repo, E, ev.load(repo, E + '/evidence-manifest.json')['files'])
filemap('E5_bundle_manifest', 'R', F, ev.load('R', F + '/manifest.json')['files'])
primary = ev.load('R', F + '/primary-freeze.json')
filemap('E5_primary_freeze_current', 'R', F, primary['files'])
filemap('E5_primary_freeze_original_commit', 'R', F, primary['files'], '2a28bb91794793f5cc0214f08f0e924023047d7a')
submission = ev.load('R', F + '/original/submissions-freeze.json')
filemap('E5_original_submissions', 'R', F + '/original', submission['files'])
for item in submission['files']:
    filemap('E5_dispatch_prompts', 'R', F + '/original',
            {item['readerId'] + '-dispatch-prompt.txt': item['dispatchPromptSha256']})
derived = ev.load('R', F + '/derived/derivation-receipt.json')
filemap('E5_derived_output_hashes', 'R', F + '/derived', derived['outputs'])
assets = ev.load('R', E + '/freeze-e5-assets-v2.json')
filemap('E5_current_methods', 'R', E, assets['methodFiles'])
filemap('E5_methods_at_asset_freeze', 'R', E, assets['methodFiles'], '37b6eb8e480ed489e6a65e0ee0a48db604e86001')

pairs = [
    ('e3-v1b-interrupted-raw.zip', 'e3-v1b-interrupted/raw-manifest.json'),
    ('e3-v1c-raw.zip', 'e3-v1c-raw-manifest.json'),
    ('e3-v1d-raw.zip', 'e3-v1d-raw-manifest.json'),
    ('e4-raw.zip', 'e4-raw-manifest.json'),
    ('scalability-v1-raw.zip', 'scalability-v1-raw-manifest.json'),
    ('e5-development-v2b.zip', 'e5-development-v2b-file-manifest.json'),
    ('e5-preparation-v2b-raw.zip', 'e5-preparation-v2b-file-manifest.json'),
    ('e5-preparation-v2c-raw.zip', 'e5-preparation-v2c-file-manifest.json'),
    ('integrated-applicability-v1-raw.zip', 'integrated-applicability-v1-file-manifest.json'),
]
for archive_name, manifest_name in pairs:
    rel = E + '/evidence/' + archive_name
    manifest = ev.load('R', E + '/evidence/' + manifest_name)
    data = ev.read('R', rel)
    if 'archiveSha256' in manifest:
        check('archive_container_hashes', {'repo': 'R', 'path': rel}, data, manifest['archiveSha256'])
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = [x for x in z.namelist() if not x.endswith('/')]
        declared = manifest['files']
        member = {'archive': rel, 'manifest': E + '/evidence/' + manifest_name,
                  'declared_members': len(declared), 'observed_members': len(names),
                  'missing': sorted(set(declared) - set(names)),
                  'extra': sorted(set(names) - set(declared)),
                  'duplicates': [n for n, count in collections.Counter(names).items() if count > 1]}
        archive_rows.append(member)
        for name, expected in declared.items():
            if name not in names:
                continue
            raw = z.read(name)
            check('archive_members:' + archive_name, {'repo': 'R', 'archive': rel, 'member': name}, raw, expected)
            if archive_name == 'e5-preparation-v2c-raw.zip':
                check('E5_asset_freeze_members', {'repo': 'R', 'archive': rel, 'member': name}, raw, assets['assets'][name])

for group, rel in [
    ('E1_review_artifact_manifest', 'receiving-evidence/e1-independent-review/artifact-manifest.json'),
    ('E2_mutation_artifact_manifest', 'experiments/e2/mutation/artifact-manifest.json'),
    ('evidence_integration_artifact_manifest', 'evidence-integration/artifact-manifest.json'),
]:
    full = P + '/' + rel
    filemap(group, 'M', str(Path(full).parent), ev.load('M', full)['files'])

e1 = ev.load('M', P + '/receiving-evidence/standards-evidence/e1-result.json')
filemap('E1_result_output_hashes', 'M', P + '/receiving-evidence/standards-evidence', e1['outputs'])
filemap('E1_result_protocol_hash', 'M', P + '/receiving-evidence/standards-evidence', {'e1-protocol.json': e1['protocolSha256']})
e2 = ev.load('M', E + '/e2/RESULTS.json')
e2_names = [x for x in ev.tree('M') if x.startswith(E + '/e2/attempt-3/')]
tap_matches = []
for name in e2_names:
    if name.endswith(('.tap', '.log', '.txt')):
        data = ev.read('M', name)
        if digest(data) == e2['tapSha256']:
            check('E2_final_TAP_hash', {'repo': 'M', 'path': name}, data, e2['tapSha256'])
            tap_matches.append(name)
if len(tap_matches) != 1:
    exceptions.append({'group': 'E2_final_TAP_hash', 'matches': tap_matches, 'error': 'Expected one retained matching final TAP'})
mutation = ev.load('M', E + '/e2/mutation/freeze-1.json')
for item in mutation['inventory']:
    filemap('E2_mutation_frozen_source_inventory', 'M', mutation['package_path'], {item['path']: item}, item['revision'])

claim_map = ev.load('M', P + '/manuscript/Claim_evidence_map.json')
for claim in claim_map['claims']:
    filemap('manuscript_claim:' + claim['id'], 'M', P, claim['artifacts'])
    if claim['id'] in {'C05', 'C06', 'C07', 'C08', 'C09'}:
        filemap('research_manuscript_copy_parity:' + claim['id'], 'R', P, claim['artifacts'])
for name in ['Manuscript.md', 'Supplementary_materials.md', 'Claim_evidence_map.csv', 'Claim_evidence_map.md']:
    ev.read('M', P + '/manuscript/' + name)

c_freeze = ev.load('C', CBASE + '/preparation-freeze-v1.json')
filemap('C_original_preparation_freeze', 'C', '', c_freeze['files'], '5a6acda428b28d53a6740da8b628a7ed99ae6ee8')
filemap('C_source_fixtures', 'C', CBASE, ev.load('C', CBASE + '/sources-manifest.json')['files'])
reconcile = ev.load('C', CBASE + '/late-e5-reconciliation/reconciliation.json')
for item in reconcile['files']:
    filemap('C_E5_copies', 'C', CBASE + '/late-e5-reconciliation', {item['copied_path']: item})
    filemap('C_E5_originals', 'R', '', {item['source_path']: item})
c_e3 = ev.load('C', CBASE + '/late-e3-reconciliation.json')
filemap('C_E3_source_binding', 'R', '', {c_e3['source_record_path']:
        {'sha256': c_e3['source_record_sha256'], 'bytes': c_e3['source_record_bytes']}})

groups = {}
for group in sorted({r['group'] for r in rows} | {r['group'] for r in exceptions}):
    selected = [r for r in rows if r['group'] == group]
    groups[group] = {'checked': len(selected), 'passed': sum(r['passed'] for r in selected),
                     'failed': sum(not r['passed'] for r in selected),
                     'unresolved': sum(r['group'] == group for r in exceptions)}
final = {r: ev.snapshot(r) for r in ['R', 'M', 'C']}
membership_issues = [r for r in archive_rows if r['missing'] or r['extra'] or r['duplicates']]
summary = {'completed_at_utc': now(), 'checks': len(rows), 'passed': sum(r['passed'] for r in rows),
           'failed': sum(not r['passed'] for r in rows), 'unresolved': len(exceptions),
           'groups': groups, 'archive_membership': archive_rows,
           'archive_membership_issues': len(membership_issues),
           'snapshots_before': initial, 'snapshots_after': final,
           'source_snapshot_state_unchanged': initial == final,
           'unique_pinned_files_read': len(ev.reads)}
save('hash-verification.json', {'schema_version': 1, 'summary': summary, 'checks': rows,
     'exceptions': exceptions, 'source_files': list(ev.reads.values()),
     'limits': ['Integrity and retained-output verification only; no producer, comparator or model rerun.',
                'Historical freezes are compared at their recorded commits, not silently against amended current files.',
                'E1/E2 hashes and output counts do not establish combined scientific, clinical or release acceptance.']})
save('hash-summary.json', summary)
save('hash-git-commands.json', ev.commands)
print(json.dumps(summary, indent=2))
if exceptions or any(not r['passed'] for r in rows) or membership_issues or initial != final:
    print('FAILED_CHECKS', json.dumps([r for r in rows if not r['passed']], indent=2))
    print('EXCEPTIONS', json.dumps(exceptions, indent=2))
    raise SystemExit(1)
