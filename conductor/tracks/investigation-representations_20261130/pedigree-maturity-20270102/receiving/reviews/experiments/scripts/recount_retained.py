"""Recount saved observations and check stored matrices without rerunning producers."""
import collections
import csv
import io
import json
import math
import re
import statistics
import xml.etree.ElementTree as ET
import zipfile
from audit_support import E, P, Evidence, digest, now, save

ev = Evidence()
checks = []


def eq(name, actual, expected, evidence=None):
    checks.append({'check': name, 'passed': actual == expected, 'actual': actual,
                   'expected': expected, 'evidence': evidence})


def zipread(name):
    return zipfile.ZipFile(io.BytesIO(ev.read('R', E + '/evidence/' + name)))


composite = ev.load('R', E + '/evidence/e3-composite-receipt.json')
corpus = ev.load('R', E + '/e3/corpus.json')
archives = {'v1c': zipread('e3-v1c-raw.zip'), 'v1d': zipread('e3-v1d-raw.zip')}
csv_rows = list(csv.DictReader(io.StringIO(ev.read('R', E + '/evidence/e3-case-table.csv').decode())))
csv_index = {(x['caseId'], x['tool']): x for x in csv_rows}
eq('E3_unique_case_tool_slots', len({(x['caseId'], x['tool']) for x in composite['records']}), 36)
eq('E3_primary_attempt_count', sum(len(r['attempts']) for r in composite['records']), 108)
for cid, digests in composite['inputReceipts'].items():
    for version in ['v1c', 'v1d']:
        member = cid + '/receipt.json'
        eq('E3_case_receipt_hash:' + version + ':' + cid,
           digest(archives[version].read(member)), digests[version + 'Sha256'], member)
for r in composite['records']:
    version = 'v1d' if r['tool'] == 'pypedigree' else 'v1c'
    member = f"{r['caseId']}/{r['caseId']}/{r['tool']}/receipt.json"
    raw = json.loads(archives[version].read(member))
    eq('E3_raw_receipt_parity:' + r['caseId'] + ':' + r['tool'], r == raw, True, member)
    row = csv_index[(r['caseId'], r['tool'])]
    eq('E3_csv_outcome:' + r['caseId'] + ':' + r['tool'], row['outcome'], r['outcome'])
    eq('E3_csv_stratum:' + r['caseId'] + ':' + r['tool'], row['stratum'], r['stratum'])
    eq('E3_csv_time:' + r['caseId'] + ':' + r['tool'], float(row['medianColdPipelineSeconds']), r['medianWallSeconds'])
    if r['outcome'] == 'execution_error':
        eq('E3_error_attempts:' + r['caseId'], [a['outcome'] for a in r['attempts']], ['execution_error'] * 3)
        continue
    semantic_pass = all(s['preserved'] for s in r['semanticChecks'].values())
    for key, value in r['semanticChecks'].items():
        eq('E3_preservation_flag:' + r['caseId'] + ':' + r['tool'] + ':' + key,
           value['preserved'], not value['missing'] and not value['extra'])
    g = r['graphicalChecks']
    graphic_pass = g['finitePositiveViewBox'] and g['sourceGlyphPresence']['preserved'] and not g['coincidentSourceCentres']
    eq('E3_outcome_from_recorded_checks:' + r['caseId'] + ':' + r['tool'],
       'passed' if semantic_pass and graphic_pass else 'failed', r['outcome'])
    first = next(a for a in r['attempts'] if a['outcome'] == 'completed')
    svg_name = f"{r['caseId']}/{r['caseId']}/{r['tool']}/attempt-{first['attempt']}/result.svg"
    svg = ET.fromstring(archives[version].read(svg_name))
    viewbox = [float(x) for x in svg.attrib['viewBox'].replace(',', ' ').split()]
    viewbox_valid = len(viewbox) == 4 and all(math.isfinite(x) for x in viewbox) and viewbox[2] > 0 and viewbox[3] > 0
    eq('E3_saved_SVG_viewbox:' + r['caseId'] + ':' + r['tool'], viewbox_valid, g['finitePositiveViewBox'], svg_name)

table = []
for tool in ['rcagent', 'pypedigree', 'ped_draw']:
    selected = [r for r in composite['records'] if r['tool'] == tool]
    entry = {'tool': tool, 'common': dict(collections.Counter(r['outcome'] for r in selected if r['stratum'] == 'common')),
             'boundary': dict(collections.Counter(r['outcome'] for r in selected if r['stratum'] == 'boundary')),
             'attempt_outcomes': dict(collections.Counter(a['outcome'] for r in selected for a in r['attempts']))}
    table.append(entry)
    declared = next(t for t in composite['tools'] if t['tool'] == tool)
    eq('E3_summary_common:' + tool, entry['common'].get('passed', 0), declared['common']['passed'])
    eq('E3_summary_boundary:' + tool, entry['boundary'].get('passed', 0), declared['boundary']['passed'])
    med = statistics.median(r['medianWallSeconds'] for r in selected if r['stratum'] == 'common')
    eq('E3_summary_timing:' + tool, med, declared['medianOfCommonCaseMedianSeconds'])

legacy = ev.load('R', E + '/evidence/e3-v1c-original-receipt.json')
legacy_pyp = [r for r in legacy['records'] if r['tool'] == 'pypedigree']
negatives = [{k: v for k, v in r.items() if k not in ['attempts', 'medianWallSeconds', 'maximumProcessRssKiB']}
             for r in composite['records'] if r['outcome'] != 'passed']
timeout_calls = sum(c.get('outcome') == 'timeout' for r in composite['records'] for a in r['attempts'] for c in a['calls'])
integrated = ev.load('R', E + '/evidence/integrated-applicability-v1.json')
integrated_zip = zipread('integrated-applicability-v1-raw.zip')
integrated_csv = list(csv.DictReader(io.StringIO(ev.read('R', E + '/evidence/integrated-e3-case-table-v1.csv').decode())))
ic = {r['case_id']: r for r in integrated_csv}
for r in integrated['E3']['records']:
    member = f"E3/{r['caseId']}/{r['caseId']}/rcagent/receipt.json"
    eq('integrated_E3_raw_receipt_parity:' + r['caseId'], r == json.loads(integrated_zip.read(member)), True, member)
    eq('integrated_E3_csv_outcome:' + r['caseId'], r['outcome'], ic[r['caseId']]['outcome'])
    eq('integrated_E3_attempts:' + r['caseId'], sum(a['outcome'] == 'completed' for a in r['attempts']), int(ic[r['caseId']]['attempts_completed']))

source_bindings = []
for label, z, prefix, revision in [
    ('original_E3', archives['v1c'], '', '420e989666e28370d2a694aef4072bb82345a821'),
    ('integrated_E3', integrated_zip, 'E3/', '5b1849dd56059c9b2ac2d155174824d413445c43'),
]:
    receipt = json.loads(z.read(prefix + 'E3-01/receipt.json'))
    for rel, wanted in receipt['sourceHashes']['rcagentPackage'].items():
        actual = digest(ev.read('R', 'packages/mermaid-clinical-diagrams/' + rel, revision))
        eq('implementation_source:' + label + ':' + rel, actual, wanted)
        source_bindings.append({'scope': label, 'revision': revision, 'path': rel, 'sha256': actual, 'passed': actual == wanted})

e3 = {'scope': 'Recount of retained records, CSV and raw receipt parity; saved SVG viewBox check only. No comparator/render rerun or new geometry/semantic cohort.',
      'case_templates': len(corpus['cases']),
      'family_id_instances': sum(len({r['familyId'] for r in c['rows']}) for c in corpus['cases']),
      'represented_people_range': [min(len(c['rows']) for c in corpus['cases']), max(len(c['rows']) for c in corpus['cases'])],
      'case_tool_slots': len(composite['records']),
      'outcomes': dict(collections.Counter(r['outcome'] for r in composite['records'])),
      'attempt_outcomes': dict(collections.Counter(a['outcome'] for r in composite['records'] for a in r['attempts'])),
      'timeout_calls': timeout_calls, 'by_tool': table, 'negative_cases': negatives,
      'original_pypedigree_scorer_outcomes': dict(collections.Counter(r['outcome'] for r in legacy_pyp)),
      'original_pypedigree_failed_case_ids': [r['caseId'] for r in legacy_pyp if r['outcome'] != 'passed'],
      'interrupted_attempt': ev.load('R', E + '/evidence/e3-v1b-interrupted/interruption-receipt.json'),
      'integrated': {'outcomes': dict(collections.Counter(r['outcome'] for r in integrated['E3']['records'])),
                     'attempt_outcomes': dict(collections.Counter(a['outcome'] for r in integrated['E3']['records'] for a in r['attempts'])),
                     'newly_executed_tools_in_historical_receipt': integrated['E3']['toolsNewlyExecuted'],
                     'fresh_cohort': False}, 'implementation_hash_bindings': source_bindings}

projection = ev.load('R', E + '/evidence/integrated-e4-v1/projection-receipt.json')
identity = ev.load('R', E + '/evidence/integrated-e4-v1/genomics-identity-receipt.json')
numeric = ev.load('R', E + '/evidence/integrated-e4-v1/numerical-receipt.json')
authored_oracle = ev.load('R', E + '/e4/corpus.json')
projected_corpus_member = 'E4-projection/projected-numerical-corpus.json'
projected_corpus_bytes = integrated_zip.read(projected_corpus_member)
oracle = json.loads(projected_corpus_bytes)
eq('E4_projected_corpus_hash', digest(projected_corpus_bytes), numeric['corpusSha256'], projected_corpus_member)
eq('E4_projected_corpus_source', oracle['candidateRevision'], projection['candidateRevision'])
eq('E4_projected_tolerance', oracle['absoluteTolerance'], numeric['absoluteTolerance'])
for record in projection['records']:
    for check in record['checks']:
        if 'expected' in check:
            eq('E4_projection_recorded_equality:' + record['id'] + ':' + check['name'],
               check['observed'] == check['expected'], check['passed'])
        else:
            eq('E4_projection_recorded_rejection:' + record['id'] + ':' + check['name'],
               check['observed'] == 'explicit_rejection', check['passed'])
tol = oracle['absoluteTolerance']
numerical_checks = []
matrices = {}
for case in oracle['cases']:
    authored = next(c for c in authored_oracle['cases'] if c['id'] == case['id'])
    for key in ['expectedPhi', 'expectedInbreeding']:
        eq('E4_projected_oracle_preserved:' + case['id'] + ':' + key, case.get(key), authored.get(key))
    row_fields = ['individualId', 'paternalId', 'maternalId', 'sex']
    normalize_rows = lambda rows: sorted([{k:r[k] for k in row_fields} for r in rows], key=lambda r:r['individualId'])
    eq('E4_projected_rows_preserved:' + case['id'], normalize_rows(case['rows']), normalize_rows(authored['rows']))
    receipt = next(x for x in numeric['cases'] if x['id'] == case['id'])
    if receipt['outcome'] == 'unsupported':
        continue
    rows_member = 'E4-numerical/' + case['id'] + '/rows.tsv'
    stored_rows = list(csv.DictReader(io.StringIO(integrated_zip.read(rows_member).decode()), delimiter='\t'))
    expected_rows = [{'individualId':r['individualId'], 'paternalId':r['paternalId'] or '0',
                      'maternalId':r['maternalId'] or '0',
                      'sex':str({'male':1,'female':2,'unknown':3,'other':3}[r['sex']])} for r in case['rows']]
    eq('E4_archived_R_input_rows:' + case['id'], stored_rows, expected_rows, rows_member)
    member = 'E4-numerical/' + case['id'] + '/phi.csv'
    raw = integrated_zip.read(member)
    records = list(csv.reader(io.StringIO(raw.decode())))
    cols = records[0][1:]
    row_ids = [r[0] for r in records[1:]]
    matrix = [[float(x) for x in r[1:]] for r in records[1:]]
    index = {label: i for i, label in enumerate(cols)}
    matrices[case['id']] = {'columns': cols, 'matrix': matrix, 'source_member': member, 'sha256': digest(raw)}
    results = [
        {'name': 'ordered_ids', 'passed': cols == row_ids == [r['individualId'] for r in case['rows']]},
        {'name': 'finite', 'passed': all(math.isfinite(x) for row in matrix for x in row)},
        {'name': 'symmetry', 'passed': all(abs(matrix[i][j] - matrix[j][i]) <= tol for i in range(len(cols)) for j in range(len(cols)))},
    ]
    for a, b, expected in case['expectedPhi']:
        actual = matrix[index[a]][index[b]]
        results.append({'name': 'phi', 'a': a, 'b': b, 'observed': actual, 'expected': expected, 'passed': abs(actual - expected) <= tol})
    for label, expected in case['expectedInbreeding'].items():
        actual = 2 * matrix[index[label]][index[label]] - 1
        results.append({'name': 'inbreeding', 'id': label, 'observed': actual, 'expected': expected, 'passed': abs(actual - expected) <= tol})
    eq('E4_saved_matrix_checks:' + case['id'], results, receipt['checks'], member)
    numerical_checks.extend({'case_id': case['id'], **x} for x in results)
eq('E4_genomic_receipt_record_parity', next(r for r in projection['records'] if r['id'] == 'PM-A03'), identity)
for rel, expected in projection['sourceSha256'].items():
    eq('E4_projection_implementation:' + rel, digest(ev.read('R', 'packages/mermaid-clinical-diagrams/' + rel, projection['candidateRevision'])), expected)
old_e4 = {}
for version in ['v1', 'v2', 'v3']:
    d = ev.load('R', E + '/evidence/e4-projection-' + version + '/projection-receipt.json')
    old_e4[version] = {'source': d['candidateRevision'], 'status': d['status'],
                      'records': [{'id': r['id'], 'outcome': r.get('outcome'),
                                   'passed_checks': sum(c['passed'] for c in r.get('checks', [])),
                                   'failed_checks': sum(not c['passed'] for c in r.get('checks', []))}
                                  for r in d['records']]}
e4 = {'scope': 'Stored output recount and recomputation from archived R matrices; no R/kinship2 or plugin execution.',
      'projection_source': projection['candidateRevision'],
      'projection_records': [{'id': r['id'], 'passed_checks': sum(c['passed'] for c in r['checks']),
                              'failed_checks': sum(not c['passed'] for c in r['checks'])} for r in projection['records']],
      'projection_identity_passed': sum(c['passed'] for r in projection['records'] for c in r['checks']),
      'projection_identity_failed': sum(not c['passed'] for r in projection['records'] for c in r['checks']),
      'numerical_case_outcomes': dict(collections.Counter(c['outcome'] for c in numeric['cases'])),
      'numerical_check_names': dict(collections.Counter(c['name'] for c in numerical_checks)),
      'numerical_checks_passed': sum(c['passed'] for c in numerical_checks),
      'numerical_checks_failed': sum(not c['passed'] for c in numerical_checks),
      'unsupported_cases': [c for c in numeric['cases'] if c['outcome'] == 'unsupported'],
      'absolute_tolerance': tol, 'matrix_rechecks': numerical_checks, 'matrix_sources': matrices,
      'numerical_input': {'member': projected_corpus_member, 'sha256': digest(projected_corpus_bytes),
                          'author_order_is_not_projection_order': True,
                          'first_audit_attempt': 'new-verification/retained-recount-attempt1.json',
                          'correction': 'Use the hash-bound projected numerical corpus supplied to the recorded R execution; original authored case order differs for E4-03 and E4-05. Stored projected row content and hand-derived oracles are checked against authored rows without imposing authored order.'},
      'historical_projection_versions': old_e4}

e1 = ev.load('M', P + '/receiving-evidence/standards-evidence/e1-result.json')
e1tap = ev.read('M', P + '/receiving-evidence/standards-evidence/e1.stdout.tap').decode()
e1counts = {k: int(re.findall(r'^# ' + k + r' (\d+)$', e1tap, re.M)[-1]) for k in e1['counts']}
eq('E1_retained_TAP_counts', e1counts, e1['counts'])
e2 = ev.load('M', E + '/e2/RESULTS.json')
hashes = json.loads((__import__('audit_support').OUT / 'new-verification/hash-verification.json').read_text())
tap_path = next(x['location']['path'] for x in hashes['checks'] if x['group'] == 'E2_final_TAP_hash')
tap = ev.read('M', tap_path).decode()
e2counts = {k: int(re.findall(r'^# ' + k + r' (\d+)$', tap, re.M)[-1]) for k in ['tests', 'pass', 'fail', 'cancelled', 'skipped', 'todo']}
eq('E2_retained_TAP_tests', e2counts['tests'], e2['completeSuite']['tests'])
eq('E2_retained_TAP_passes', e2counts['pass'], e2['completeSuite']['passed'])
mutation = ev.load('M', E + '/e2/mutation/attempt-1/summary.json')
mutation_counts = dict(collections.Counter(r['classification'] for r in mutation['results']))
eq('E2_mutation_record_count', len(mutation['results']), mutation['frozen_denominator'])
eq('E2_mutation_classification_counts', mutation_counts, mutation['counts'])
eq('E2_mutation_passing_baselines', sum(r['baseline_classification'] == 'baseline_passed' for r in mutation['results']), mutation['passing_baselines'])
engineering = {'scope': 'Retained TAP and mutation receipt recount only; no tests or mutations executed.',
               'E1': {'source_revision': e1['sourceRevision'], 'tap_counts': e1counts},
               'E2': {'source_revision': e2['productionRevision'], 'oracle_revision': e2['oracleRevision'],
                      'tap_counts': e2counts, 'named_groups': len(e2['e2Groups']),
                      'mutation_records': len(mutation['results']), 'mutation_counts': mutation_counts,
                      'passing_baselines': mutation['passing_baselines'],
                      'distinct_mutation_test_names': len({r['test_name'] for r in mutation['results']})}}

for z in archives.values():
    z.close()
integrated_zip.close()
report = {'completed_at_utc': now(), 'E3': e3, 'E4': e4, 'E1_E2': engineering,
          'pinned_evidence_reads': list(ev.reads.values()),
          'validation': {'checks': len(checks), 'passed': sum(x['passed'] for x in checks),
                         'failed': sum(not x['passed'] for x in checks)}, 'checks': checks}
save('retained-recount.json', report)
save('recount-git-commands.json', ev.commands)
print(json.dumps({'validation': report['validation'], 'E3': {k:v for k,v in e3.items() if k not in ['negative_cases','implementation_hash_bindings']},
                  'E3_negative_cases': negatives,
                  'E4': {k:v for k,v in e4.items() if k not in ['matrix_rechecks','matrix_sources','historical_projection_versions']},
                  'E1_E2': engineering,
                  'failed_checks': [x for x in checks if not x['passed']]}, indent=2))
if any(not c['passed'] for c in checks):
    raise SystemExit(1)
