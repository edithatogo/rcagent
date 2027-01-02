"""Compare full saved-score JSON and independently recount frozen E5 exposures."""
import collections
from datetime import datetime
import gzip
import json
from audit_support import E, F, OUT, Evidence, digest, now, save

ev = Evidence()
checks = []


def eq(name, actual, expected):
    checks.append({'check': name, 'passed': actual == expected,
                   'actual': actual, 'expected': expected})


def diff(a, b, path=''):
    if isinstance(a, dict) and isinstance(b, dict):
        result = []
        for key in sorted(a.keys() | b.keys()):
            child = path + '/' + key.replace('~', '~0').replace('/', '~1')
            if key not in a or key not in b:
                result.append({'path': child, 'original': a.get(key), 'replayed': b.get(key), 'missing_key': True})
            else:
                result.extend(diff(a[key], b[key], child))
        return result
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [item for i, (x, y) in enumerate(zip(a, b)) for item in diff(x, y, path + '/' + str(i))]
    return [] if a == b else [{'path': path, 'original': a, 'replayed': b}]


replay = OUT / 'new-verification/e5-score-replay'
original_bytes = ev.read('R', F + '/primary/analysis.json')
original = json.loads(original_bytes)
replayed_bytes = (replay / 'analysis.json').read_bytes()
replayed = json.loads(replayed_bytes)
differences = diff(original, replayed)
allowed = ['/analysedAt', '/submissionFreezeSha256']
eq('full_JSON_only_documented_run_metadata_changed', sorted(x['path'] for x in differences), allowed)
stable_original = {k:v for k,v in original.items() if '/' + k not in allowed}
stable_replayed = {k:v for k,v in replayed.items() if '/' + k not in allowed}
eq('complete_stable_JSON_parity', stable_original == stable_replayed, True)
eq('all_question_records_exact_parity', original['questionRecords'] == replayed['questionRecords'], True)

old_freeze = ev.load('R', F + '/primary/submission-freeze.json')
new_freeze_bytes = (replay / 'submission-freeze.json').read_bytes()
new_freeze = json.loads(new_freeze_bytes)
freeze_differences = diff(old_freeze, new_freeze)
eq('submission_freeze_only_time_and_input_locations_changed',
   sorted(x['path'] for x in freeze_differences),
   ['/frozenAt'] + ['/submissions/' + str(i) + '/input' for i in range(3)])
eq('replayed_submission_freeze_hash', replayed['submissionFreezeSha256'], digest(new_freeze_bytes))
eq('primary_analysis_hash_binding', digest(original_bytes), ev.load('R', F + '/primary-freeze.json')['analysisSha256'])
command = next(json.loads(line) for line in (OUT / 'new-verification/commands.jsonl').read_text().splitlines()
               if json.loads(line)['label'] == 'R019-e5-frozen-score-replay')
eq('scorer_exit', command['exit_code'], 0)
eq('scorer_stdout_byte_parity', gzip.decompress((OUT / command['stdout_path']).read_bytes()), ev.read('R', F + '/execution/stdout.txt'))
checks[-1]['actual'] = command['stdout_sha256']
checks[-1]['expected'] = digest(ev.read('R', F + '/execution/stdout.txt'))
eq('scorer_stderr_empty', len(gzip.decompress((OUT / command['stderr_path']).read_bytes())), 0)

instrument = ev.load('R', E + '/e5/instrument-v2.json')
allocation = ev.load('R', E + '/e5/allocation-v2.json')
key = ev.load('R', E + '/e5/answer-key-v2.json')
questions = {q['id']: {'caseId': c['id'], **q} for c in instrument['cases'] for q in c['questions']}
references = {q['questionId']: q for q in key['answers']}
eq('instrument_unique_question_ids', sum(len(c['questions']) for c in instrument['cases']), len(questions))
eq('reference_unique_question_ids', len(key['answers']), len(references))
eq('instrument_key_question_set', sorted(questions), sorted(references))
eq('reference_sha', original['referenceSha256'], digest(ev.read('R', E + '/e5/answer-key-v2.json')))
for qid, ref in references.items():
    eq('key_question_family:' + qid, ref['caseId'], questions[qid]['caseId'])
    eq('key_choice_is_supplied:' + qid, ref['choiceId'] in {c['id'] for c in questions[qid]['choices']}, True)
families = {c['id']: c for c in instrument['cases']}
modalities = ['canonical-text', 'image-only', 'image-plus-reading']
assigned = {r['readerId']: {a['caseId']: a['modality'] for a in r['assignments']} for r in allocation['readers']}
for c in families:
    eq('one_family_exposure_per_modality:' + c, sorted(a[c] for a in assigned.values()), modalities)
for reader in allocation['readers']:
    eq('reader_unique_assignment_count:' + reader['readerId'], len(reader['assignments']), len(families))
    eq('reader_assignment_families:' + reader['readerId'], sorted(assigned[reader['readerId']]), sorted(families))

independent_rows = []
models = []
all_answers = []
image_attestations = []
for index, reader_id in enumerate(['R01', 'R02', 'R03'], 1):
    raw = ev.read('R', F + '/original/' + reader_id + '.json')
    response = json.loads(raw)
    eq('replay_raw_copy:' + reader_id, digest((replay / ('raw-submission-' + str(index) + '.json')).read_bytes()), digest(raw))
    eq('primary_raw_copy:' + reader_id, digest(ev.read('R', F + '/primary/raw-submission-' + str(index) + '.json')), digest(raw))
    eq('new_freeze_copy_hash:' + reader_id, new_freeze['submissions'][index - 1]['sha256'], digest(raw))
    eq('new_freeze_copy_size:' + reader_id, new_freeze['submissions'][index - 1]['bytes'], len(raw))
    eq('response_assigned_reader:' + reader_id, response['readerId'], reader_id)
    eq('response_instrument:' + reader_id, response['instrumentId'], instrument['instrumentId'])
    answers = {a['questionId']: a for a in response['answers']}
    eq('response_unique_question_count:' + reader_id, len(response['answers']), len(answers))
    eq('response_question_set:' + reader_id, sorted(answers), sorted(questions))
    viewed = {a['caseId']: a for a in response['imageViewing']}
    image_cases = [c for c, m in assigned[reader_id].items() if m != 'canonical-text']
    eq('image_declaration_unique:' + reader_id, len(viewed), len(response['imageViewing']))
    eq('image_declarations_match_assignments:' + reader_id, sorted(viewed), sorted(image_cases))
    for c, declaration in viewed.items():
        eq('image_filename:' + reader_id + ':' + c, declaration['file'], c + '.png')
        eq('image_viewing_attestation:' + reader_id + ':' + c, declaration['actuallyViewed'], True)
        image_attestations.append({'readerId': reader_id, **declaration})
    for qid, answer in answers.items():
        ref = references[qid]
        mod = assigned[reader_id][ref['caseId']]
        outcome = ('unsupported_image_input' if mod != 'canonical-text' and viewed[ref['caseId']]['actuallyViewed'] is not True
                   else 'invalid' if answer['choiceId'] not in ['a', 'b', 'c', 'abstain']
                   else 'abstained' if answer['choiceId'] == 'abstain'
                   else 'correct' if answer['choiceId'] == ref['choiceId'] else 'incorrect')
        independent_rows.append({'readerId': reader_id, 'caseId': ref['caseId'], 'questionId': qid,
                                 'modality': mod, 'expectedChoice': ref['choiceId'],
                                 'criticalQuestion': ref['criticalMisreadEndpoint'], 'response': answer,
                                 'outcome': outcome,
                                 'criticalMisread': ref['criticalMisreadEndpoint'] and outcome == 'incorrect'})
    all_answers.extend(response['answers'])
    models.append({'readerId': reader_id, 'model': response['model']})
sortkey = lambda r: (r['readerId'], r['questionId'])
eq('independent_recount_all_78_records', sorted(independent_rows, key=sortkey), sorted(original['questionRecords'], key=sortkey))
checks[-1]['actual'] = {'record_count': len(independent_rows), 'full_records_in': 'independently_recounted_records'}
checks[-1]['expected'] = {'record_count': len(original['questionRecords']), 'pinned_path': F + '/primary/analysis.json'}
outcomes = ['correct', 'incorrect', 'abstained', 'missing', 'invalid', 'unsupported_image_input']
summary = []
for mod in modalities:
    rows = [r for r in independent_rows if r['modality'] == mod]
    data = {'modality': mod, 'plannedQuestions': len(questions), 'recordedQuestionSlots': len(rows),
            'counts': {o: sum(r['outcome'] == o for r in rows) for o in outcomes},
            'exactCorrectFraction': sum(r['outcome'] == 'correct' for r in rows) / len(questions),
            'criticalQuestionDenominator': sum(r['criticalQuestion'] for r in rows),
            'criticalMisreads': sum(r['criticalMisread'] for r in rows)}
    summary.append(data)
    eq('independent_modality_denominators_and_counts:' + mod, data,
       next(x for x in original['modalitySummaries'] if x['modality'] == mod))
for row in original['familyScores']:
    for mod in modalities:
        data = [r for r in independent_rows if r['caseId'] == row['caseId'] and r['modality'] == mod]
        correct = sum(r['outcome'] == 'correct' for r in data)
        eq('family_score:' + row['caseId'] + ':' + mod,
           {'correct': correct, 'planned': len(families[row['caseId']]['questions']),
            'fraction': correct / len(families[row['caseId']]['questions']), 'allCorrect': correct == len(data)}, row['scores'][mod])

adjudication = ev.load('R', F + '/adjudication.json')
independent_review = ev.load('R', F + '/independent-review/E5-independent-results-review.json')
submissions = ev.load('R', F + '/original/submissions-freeze.json')
primary_freeze = ev.load('R', F + '/primary-freeze.json')
timeline = [{'event': 'original_submissions_frozen', 'utc': submissions['freezeTimeUtc']},
            {'event': 'primary_analysis', 'utc': original['analysedAt']},
            {'event': 'primary_outputs_frozen', 'utc': primary_freeze['frozenAt']},
            {'event': 'unblinded_agent_peer_review', 'utc': independent_review['reviewedAtUtc']},
            {'event': 'post_primary_adjudication_record', 'utc': adjudication['adjudicatedAt']}]
eq('recorded_time_order', [datetime.fromisoformat(t['utc']) for t in timeline] == sorted(datetime.fromisoformat(t['utc']) for t in timeline), True)
identity = {'distinct_adjudicator_session_or_model_identity_established': False,
            'adjudication_top_level_fields': list(adjudication),
            'named_peer_reviewer': independent_review['reviewer'],
            'reader_session_tasks': [{'readerId': r['readerId'], 'sessionTask': r['sessionTask']} for r in submissions['files']],
            'finding': 'Temporal separation of the adjudication record is supported. The adjudication record does not identify a distinct adjudicator session/model. The named unblinded peer review is separate evidence and does not establish that its reviewer was the adjudicator. No three-independent-blind-scoring-agent or clinical ground-truth claim is verified.',
            'image_evidence': adjudication['imageActivityEvidence'],
            'blinding_evidence': adjudication['blindingEvidence'], 'recorded_timeline': timeline,
            'admission': ev.load('R', F + '/original/admission.json')}
counts = {'families': len(families), 'unique_questions': len(questions),
          'unique_critical_questions': sum(r['criticalMisreadEndpoint'] for r in references.values()),
          'readers': len(assigned), 'question_exposures': len(independent_rows),
          'outcomes': {o: sum(r['outcome'] == o for r in independent_rows) for o in outcomes},
          'critical_exposures': sum(r['criticalQuestion'] for r in independent_rows),
          'critical_misreads': sum(r['criticalMisread'] for r in independent_rows),
          'family_condition_cells': len(families) * len(modalities),
          'ceiling_family_condition_cells': sum(s['allCorrect'] for r in original['familyScores'] for s in r['scores'].values()),
          'unanimous_question_triples': sum(len({r['response']['choiceId'] for r in independent_rows if r['questionId'] == qid}) == 1 for qid in questions),
          'image_case_attestations': len(image_attestations),
          'non_null_confidence_values': sum(a.get('confidence') is not None for a in all_answers)}
stable_bytes = json.dumps(stable_original, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
report = {'completed_at_utc': now(), 'scope': 'Reproduction of deterministic scoring over existing frozen agent submissions only.',
          'analysis_original_sha256': digest(original_bytes), 'analysis_replayed_sha256': digest(replayed_bytes),
          'byte_identical_analysis': original_bytes == replayed_bytes,
          'stable_JSON_equal': stable_original == stable_replayed, 'stable_JSON_canonical_sha256': digest(stable_bytes),
          'analysis_differences': differences, 'submission_freeze_differences': freeze_differences,
          'differences_explanation': 'Only the new analysis timestamp and the hash of the new submission freeze differ. That freeze differs only in its timestamp and three local input paths; raw response bytes and scores are unchanged.',
          'scorer_command_receipt': command, 'counts': counts, 'modality_summaries': summary,
          'reader_models': models, 'identity_and_inference_limits': identity,
          'independently_recounted_records': independent_rows, 'image_attestations': image_attestations,
          'validation': {'checks': len(checks), 'passed': sum(c['passed'] for c in checks), 'failed': sum(not c['passed'] for c in checks)},
          'checks': checks, 'pinned_evidence_reads': list(ev.reads.values())}
save('e5-parity.json', report)
save('e5-parity-git-commands.json', ev.commands)
print(json.dumps({k: report[k] for k in ['validation', 'analysis_original_sha256', 'analysis_replayed_sha256', 'byte_identical_analysis', 'stable_JSON_equal', 'analysis_differences', 'counts', 'modality_summaries']}, indent=2))
if any(not c['passed'] for c in checks):
    raise SystemExit(1)
