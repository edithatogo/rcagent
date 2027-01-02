"""Read-only binding audit of D's current manuscript files and preserved evidence."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
from audit_support import OUT, P, E, F, CBASE, Evidence, blob_id, digest, now, save

root = Path('/home/agent/cm01-d/rcagent')
git_records = []


def git(*args):
    cmd = ['git', '--no-optional-locks', *args]
    r = subprocess.run(cmd, cwd=root, capture_output=True)
    number = len(git_records) + 1
    rec = {'argv': cmd, 'cwd': str(root), 'exit_code': r.returncode}
    for stream, b in [('stdout', r.stdout), ('stderr', r.stderr)]:
        rel = 'logs/current-D-git-' + str(number).zfill(2) + '.' + stream + '.log.gz'
        (OUT / rel).write_bytes(gzip.compress(b, mtime=0))
        rec[stream + '_path'] = rel
        rec[stream + '_sha256'] = digest(b)
    git_records.append(rec)
    if r.returncode:
        raise RuntimeError(rec)
    return r.stdout


head = git('rev-parse', 'HEAD').decode().strip()
status_before = git('status', '--porcelain=v1', '--untracked-files=all').decode()
tree = {r.split(b'\t', 1)[1].decode(): r.split(b'\t', 1)[0].split()[2].decode()
        for r in git('ls-tree', '-rz', head).split(b'\0') if r}
document_bytes = {}
documents = []
for name in ['Manuscript.md', 'Supplementary_materials.md', 'Claim_evidence_map.json', 'Claim_evidence_map.csv', 'Claim_evidence_map.md']:
    rel = P + '/manuscript/' + name
    b = (root / rel).read_bytes()
    document_bytes[name] = b
    documents.append({'path': rel, 'bytes': len(b), 'sha256': digest(b), 'git_blob_of_reviewed_bytes': blob_id(b),
                      'HEAD_blob': tree.get(rel), 'matches_HEAD': blob_id(b) == tree.get(rel),
                      'scope': 'Current working-tree bytes, not automatically the bytes at HEAD.'})
mapping = json.loads(document_bytes['Claim_evidence_map.json'])
csv_rows = list(csv.DictReader(io.StringIO(document_bytes['Claim_evidence_map.csv'].decode())))
fields = list(csv_rows[0])
field_aliases = {
    'claim_id': ['claim_id', 'id'], 'claim': ['claim', 'title'],
    'observed_result': ['observed_result', 'result'], 'input_revision': ['input_revision', 'inputRevision'],
    'artifact': ['artifact', 'path'], 'bytes': ['bytes'], 'sha256': ['sha256'], 'limits': ['limits'],
}
resolved_fields = {logical: next(k for k in aliases if k in fields) for logical, aliases in field_aliases.items()}
canonical_csv = [{logical: row[actual] for logical, actual in resolved_fields.items()} for row in csv_rows]
expected_csv = []
artifact_checks = []
path_only = []
for claim in mapping['claims']:
    artifacts = claim['artifacts']
    csv_artifacts = artifacts or [{'path': claim.get('repositoryEvidencePath', ''), 'bytes': '', 'sha256': ''}]
    for artifact in csv_artifacts:
        expected_csv.append({'claim_id': claim['id'], 'claim': claim['title'], 'observed_result': claim['result'],
                             'input_revision': claim['inputRevision'], 'artifact': artifact['path'],
                             'bytes': str(artifact['bytes']), 'sha256': artifact['sha256'], 'limits': claim['limits']})
    for artifact in artifacts:
        path = (root / P / artifact['path']).resolve()
        rel = str(path.relative_to(root.resolve()))
        b = path.read_bytes()
        observed = {'bytes': len(b), 'sha256': digest(b)}
        wanted = {k: artifact[k] for k in ['bytes', 'sha256']}
        artifact_checks.append({'claim_id': claim['id'], 'path': rel,
                                'expected': wanted, 'actual': observed, 'passed': observed == wanted,
                                'matches_HEAD': blob_id(b) == tree.get(rel)})
    if not artifacts:
        rel = claim.get('repositoryEvidencePath')
        b = (root / rel).read_bytes() if rel else b''
        path_only.append({'claim_id': claim['id'], 'path': rel, 'bytes': len(b), 'sha256': digest(b),
                          'status': 'Present but not hash/size-bound by this claim map.',
                          'proposed_programme_relative_artifact_path': str(Path('../../../../') / rel)})

md_rows = [line for line in document_bytes['Claim_evidence_map.md'].decode().splitlines() if line.startswith('| C') and line[2:3].isdigit()]
# The claim table begins with '| C01', so select using the explicit claim IDs.
md_rows = [line for line in document_bytes['Claim_evidence_map.md'].decode().splitlines()
           if any(line.startswith('| ' + c['id'] + ' — ') for c in mapping['claims'])]
expected_md = ['| ' + c['id'] + ' — ' + c['title'] + ' | ' + c['result'] + ' | ' + c['inputRevision'] + '. ' + c['limits'] + ' |'
               for c in mapping['claims']]
format_checks = [
    {'check': 'JSON_CSV_all_rows_and_fields', 'passed': canonical_csv == expected_csv,
     'observed_rows': len(canonical_csv), 'expected_rows': len(expected_csv), 'CSV_field_mapping': resolved_fields},
    {'check': 'JSON_Markdown_all_claim_rows', 'passed': md_rows == expected_md,
     'observed_rows': len(md_rows), 'expected_rows': len(expected_md)},
]

ev = Evidence()
for item in path_only:
    if item['claim_id'] == 'C16':
        original = ev.read('C', item['path'])
        item['matches_pinned_C_handoff'] = digest(original) == item['sha256']
        item['pinned_C_revision'] = '24f67bab3bdcdf67d0d967092fb920d86ff1c02e'
        item['reported_public_C_revision'] = '638fa439b3e2af54dd68bda87558e9ecea2af436'
        item['public_url'] = 'https://github.com/edithatogo/rcagent/blob/' + item['reported_public_C_revision'] + '/' + item['path']

old_map = ev.load('M', P + '/manuscript/Claim_evidence_map.json')
old_csv = list(csv.DictReader(io.StringIO(ev.read('M', P + '/manuscript/Claim_evidence_map.csv').decode())))
old_expected = [{'claim_id': c['id'], 'claim': c['title'], 'observed_result': c['result'],
                 'input_revision': c['inputRevision'], 'artifact': a['path'], 'sha256': a['sha256'],
                 'bytes': str(a['bytes']), 'limits': c['limits']} for c in old_map['claims'] for a in c['artifacts']]
format_checks.append({'check': 'M08ba_JSON_CSV_all_rows', 'passed': old_csv == old_expected, 'rows': len(old_csv)})
historical = json.loads((OUT / 'new-verification/hash-verification.json').read_text())
receiving_checks = []
for rec in historical['checks']:
    if rec['group'] != 'R_research_manifest':
        continue
    rel = rec['location']['path']
    b = (root / rel).read_bytes()
    observed = {'bytes': len(b), 'sha256': digest(b)}
    matches_HEAD = blob_id(b) == tree.get(rel)
    receiving_checks.append({'path': rel, 'expected': rec['expected'], 'actual': observed,
                             'passed': observed == rec['expected'] and matches_HEAD,
                             'matches_HEAD': matches_HEAD, 'receiving_commit': head,
                             'source_commit': rec['location']['revision'],
                             'github_url': 'https://github.com/edithatogo/rcagent/blob/' + head + '/' + rel})
closing = [{'path': d['path'], 'sha256': digest((root / d['path']).read_bytes()),
            'unchanged': digest((root / d['path']).read_bytes()) == d['sha256']} for d in documents]
status_after = git('status', '--porcelain=v1', '--untracked-files=all').decode()
report = {'completed_at_utc': now(), 'root': str(root), 'HEAD': head, 'documents': documents,
          'reviewed_documents_are_working_tree_amendments': any(not d['matches_HEAD'] for d in documents),
          'current_claim_count': len(mapping['claims']), 'current_claim_map': mapping,
          'hashed_claim_artifacts': len(artifact_checks), 'hashed_claim_artifacts_passed': sum(x['passed'] for x in artifact_checks),
          'hashed_claim_artifacts_failed': sum(not x['passed'] for x in artifact_checks),
          'artifact_checks': artifact_checks, 'path_only_claims': path_only, 'format_checks': format_checks,
          'preserved_research_manifest': {'checked': len(receiving_checks), 'passed': sum(x['passed'] for x in receiving_checks),
                                         'failed': sum(not x['passed'] for x in receiving_checks), 'checks': receiving_checks},
          'remote_publication_basis': 'D reports commit 50e0cbdb1a0530d054480a71826d1701d2deb1af preserved on draft PR395. This audit verifies exact objects in the local copy of that commit. It did not refresh GitHub PR/merge/release status.',
          'closing_document_checks': closing, 'document_bytes_unchanged_during_check': all(c['unchanged'] for c in closing),
          'D_status_before': status_before, 'D_status_after': status_after,
          'D_status_unchanged_during_check': status_before == status_after,
          'review_scope': 'E3/E4/E5 numerators, denominators, negative outcomes, source separation and unresolved roles/admission. B-specific numerical results and fresh 631-test receiving qualification are not re-executed or independently recounted here.',
          'review_finding': 'No material E3/E4/E5 count or scope contradiction identified in the reviewed manuscript and supplement. C16 remains a path-only evidence-map entry outside the 39 hash-bound artifacts; its exact local copied handoff bytes match pinned C and are supplied here for D to bind.',
          'pinned_evidence_reads': list(ev.reads.values())}
save('current-manuscript-review.json', report)
save('current-d-git-commands.json', git_records)
print(json.dumps({'HEAD': head, 'documents': documents, 'claims': len(mapping['claims']),
                  'hash_bound_artifacts': {'checked': len(artifact_checks), 'passed': report['hashed_claim_artifacts_passed'], 'failed': report['hashed_claim_artifacts_failed']},
                  'path_only_claims': path_only, 'format_checks': format_checks,
                  'preserved_research_files': {k:v for k,v in report['preserved_research_manifest'].items() if k != 'checks'},
                  'documents_unchanged': report['document_bytes_unchanged_during_check']}, indent=2))
if any(not x['passed'] for x in artifact_checks + receiving_checks + format_checks) or not all(c['unchanged'] for c in closing):
    raise SystemExit(1)
