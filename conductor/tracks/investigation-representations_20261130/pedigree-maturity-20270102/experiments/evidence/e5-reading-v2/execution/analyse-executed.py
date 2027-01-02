"""Freeze all raw blinded submissions before accessing references or scoring."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--responses', type=Path, nargs=3, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=False)
raw = []
for index, path in enumerate(args.responses, 1):
    data = path.read_bytes()
    name = 'raw-submission-' + str(index) + '.json'
    (args.output / name).write_bytes(data)
    raw.append({'input': str(path), 'retained': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
freeze = {'schemaVersion': 1, 'frozenAt': datetime.now(timezone.utc).isoformat(), 'submissions': raw, 'referenceAccessStatus': 'All three raw submissions retained and hashed before reference answers are read.'}
(args.output / 'submission-freeze.json').write_text(json.dumps(freeze, indent=2) + '\n')
responses = [json.loads((args.output / item['retained']).read_text()) for item in raw]
instrument = json.loads((HERE / 'instrument-v2.json').read_text())
allocations = json.loads((HERE / 'allocation-v2.json').read_text())
expected_readers = {reader['readerId'] for reader in allocations['readers']}
if any(not isinstance(response, dict) for response in responses):
    raise SystemExit('Each frozen submission must be a JSON object; raw bytes remain retained')
if {response.get('readerId') for response in responses} != expected_readers or len({response.get('readerId') for response in responses}) != 3:
    raise SystemExit('Three distinct frozen assigned reader IDs are required before analysis')
if any(response.get('instrumentId') != instrument['instrumentId'] for response in responses):
    raise SystemExit('Frozen submission instrument identity differs from the assigned instrument')
key = json.loads((HERE / 'answer-key-v2.json').read_text())
expected = {answer['questionId']: answer for answer in key['answers']}
case_questions = {case['id']: [q['id'] for q in case['questions']] for case in instrument['cases']}
allocation = {reader['readerId']: {item['caseId']: item['modality'] for item in reader['assignments']} for reader in allocations['readers']}
records = []
reader_metadata = []
for response in responses:
    reader_id = response['readerId']
    supplied = {}
    duplicate_ids = set()
    invalid_entries = []
    answers = response.get('answers', [])
    invalid_container = not isinstance(answers, list)
    if invalid_container:
        answers = []
    for index, answer in enumerate(answers):
        if not isinstance(answer, dict) or not isinstance(answer.get('questionId'), str):
            invalid_entries.append({'index': index, 'value': answer, 'classification': 'invalid_unassigned', 'reason': 'Answer must be an object with a string questionId; it cannot be assigned to a planned question slot.'})
            continue
        qid = answer.get('questionId')
        if qid in supplied:
            duplicate_ids.add(qid)
        supplied[qid] = answer
    viewed = {}
    image_entries = response.get('imageViewing', [])
    invalid_image_entries = []
    if not isinstance(image_entries, list):
        invalid_image_entries.append({'value': image_entries, 'reason': 'imageViewing must be an array'})
        image_entries = []
    for index, item in enumerate(image_entries):
        if not isinstance(item, dict) or not isinstance(item.get('caseId'), str):
            invalid_image_entries.append({'index': index, 'value': item, 'reason': 'Image viewing entry requires a string caseId'})
            continue
        case_id = item['caseId']
        if case_id in viewed:
            viewed[case_id] = {'actuallyViewed': False, 'problem': 'Duplicate viewing declarations require separate review'}
        else:
            viewed[case_id] = item
    reader_metadata.append({'readerId': reader_id, 'model': response.get('model'), 'imageViewing': response.get('imageViewing', []), 'limitations': response.get('limitations', []), 'invalidAnswerContainer': invalid_container, 'invalidAnswerEntries': invalid_entries, 'invalidImageViewingEntries': invalid_image_entries, 'extraQuestionIds': sorted(str(qid) for qid in supplied if qid not in expected), 'duplicateQuestionIds': sorted(str(qid) for qid in duplicate_ids), 'authority': 'Image viewing self-report must be checked against actual tool receipts by the receiving integrator.'})
    for qid, reference in expected.items():
        case_id = reference['caseId']; modality = allocation[reader_id][case_id]; answer = supplied.get(qid)
        record = {'readerId': reader_id, 'caseId': case_id, 'questionId': qid, 'modality': modality, 'expectedChoice': reference['choiceId'], 'criticalQuestion': reference['criticalMisreadEndpoint'], 'response': answer}
        if modality != 'canonical-text' and viewed.get(case_id, {}).get('actuallyViewed') is not True:
            outcome = 'unsupported_image_input'
        elif qid in duplicate_ids or (answer is not None and answer.get('choiceId') not in ('a', 'b', 'c', 'abstain')):
            outcome = 'invalid'
        elif answer is None:
            outcome = 'missing'
        elif answer['choiceId'] == 'abstain':
            outcome = 'abstained'
        else:
            outcome = 'correct' if answer['choiceId'] == reference['choiceId'] else 'incorrect'
        record['outcome'] = outcome
        record['criticalMisread'] = reference['criticalMisreadEndpoint'] and outcome == 'incorrect'
        records.append(record)
modalities = ['image-only', 'image-plus-reading', 'canonical-text']
def summarize(rows):
    counts = {outcome: sum(row['outcome'] == outcome for row in rows) for outcome in ['correct', 'incorrect', 'abstained', 'missing', 'invalid', 'unsupported_image_input']}
    return {'plannedQuestions': 26, 'recordedQuestionSlots': len(rows), 'counts': counts, 'exactCorrectFraction': counts['correct'] / 26, 'criticalQuestionDenominator': 17, 'criticalMisreads': sum(row['criticalMisread'] for row in rows)}

summaries = []
for modality in modalities:
    rows = [row for row in records if row['modality'] == modality]
    summaries.append({'modality': modality, **summarize(rows)})
reader_summaries = [{'readerId': reader_id, **summarize([row for row in records if row['readerId'] == reader_id])} for reader_id in sorted(expected_readers)]
families = []
for case_id, qids in case_questions.items():
    scores = {}
    for modality in modalities:
        rows = [row for row in records if row['caseId'] == case_id and row['modality'] == modality]
        correct = sum(row['outcome'] == 'correct' for row in rows)
        scores[modality] = {'correct': correct, 'planned': len(qids), 'fraction': correct / len(qids), 'allCorrect': correct == len(qids)}
    families.append({'caseId': case_id, 'scores': scores, 'pairedDifferenceImagePlusReadingMinusImage': scores['image-plus-reading']['fraction'] - scores['image-only']['fraction'], 'pairedDifferenceCanonicalMinusImage': scores['canonical-text']['fraction'] - scores['image-only']['fraction']})
report = {'schemaVersion': 1, 'instrumentId': instrument['instrumentId'], 'analysedAt': datetime.now(timezone.utc).isoformat(), 'submissionFreezeSha256': hashlib.sha256((args.output / 'submission-freeze.json').read_bytes()).hexdigest(), 'referenceSha256': hashlib.sha256((HERE / 'answer-key-v2.json').read_bytes()).hexdigest(), 'status': 'primary_descriptive_analysis_before_adjudication', 'adjudication': 'not_performed', 'modalitySummaries': summaries, 'readerSummaries': reader_summaries, 'familyScores': families, 'readerMetadata': reader_metadata, 'questionRecords': records, 'limitations': ['Three correlated sessions of the exposed model family; no human observations or independent-model claim.', 'Designed families and dependent questions; no population inference or pseudoreplicated confidence interval.', 'Representation conditions provide different information; differences are not isolated visual reasoning effects.', 'Primary original denominator retained; subsequent instrument findings require a separate sensitivity report.']}
(args.output / 'analysis.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'status': report['status'], 'modalities': summaries}))
