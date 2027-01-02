"""Read-only receipt audit. No product imports, engine run or source mutation."""
from pathlib import Path
from datetime import datetime, timezone
from fractions import Fraction
import csv
import hashlib
import io
import json
import posixpath
import re
import subprocess

REPO = Path('/tmp/pedigree-receiving-recovery-3dbb')
OUT = Path(__file__).parent
EVIDENCE = Path('/workspace/scratch/3dbb751abb4c/evidence')
PACKAGE = 'packages/mermaid-clinical-diagrams'
REF = '4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a'
CONTINUATION = REPO / 'conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/continuation-20270102'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.run(['git', *args], cwd=REPO, check=True, capture_output=True).stdout


def committed(ref, path):
    return git('show', f'{ref}:{path}')


def matrix(path):
    rows = list(csv.reader(io.StringIO(path.read_text())))
    return rows[0], [[Fraction(value) for value in row] for row in rows[1:]]


report = {'recordedAt': datetime.now(timezone.utc).isoformat(), 'reviewedCommit': REF,
          'scope': 'Retained receipt/source consistency only; no product/engine/browser invocation', 'failures': []}
try:
    before = json.loads((OUT / 'source-identity-before.json').read_text())
    for item in before['files']:
        assert digest((REPO / item['path']).read_bytes()) == item['sha256'], item['path']
        for reference in [REF, 'c1293567f892f92efb4ebe8780d09771c0a41a7f', '09289b6bd477a5e9066a30b66e357e6968feb2cf']:
            assert digest(committed(reference, item['path'])) == item['sha256'], (reference, item['path'])
    report['sourceIdentity'] = {'files': len(before['files']), 'allMatchBeforeAfter': True,
                                'sameProductionBytesAtReviewedQualificationAndE4Refs': True,
                                'workingHeadAfter': git('rev-parse', 'HEAD').decode().strip(),
                                'packageStatusAfter': git('status', '--porcelain', '--', PACKAGE).decode()}
    native = ['admission', 'annotations', 'detector', 'glyphs', 'integration', 'layout', 'parser', 'pedigree', 'renderer', 'standalone']
    for name in native:
        path = f'{PACKAGE}/src/{name}.mjs'
        assert committed('7495672192d0c0c5fea158e988b7a18858b330bf', path) == committed(REF, path)
    report['preservedNativeModules'] = native

    coverage = EVIDENCE / 'recovered-full-coverage-512mib.log'
    text = coverage.read_text()
    counts = {key: int(re.search(rf'^# {key} (\d+)$', text, re.M).group(1))
              for key in ['tests', 'pass', 'fail', 'cancelled', 'skipped', 'todo']}
    assert counts == {'tests': 664, 'pass': 664, 'fail': 0, 'cancelled': 0, 'skipped': 0, 'todo': 0}
    aggregate = re.search(r'^# all files\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)', text, re.M)
    percentages = dict(zip(['line', 'branch', 'function'], map(float, aggregate.groups())))
    assert percentages['line'] >= 90 and percentages['branch'] >= 85 and percentages['function'] >= 95
    retained = CONTINUATION / 'current-qualification/recovered-full-coverage-512mib.log'
    assert retained.read_bytes() == coverage.read_bytes()
    failed = EVIDENCE / 'recovered-full-coverage.log'
    failed_text = failed.read_text()
    assert '# pass 562' in failed_text and '# fail 1' in failed_text and 'heap out of memory' in failed_text
    report['nodeCoverageReceipt'] = {'path': str(coverage), 'sha256': digest(coverage.read_bytes()),
                                     'counts': counts, 'reportedCoveragePercent': percentages,
                                     'unchangedThresholdsPercent': {'line': 90, 'branch': 85, 'function': 95},
                                     'processNotRerun': True, 'countIsNotHistorical477PlusNewIndependentObservations': True,
                                     'earlierHeapFailureRetained': {'path': str(failed), 'sha256': digest(failed.read_bytes()), 'pass': 562, 'fail': 1}}

    e4 = EVIDENCE / 'e4-current-replay-attempt-1'
    receipt = json.loads((e4 / 'receipt.json').read_text())
    for item in receipt['source']['files']:
        path = posixpath.normpath(f"{PACKAGE}/{item['path']}")
        for reference in [receipt['source']['commit'], REF]:
            data = committed(reference, path)
            assert len(data) == item['bytes'] and digest(data) == item['sha256'], (reference, path)
    for item in receipt['artifacts']:
        data = (e4 / item['path']).read_bytes()
        assert len(data) == item['bytes'] and digest(data) == item['sha256'], item['path']
    oracle = json.loads((e4 / 'independent-oracle.stdout.json').read_text())
    per_case = []
    for case in receipt['cases']:
        folder = e4 / case['case']
        expected_ids, expected = matrix(folder / 'expected-phi.csv')
        observed_ids, observed = matrix(folder / 'observed-phi.csv')
        assert observed_ids == expected_ids
        oracle_case = next(item for item in oracle['cases'] if item['case'] == case['case'])
        rational = [[Fraction(value) for value in row] for row in oracle_case['phi_exact']]
        assert oracle_case['ids'] == expected_ids and rational == expected
        maximum = max(abs(a-b) for row_a, row_b in zip(expected, observed) for a, b in zip(row_a, row_b))
        assert maximum <= Fraction(1, 10**12)
        accepted = json.loads((folder / 'accepted-result.json').read_text())
        source = json.loads((folder / 'canonical-source.json').read_text())
        request = json.loads((folder / 'production-request.json').read_text())
        assert accepted['ids'] == expected_ids and accepted['request'] == request
        assert request['canonicalSource'] == source
        assert request['profile'] == 'explicit-diploid-autosomal-v1'
        assert request['assumptions']['missingParentPolicy'] == 'abstain'
        assert request['requestIdentity'] == (folder / 'request-identity.txt').read_text().strip()
        assert (folder / 'request-identity.txt').read_bytes() == (folder / 'returned-request-identity.txt').read_bytes()
        for i, row in enumerate(observed):
            for j, value in enumerate(row):
                assert Fraction(str(accepted['kinship'][i][j])) == value
                assert Fraction(str(accepted['additiveRelationship'][i][j])) == 2*value
            assert Fraction(str(accepted['inbreeding'][i])) == 2*row[i]-1
        per_case.append({'case': case['case'], 'people': len(expected_ids), 'cells': len(expected_ids)**2,
                         'maximumAbsoluteError': float(maximum), 'retainedTransmissionConfigurations': oracle_case['transmission_configurations']})
    assert sum(item['cells'] for item in per_case) == 221
    assert sum(item['retainedTransmissionConfigurations'] for item in per_case) == 1189
    report['e4ReceiptAudit'] = {'path': str(e4 / 'receipt.json'), 'sha256': digest((e4 / 'receipt.json').read_bytes()),
                               'executionSource': receipt['source']['commit'], 'sourceFilesRehashedAtBothRefs': len(receipt['source']['files']),
                               'artifactsRehashed': len(receipt['artifacts']), 'cases': per_case, 'totalCells': 221,
                               'maximumAbsoluteError': max(item['maximumAbsoluteError'] for item in per_case),
                               'independentTransmissionEnumerationRerun': False, 'externalEngineRerun': False,
                               'installedEngineLibraryIndependentlyRehashed': False,
                               'interpretation': 'Seven existing synthetic development families. Matrix cells and transmitted configurations are correlated, not independent human/family observations.'}

    package_receipts = CONTINUATION / 'recovered-integration/recovered-installed-candidate-attempt-2'
    distribution = json.loads((package_receipts / 'distribution-manifest.json').read_text())
    for item in distribution['source']['files']:
        data = committed(REF, f"{PACKAGE}/{item['path']}")
        assert len(data) == item['bytes'] and digest(data) == item['sha256'], item['path']
    artifact = distribution['artifact']; data = (package_receipts / artifact['filename']).read_bytes()
    assert len(data) == artifact['bytes'] and digest(data) == artifact['sha256']
    assert len(distribution['commands']) == 9
    for command in distribution['commands']:
        saved = json.loads((package_receipts / command['log']).read_text())
        assert saved['exitCode'] == saved['expectedExit'] == command['exitCode'] == command['expectedExit']
    report['installedConsumerReceiptAudit'] = {'manifestSha256': digest((package_receipts / 'distribution-manifest.json').read_bytes()),
                                              'sourceFilesMatchReviewedCommit': len(distribution['source']['files']),
                                              'packageArtifactSha256': artifact['sha256'], 'commandsWithExpectedExit': 9,
                                              'expectedRefusalCount': 1, 'rerun': False, 'publicReleaseClaim': False}
    report['outcome'] = 'pass'
except Exception as error:
    report['outcome'] = 'fail'
    report['failures'].append({'type': type(error).__name__, 'message': str(error)})
finally:
    report['finishedAt'] = datetime.now(timezone.utc).isoformat()
    (OUT / 'retained-evidence-audit.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps({key: value for key, value in report.items() if key in ['outcome', 'failures', 'sourceIdentity', 'nodeCoverageReceipt', 'e4ReceiptAudit', 'installedConsumerReceiptAudit']}))
raise SystemExit(0 if report['outcome'] == 'pass' else 1)
