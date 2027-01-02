#!/usr/bin/env python3
"""Read-only, source-bound receiving audit. Does not import or execute the product."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

ROOT = Path('/workspace/scratch/3dbb751abb4c')
REPO = Path('/tmp/pedigree-receiving-recovery-3dbb')
OUT = ROOT / 'evidence/combined-c94a-review'
BASE = '4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a'
TARGET = 'c94a6f3e95cc1ab3d282f4762e10314b04f8f077'
D = 'a5a25bfcbaf8baeefa067979de33f6b45d623039'
FONT = 'f7520b103a835b5233a2f0fb689b3d6944276365'
ASCII = '9bfe86e85aba85a89299e93fa9a2348aac072964'
PKG = 'packages/mermaid-clinical-diagrams/'
TRACK = 'conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/'
CONT = TRACK + 'continuation-20270102/'
inputs = {}

def digest(data):
    return sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(['git', '-C', str(REPO), *args])

def text(*args):
    return git(*args).decode().strip()

def read(path):
    p = Path(path)
    b = p.read_bytes()
    inputs[str(p)] = {'path': str(p), 'bytes': len(b), 'sha256': digest(b)}
    return b

def doc(path):
    return json.loads(read(path))

def put(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')

def inventory(revision, path):
    result = {}
    for record in git('ls-tree', '-rz', revision, '--', path).split(b'\0'):
        if not record:
            continue
        meta, name = record.split(b'\t', 1)
        mode, kind, blob = meta.decode().split(' ')
        result[name.decode()] = {'mode': mode, 'kind': kind, 'gitBlob': blob}
    return result

def identity(revision, path):
    b = git('show', f'{revision}:{path}')
    return {'revision': revision, 'path': path, 'bytes': len(b), 'sha256': digest(b),
            'gitBlob': text('rev-parse', f'{revision}:{path}')}

def compare_entry(entry, other):
    path = entry['path']
    current = identity(TARGET, path)
    supplied = identity(other, path)
    working = read(REPO / path)
    return {**current, 'referenceRevision': other,
            'referenceGitBlob': supplied['gitBlob'],
            'referenceSha256': supplied['sha256'],
            'workingSha256': digest(working),
            'recordedGitBlob': entry.get('gitBlob'), 'recordedSha256': entry.get('sha256'),
            'allExact': current['gitBlob'] == supplied['gitBlob'] == entry.get('gitBlob')
                        and current['sha256'] == supplied['sha256'] == digest(working) == entry.get('sha256')}

started = datetime.now(timezone.utc).isoformat()
head_before = text('rev-parse', 'HEAD')
status_before = text('status', '--porcelain=v1')
base_package = inventory(BASE, PKG)
target_package = inventory(TARGET, PKG)
changed = sorted(p for p in base_package.keys() | target_package.keys()
                 if base_package.get(p) != target_package.get(p))
all_diff = [row.split('\t', 1) for row in text('diff', '--name-status', BASE, TARGET).splitlines()]
patch = git('diff', '--unified=4', BASE, TARGET, '--', PKG)
(OUT / 'reviewed-package.patch').write_bytes(patch)
critical = ['src/index.mjs', 'index.d.ts', 'contract.json', 'schema/pedigree.schema.json',
            'package.json', 'package-lock.json', 'src/analysis.mjs', 'src/analysis-kinship2.mjs',
            'src/analysis-kinship2.d.mts', 'src/conformance.mjs', 'src/conformance.d.mts',
            'src/interchange.mjs', 'src/interchange-profiles.mjs', 'src/interchange-profiles.d.mts',
            'src/parser.mjs', 'src/pedigree.mjs', 'src/admission.mjs',
            'qualification/standards-interchange/notation-contract.json']
critical_records = []
for suffix in critical:
    path = PKG + suffix
    b, t = identity(BASE, path), identity(TARGET, path)
    w = read(REPO / path)
    critical_records.append({**t, 'baselineSha256': b['sha256'],
                             'baselineGitBlob': b['gitBlob'], 'workingSha256': digest(w),
                             'unchanged': b['gitBlob'] == t['gitBlob'] and b['sha256'] == digest(w)})
changed_records = []
for path in changed:
    t = identity(TARGET, path)
    w = read(REPO / path)
    reference = ASCII if path.endswith(('src/layout.mjs', 'test/typography-resource-regression.test.mjs')) else FONT
    r = identity(reference, path)
    changed_records.append({**t, 'referenceRevision': reference, 'referenceSha256': r['sha256'],
                            'exactReviewedCommitBytes': t['sha256'] == r['sha256'],
                            'workingSha256': digest(w), 'workingExact': t['sha256'] == digest(w)})

c_manifest = doc(REPO / (CONT + 'c-preparation-preservation.json'))
c_records = [compare_entry(e, D) for e in c_manifest['paths']]
d_receipt = doc(REPO / (CONT + 'd-shared-records-reconciliation/receipt.json'))
d_records = [compare_entry(e, D) for e in d_receipt['resolutions']]
d_subtrees = {}
for suffix in ['manuscript/', 'receiving/']:
    d_inv, t_inv = inventory(D, TRACK + suffix), inventory(TARGET, TRACK + suffix)
    d_subtrees[suffix] = {'referenceFiles': len(d_inv), 'targetFiles': len(t_inv),
                         'exactGitModeKindBlobInventory': d_inv == t_inv,
                         'entries': t_inv}
d_shared = []
for path in [TRACK + 'README.md', 'conductor/tracks/investigation-representations_20261130/metadata.json',
             'conductor/tracks/investigation-representations_20261130/plan.md']:
    ref = identity(D, path)
    d_shared.append(compare_entry(ref, D))
evaluation_d, evaluation_t = inventory(D, 'evaluation/pedigree/'), inventory(TARGET, 'evaluation/pedigree/')
exports = [name.strip() for body in re.findall(r'export \{([^}]+)\}', git('show', TARGET + ':' + PKG + 'src/index.mjs').decode())
           for name in body.split(',')]
contract = json.loads(git('show', TARGET + ':' + PKG + 'contract.json'))
schema = json.loads(git('show', TARGET + ':' + PKG + 'schema/pedigree.schema.json'))
package = json.loads(git('show', TARGET + ':' + PKG + 'package.json'))
notation = json.loads(git('show', TARGET + ':' + PKG + 'qualification/standards-interchange/notation-contract.json'))
source = {
    'schemaVersion': 1, 'reviewer': '/root/heldout_adjudication', 'startedAt': started,
    'baseline': {'commit': BASE, 'tree': text('rev-parse', BASE + '^{tree}')},
    'reviewed': {'commit': TARGET, 'tree': text('rev-parse', TARGET + '^{tree}'),
                 'packageTree': text('rev-parse', TARGET + ':' + PKG.rstrip('/')),
                 'parents': text('show', '-s', '--format=%P', TARGET).split()},
    'checkout': {'headBefore': head_before, 'statusBefore': status_before,
                 'laterPathChanges': text('diff', '--name-status', TARGET, head_before).splitlines(),
                 'packageUnchangedSinceTarget': not text('diff', '--name-only', TARGET, head_before, '--', PKG)},
    'overallDiff': {'paths': len(all_diff), 'statuses': dict(Counter(row[0] for row in all_diff)),
                    'entries': [{'status': a, 'path': b} for a, b in all_diff]},
    'package': {'baselineFiles': len(base_package), 'targetFiles': len(target_package),
                'changedPaths': changed_records, 'unchangedPaths': len(base_package) - len(set(changed) & base_package.keys()),
                'targetInventory': target_package, 'criticalPreservation': critical_records,
                'patchSha256': digest(patch)},
    'retainedContract': {'canonicalVersion': contract['version'], 'schemaId': schema['$id'],
                         'packageVersion': package['version'], 'packagePrivate': package.get('private'),
                         'publicExportCount': len(exports), 'publicExports': exports,
                         'notationProfile': notation['id'], 'coverageCommand': package['scripts']['test:coverage']},
    'cRestoration': {'restoredFrom': c_manifest['restoredFrom'], 'pathCount': len(c_records),
                     'allExact': all(e['allExact'] for e in c_records), 'records': c_records,
                     'entireEvaluationPedigreeInventoryExactD': evaluation_d == evaluation_t,
                     'entireEvaluationPedigreeFiles': len(evaluation_t),
                     'privacyGateResolved': c_manifest.get('privacyGateResolved'),
                     'corpusModified': c_manifest.get('corpusModified')},
    'dPreservation': {'source': D, 'resolutionCount': len(d_records),
                      'allFiveResolutionsExact': all(e['allExact'] for e in d_records),
                      'resolutions': d_records, 'wholeSubtrees': d_subtrees,
                      'otherSharedDocuments': d_shared,
                      'currentExperimentalResultsNotYetInDManuscript': d_receipt['currentExperimentalResultsNotYetInDManuscript']},
    'reviewerExecutions': {'product': 0, 'browser': 0, 'consumer': 0, 'performance': 0, 'remoteMutations': 0},
}
put('source-preservation.json', source)

font_dir = ROOT / 'evidence/native-font-repair'
green = doc(font_dir / 'green-command-receipts.json')
negative = doc(font_dir / 'marker-size-negative.json')
red = doc(font_dir / 'regression-red-captured.json')
candidate = doc(font_dir / 'candidate-file-identity.json')
roles = doc(font_dir / 'hosted-role-observations.json')
font_checks = []
for r in [*green, {**negative, 'name': 'marker-size-negative'}, {**red, 'name': 'regression-red-captured'}]:
    log = read(font_dir / (r['name'] + '.log'))
    tap = dict(re.findall(r'^(?:#|ℹ) (tests|pass|fail|cancelled|skipped|todo|duration_ms) (\S+)', log.decode(), re.M))
    font_checks.append({'name': r['name'], 'exitCode': r['exitCode'], 'recordedLogSha256': r['logSha256'],
                        'actualLogSha256': digest(log), 'exactLog': digest(log) == r['logSha256'],
                        'tapSummary': tap, 'browserExecuted': r.get('browserExecuted', False)})
resource_dir = ROOT / 'evidence/resource-diagnosis/independent-review'
resource_review = doc(resource_dir / '9bfe-panel-review.json')
provisional_review = doc(resource_dir / 'f273-independent-review.json')
resource_patch = read(resource_dir / 'reviewed-9bfe.patch')
resource_git_patch = git('diff', BASE, ASCII, '--', PKG + 'src/layout.mjs', PKG + 'test/typography-resource-regression.test.mjs')
read(resource_dir / 'standards-research/source-reconciliation.json')
read(resource_dir / 'standards-research/REVIEW.md')

hosted = ROOT / 'evidence/hosted-current-4e2d'
closure = doc(hosted / 'execution-identity-closure.json')
node = doc(hosted / 'independent-node-audit/checked-evidence.json')
read(hosted / 'independent-node-audit/audit-disposition.json')
read(hosted / 'independent-node-audit/hosted-node-audit.md')
failure_summary = doc(hosted / 'browser-failed/failure-summary.json')
browser = doc(hosted / 'browser-failed/browser-results.json')
tests = []
def walk_suites(suites):
    for suite in suites:
        for spec in suite.get('specs', []):
            for test in spec.get('tests', []):
                tests.append({'title': spec.get('title'), **test})
        walk_suites(suite.get('suites', []))
walk_suites(browser.get('suites', []))
failed_locations = Counter()
for test in tests:
    for result in test.get('results', []):
        for error in result.get('errors', []):
            location = error.get('location', {})
            if location:
                failed_locations[(location.get('file'), location.get('line'), location.get('column'))] += 1
adjudication = doc(ROOT / 'evidence/heldout-adjudication/adjudication.json')
read(ROOT / 'evidence/heldout-adjudication/adjudication.md')
read(ROOT / 'evidence/heldout-adjudication/artifacts.json')

late = {}
for suffix in ['combined-c94a-qualification/qualification-summary.json', 'combined-c94a-qualification/receipt.json',
               'resource-r1/PRIMARY_REPORT.json', 'readiness-working.json']:
    p = REPO / (CONT + suffix)
    if p.exists():
        value = doc(p)
        if suffix.endswith('PRIMARY_REPORT.json'):
            late[suffix] = {k: value[k] for k in ['studyId','sourceRevision','qualification','counts','budgets','maximumPipeline','maximumRss']}
        else:
            late[suffix] = value

put('recorded-evidence-checks.json', {
    'schemaVersion': 1, 'recordedAt': datetime.now(timezone.utc).isoformat(),
    'mode': 'read-only receipt and source inspection; no product execution',
    'nativeFontRepair': {
        'candidateIdentitiesMatchTarget': all(digest(git('show', TARGET + ':' + e['path'])) == e['sha256'] for e in candidate['workingChanges']),
        'logChecks': font_checks,
        'traceObservationSource': {k: roles[k] for k in ['sourceHead','workflowRun','artifactId','archiveSha256','originalResults','observedFailedTraces','scope','finding']},
        'traceSourceIsPriorARevisionNot4e2': roles['sourceHead'] != BASE,
    },
    'asciiReview': {'reviewedRevision': resource_review['reviewedRevision'],
                    'disposition': resource_review['disposition'],
                    'patchRecordedSha256': resource_review['patchSha256'],
                    'patchActualSha256': digest(resource_patch),
                    'patchExactRecordedDigest': digest(resource_patch) == resource_review['patchSha256'],
                    'patchExactGitDiff': resource_patch == resource_git_patch,
                    'inputsExactTarget': all(digest(git('show', TARGET + ':' + e['path'])) == e['sha256'] for e in resource_review['inputs']),
                    'developmentEvidence': resource_review['savedDevelopmentEvidence']},
    'old4e2HostedBrowser': {'sourceHead': failure_summary['sourceHead'], 'workflowRun': failure_summary['workflowRun'],
                           'jobId': failure_summary['jobId'], 'artifactId': failure_summary['artifactId'],
                           'stats': browser['stats'], 'summaryStatsExactRaw': browser['stats'] == failure_summary['stats'],
                           'rawTests': len(tests), 'rawStatusCounts': dict(Counter(t.get('status') for t in tests)),
                           'rawResultStatusCounts': dict(Counter(r.get('status') for t in tests for r in t.get('results', []))),
                           'failureSummaryCount': len(failure_summary['failures']),
                           'errorLocations': [{'file': a, 'line': b, 'column': c, 'count': count} for (a,b,c),count in failed_locations.items()],
                           'qualificationPass': failure_summary['qualificationPass']},
    'oldNodeExecutionClosure': {'providedRecord': closure,
                               'candidateTreeMatchesLocalGit': closure['candidateTree'] == text('rev-parse', BASE + '^{tree}'),
                               'executedTreeMatchesLocalCandidate': closure['executedGitObject']['tree'] == text('rev-parse', BASE + '^{tree}'),
                               'candidateIsParent': BASE in closure['executedGitObject']['parents'],
                               'priorAuditExecutionIdentity': node['executionIdentity'],
                               'liveApiRequeriedByThisReviewer': False,
                               'scope': 'Independent consistency review of supplied native-API closure and prior archive observations; original audit unchanged.'},
    'oldGeneratedHoldout': {'candidateCommit': adjudication['candidateCommit'],
                            'classification': adjudication['classification'],
                            'unchangedPrimaryResult': adjudication['unchangedPrimaryResult']},
    'laterIntegratorRecords': {'head': head_before, 'records': late,
                               'auditScope': 'Later records read for claim boundaries and source identity only; full local qualification archive not re-audited here.'}
})

references = []
excerpts = [
    (BASE, PKG + 'docs/native-context.md', 33, 47),
    (TARGET, PKG + 'docs/native-context.md', 33, 95),
    (BASE, PKG + 'src/renderer.mjs', 26, 51),
    (BASE, PKG + 'src/renderer.mjs', 90, 101),
    (TARGET, PKG + 'src/renderer.mjs', 26, 103),
    (TARGET, PKG + 'src/layout.mjs', 1, 8),
    (TARGET, PKG + 'src/layout.mjs', 35, 132),
    (TARGET, PKG + 'test/typography-resource-regression.test.mjs', 1, 34),
    (TARGET, PKG + 'test/integration.test.mjs', 140, 174),
    (TARGET, PKG + 'test/browser/native-presentation.spec.mjs', 68, 159),
    (TARGET, PKG + 'src/index.mjs', 1, 11),
    (TARGET, PKG + 'src/analysis.mjs', 1, 7),
    (TARGET, PKG + 'src/analysis-kinship2.mjs', 22, 50),
    (TARGET, PKG + 'contract.json', 1, 17),
    (TARGET, PKG + 'schema/pedigree.schema.json', 1, 36),
    (TARGET, PKG + 'package.json', 1, 47),
]
for revision, path, first, last in excerpts:
    b = git('show', revision + ':' + path)
    lines = b.decode().splitlines()
    references.append({'revision': revision, 'path': path, 'sha256': digest(b),
                       'firstLine': first, 'lastLine': min(last,len(lines)),
                       'excerpt': '\n'.join(f'{i}: {lines[i-1]}' for i in range(first,min(last,len(lines))+1))})
put('source-references.json', {'schemaVersion': 1, 'references': references})
for suffix in ['native-font-repair/README.md', 'hosted-current-4e2d/README.md']:
    read(REPO / (CONT + suffix))
for suffix in ['receiving/D-receiving-20270102.md', 'receiving/requirements-receiving-status.json',
               'receiving/review-disposition.json', 'manuscript/Manuscript.md']:
    read(REPO / (TRACK + suffix))
put('input-identities.json', {'schemaVersion': 1, 'inputs': list(inputs.values()),
                            'note': 'Source object identities are also recorded in source-preservation.json and source-references.json.'})
changed_inputs = []
for path, expected in inputs.items():
    actual = Path(path).read_bytes()
    if digest(actual) != expected['sha256'] or len(actual) != expected['bytes']:
        changed_inputs.append(path)
closure_record = {'schemaVersion': 1, 'completedAt': datetime.now(timezone.utc).isoformat(),
                  'checkedInputFiles': len(inputs), 'changedInputs': changed_inputs,
                  'allRecordedInputFilesUnchanged': not changed_inputs,
                  'reviewTarget': TARGET, 'headAfter': text('rev-parse', 'HEAD'),
                  'statusAfter': text('status', '--porcelain=v1'),
                  'currentPackageStillExactTarget': not text('diff', '--name-only', TARGET, 'HEAD', '--', PKG),
                  'productExecutions': 0, 'browserExecutions': 0, 'performanceExecutions': 0}
put('input-integrity-closure.json', closure_record)
print(json.dumps({'reviewed': source['reviewed'], 'packageChangedPaths': len(changed),
                  'criticalFilesUnchanged': all(x['unchanged'] for x in critical_records),
                  'cRestoredPaths': len(c_records), 'cAllExact': source['cRestoration']['allExact'],
                  'dSubtrees': {k:{x:y for x,y in v.items() if x!='entries'} for k,v in d_subtrees.items()},
                  'allReviewedChangesExact': all(e['exactReviewedCommitBytes'] and e['workingExact'] for e in changed_records),
                  'oldBrowserStats': browser['stats'], 'integrity': closure_record}, indent=2))
