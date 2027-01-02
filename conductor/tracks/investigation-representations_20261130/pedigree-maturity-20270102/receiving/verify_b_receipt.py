from __future__ import annotations

import csv
import hashlib
import json
import posixpath
import subprocess
from pathlib import Path

root = Path('/home/agent/cm01-d/rcagent')
programme = root / 'conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102'
base = programme / 'evidence/cm01-b-standards-interchange/observed/qualified-e4'
receipt = json.loads((base / 'receipt.json').read_text())
source_checks = []
for item in receipt['source']['files']:
    relative = posixpath.normpath('packages/mermaid-clinical-diagrams/' + item['path'])
    result = subprocess.run(['git', '-C', str(root), 'show', '0222376fac1cb635f79a106e873492996002213a:' + relative], capture_output=True, check=True)
    data = result.stdout
    source_checks.append({'path': relative, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'match': len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256']})
artifact_checks = []
for item in receipt['artifacts']:
    data = (base / item['path']).read_bytes()
    artifact_checks.append({'path': item['path'], 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'match': len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256']})
cases = []
for case in receipt['cases']:
    folder = base / case['case']
    request = json.loads((folder / 'production-request.json').read_text())
    accepted = json.loads((folder / 'accepted-result.json').read_text())
    identity = (folder / 'request-identity.txt').read_text()
    returned = (folder / 'returned-request-identity.txt').read_text()
    expected_rows = list(csv.reader((folder / 'expected-phi.csv').read_text().splitlines()))
    observed_rows = list(csv.reader((folder / 'observed-phi.csv').read_text().splitlines()))
    expected = [[float(x) for x in row] for row in expected_rows[1:]]
    observed = [[float(x) for x in row] for row in observed_rows[1:]]
    dimension = len(expected)
    labels_match = expected_rows[0] == observed_rows[0] == request['ids'] == accepted['ids']
    shapes_match = len(observed) == dimension and all(len(row) == dimension for row in expected + observed)
    errors = [abs(expected[i][j] - observed[i][j]) for i in range(dimension) for j in range(dimension)]
    binding = identity == returned and identity == request['requestIdentity'] and accepted['request'] == request
    accepted_matrix_matches = accepted['kinship'] == observed
    cases.append({'case': case['case'], 'dimension': dimension, 'cells_recounted': dimension * dimension, 'request_binding': binding, 'labels_match': labels_match, 'shapes_match': shapes_match, 'accepted_matrix_matches': accepted_matrix_matches, 'maximum_absolute_error_recounted': max(errors), 'within_tolerance': max(errors) <= receipt['absoluteTolerance']})
result = {
    'schema_version': 1,
    'verification': 'Fresh source/artifact hash checks and retained numerical/request recount; no R or production rerun.',
    'B_evidence_head': '0222376fac1cb635f79a106e873492996002213a',
    'declared_qualified_local_source': receipt['source']['commit'],
    'published_equivalent_qualified_source': 'e731a602942d7492257b2ba53e61a9fa41a38a8d',
    'source_checks': source_checks,
    'artifact_checks': artifact_checks,
    'cases': cases,
    'totals': {'sources_checked': len(source_checks), 'sources_matched': sum(x['match'] for x in source_checks), 'artifacts_checked': len(artifact_checks), 'artifacts_matched': sum(x['match'] for x in artifact_checks), 'requests_bound': sum(x['request_binding'] for x in cases), 'families': len(cases), 'cells_recounted': sum(x['cells_recounted'] for x in cases), 'maximum_absolute_error': max(x['maximum_absolute_error_recounted'] for x in cases)},
    'limits': ['No new scientific cohort or independent numerical-engine execution.', 'Source-specific B result; no combined A/B package qualification.', 'Transmission enumeration count belongs to retained oracle execution, not a new enumeration here.'],
}
result['passed'] = all(x['match'] for x in source_checks + artifact_checks) and all(all(x[k] for k in ['request_binding', 'labels_match', 'shapes_match', 'accepted_matrix_matches', 'within_tolerance']) for x in cases)
(programme / 'receiving/b-e4-receipt-verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'passed': result['passed'], **result['totals']}))
raise SystemExit(0 if result['passed'] else 1)
