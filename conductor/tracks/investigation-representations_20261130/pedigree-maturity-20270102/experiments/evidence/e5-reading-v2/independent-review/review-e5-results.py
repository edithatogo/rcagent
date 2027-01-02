"""Read-only independent verification of frozen E5 originals and primary output."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path('/workspace/scratch/2ad9753960bb')
RESEARCH = ROOT / 'rcagent-research'
EXPERIMENTS = RESEARCH / 'conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/experiments'
METHOD = EXPERIMENTS / 'e5'
PRIMARY = EXPERIMENTS / 'evidence/e5-reading-v2'
EXECUTION = ROOT / 'pedigree-e5-execution'
ASSETS = ROOT / 'pedigree-e5-preparation-v2c'
OUTPUT = ROOT / 'types-evidence'
PRIMARY_COMMIT = '2a28bb91794793f5cc0214f08f0e924023047d7a'
PRODUCTION_COMMIT = '5b1849dd56059c9b2ac2d155174824d413445c43'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        assert key not in result, 'Duplicate JSON object key: ' + key
        result[key] = value
    return result


def load(path):
    return json.loads(path.read_text(), object_pairs_hook=strict_object)


def entry(path):
    data = path.read_bytes()
    return {'path': str(path), 'bytes': len(data), 'sha256': sha(data)}


def verify(path, receipt):
    data = path.read_bytes()
    assert len(data) == receipt['bytes'], str(path)
    assert sha(data) == receipt['sha256'], str(path)


def time(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


submission_freeze = load(EXECUTION / 'submissions-freeze.json')
admission = load(EXECUTION / 'admission.json')
asset_freeze_path = EXPERIMENTS / 'freeze-e5-assets-v2.json'
asset_freeze = load(asset_freeze_path)
primary_freeze = load(PRIMARY / 'primary-freeze.json')
execution = load(PRIMARY / 'execution/receipt.json')
assert admission['decision'] == 'admitted_for_frozen_agent_evaluation'
assert admission['productionRevision'] == asset_freeze['sourceRevision'] == PRODUCTION_COMMIT
assert admission['independentReviewSha256'] == sha((OUTPUT / 'E5-v2c-independent-review.json').read_bytes())
assert submission_freeze['status'] == 'three_original_submissions_frozen_before_scoring_or_adjudication'
assert primary_freeze['status'] == 'primary_output_frozen_before_adjudication'
assert execution['exitCode'] == 0
assert time(asset_freeze['frozenAt']) < time(admission['timestampUtc']) < time(submission_freeze['freezeTimeUtc']) < time(execution['startedAt']) < time(execution['completedAt']) < time(primary_freeze['frozenAt'])
for relative, record in asset_freeze['methodFiles'].items():
    verify(EXPERIMENTS / relative, record)
for relative, record in asset_freeze['assets'].items():
    verify(ASSETS / relative, record)
for relative, record in primary_freeze['files'].items():
    verify(PRIMARY / relative, record)
    repository_path = str((PRIMARY / relative).relative_to(RESEARCH))
    committed = subprocess.check_output(['git', 'show', PRIMARY_COMMIT + ':' + repository_path], cwd=RESEARCH)
    assert committed == (PRIMARY / relative).read_bytes()
asset_blob = subprocess.check_output(['git', 'show', admission['assetFreezeCommit'] + ':' + str(asset_freeze_path.relative_to(RESEARCH))], cwd=RESEARCH)
assert asset_blob == asset_freeze_path.read_bytes()
assert primary_freeze['coordinatorFreezeSha256'] == sha((EXECUTION / 'submissions-freeze.json').read_bytes())
assert primary_freeze['analysisSha256'] == sha((PRIMARY / 'primary/analysis.json').read_bytes())
assert primary_freeze['scorerSha256'] == asset_freeze['methodFiles']['e5/analyse.py']['sha256']
assert (PRIMARY / 'execution/analyse-executed.py').read_bytes() == (METHOD / 'analyse.py').read_bytes()
for name in ['admission.json', 'submissions-freeze.json']:
    assert (EXECUTION / name).read_bytes() == (PRIMARY / 'original' / name).read_bytes()

instrument = load(METHOD / 'instrument-v2.json')
key = load(METHOD / 'answer-key-v2.json')
allocation = load(METHOD / 'allocation-v2.json')
assert instrument['instrumentId'] == key['instrumentId'] == allocation['instrumentId']
question_map = {}
for case in instrument['cases']:
    for question in case['questions']:
        assert question['id'] not in question_map
        question_map[question['id']] = (case['id'], question)
assert len(instrument['cases']) == 8 and len(question_map) == 26
references = {answer['questionId']: answer for answer in key['answers']}
assert len(references) == len(key['answers']) == 26
assert set(references) == set(question_map)
for qid, reference in references.items():
    case_id, question = question_map[qid]
    assert reference['caseId'] == case_id
    choices = {choice['id']: choice['label'] for choice in question['choices']}
    assert set(choices) == {'a', 'b', 'c'} and len(choices) == len(question['choices'])
    assert choices[reference['choiceId']] == reference['expectedMeaning']
    assert isinstance(reference['criticalMisreadEndpoint'], bool)
assert sum(x['criticalMisreadEndpoint'] for x in references.values()) == 17

rows = []
reader_checks = []
reader_assets = []
seen_case_modalities = defaultdict(list)
original_hashes = []
for frozen in submission_freeze['files']:
    reader_id = frozen['readerId']
    raw_path = EXECUTION / frozen['path']
    verify(raw_path, frozen)
    original_hashes.append(entry(raw_path))
    response = load(raw_path)
    assert response['readerId'] == reader_id and response['instrumentId'] == instrument['instrumentId']
    assert (PRIMARY / 'original' / frozen['path']).read_bytes() == raw_path.read_bytes()
    dispatch = EXECUTION / (reader_id + '-dispatch-prompt.txt')
    assert sha(dispatch.read_bytes()) == frozen['dispatchPromptSha256']
    assert (PRIMARY / 'original' / dispatch.name).read_bytes() == dispatch.read_bytes()
    assignment = next(x for x in allocation['readers'] if x['readerId'] == reader_id)
    manifest_path = ASSETS / 'readers' / reader_id / 'manifest.json'
    manifest = load(manifest_path)
    assert [x['caseId'] for x in manifest['cases']] == assignment['caseOrder']
    assignments = {x['caseId']: x['modality'] for x in assignment['assignments']}
    assert len(assignments) == 8
    assert assignments == {x['caseId']: x['modality'] for x in manifest['cases']}
    assert all(case['questions'] == next(x['questions'] for x in instrument['cases'] if x['id'] == case['caseId']) for case in manifest['cases'])
    expected_files = {'manifest.json', 'reader-prompt.md'}
    for case in manifest['cases']:
        for recorded in case['files']:
            path = manifest_path.parent / recorded['name']
            verify(path, recorded)
            expected_files.add(recorded['name'])
    assert {path.name for path in manifest_path.parent.iterdir()} == expected_files
    answers = response['answers']
    assert isinstance(answers, list) and len(answers) == 26
    assert all(isinstance(answer, dict) and isinstance(answer.get('questionId'), str) for answer in answers)
    answer_ids = [answer['questionId'] for answer in answers]
    assert set(answer_ids) == set(question_map) and len(set(answer_ids)) == 26
    assert answer_ids == [question['id'] for case in manifest['cases'] for question in case['questions']]
    supplied = {answer['questionId']: answer for answer in answers}
    assert all(answer['choiceId'] in {'a', 'b', 'c', 'abstain'} for answer in answers)
    expected_image_cases = {case_id for case_id, modality in assignments.items() if modality != 'canonical-text'}
    reported = response['imageViewing']
    assert len(reported) == len(expected_image_cases)
    assert {item['caseId'] for item in reported} == expected_image_cases
    assert all(item['actuallyViewed'] is True and item['problem'] is None and item['file'] == item['caseId'] + '.png' for item in reported)
    assert {item['file'] for item in reported} == set(frozen['imageActivityReportedInSessionFinal'])
    for case_id, modality in assignments.items():
        seen_case_modalities[case_id].append(modality)
    for qid, (case_id, question) in question_map.items():
        answer = supplied[qid]
        reference = references[qid]
        outcome = 'abstained' if answer['choiceId'] == 'abstain' else ('correct' if answer['choiceId'] == reference['choiceId'] else 'incorrect')
        rows.append({'readerId': reader_id, 'caseId': case_id, 'questionId': qid,
                     'modality': assignments[case_id], 'expectedChoice': reference['choiceId'],
                     'choiceId': answer['choiceId'], 'criticalQuestion': reference['criticalMisreadEndpoint'],
                     'outcome': outcome, 'criticalMisread': outcome == 'incorrect' and reference['criticalMisreadEndpoint'],
                     'response': answer})
    reader_checks.append({'readerId': reader_id, 'modelReported': response['model'], 'assignedCases': 8, 'submittedAnswers': len(answers),
                          'orderMatchesManifest': True, 'viewingAttestationsMatchAssignedCasesAndSessionFinal': True,
                          'assignedImageCases': len(expected_image_cases), 'reportedLimitations': response['limitations'],
                          'allConfidenceValuesNull': all(answer.get('confidence') is None for answer in answers)})
    reader_assets.append(entry(manifest_path))
assert len(rows) == 78 and sum(row['criticalQuestion'] for row in rows) == 51
assert all(sorted(modalities) == ['canonical-text', 'image-only', 'image-plus-reading'] for modalities in seen_case_modalities.values())


def counts(subset):
    outcome_counts = {label: sum(row['outcome'] == label for row in subset) for label in ['correct', 'incorrect', 'abstained', 'missing', 'invalid', 'unsupported_image_input']}
    return {'plannedQuestions': len(subset), 'recordedQuestionSlots': len(subset), 'counts': outcome_counts,
            'exactCorrectFraction': outcome_counts['correct'] / len(subset),
            'criticalQuestionDenominator': sum(row['criticalQuestion'] for row in subset),
            'criticalMisreads': sum(row['criticalMisread'] for row in subset)}


modality_totals = [{'modality': modality, **counts([row for row in rows if row['modality'] == modality])}
                   for modality in ['image-only', 'image-plus-reading', 'canonical-text']]
reader_totals = [{'readerId': reader_id, **counts([row for row in rows if row['readerId'] == reader_id])}
                 for reader_id in ['R01', 'R02', 'R03']]
assert all(record['plannedQuestions'] == 26 and record['criticalQuestionDenominator'] == 17 for record in modality_totals + reader_totals)
primary = load(PRIMARY / 'primary/analysis.json')
assert primary['status'] == 'primary_descriptive_analysis_before_adjudication' and primary['adjudication'] == 'not_performed'
assert primary['modalitySummaries'] == modality_totals
assert primary['readerSummaries'] == reader_totals
assert primary['referenceSha256'] == sha((METHOD / 'answer-key-v2.json').read_bytes())
assert primary['submissionFreezeSha256'] == sha((PRIMARY / 'primary/submission-freeze.json').read_bytes())
actual_primary = {(record['readerId'], record['questionId']): record for record in primary['questionRecords']}
assert len(primary['questionRecords']) == len(actual_primary) == 78
for row in rows:
    original = actual_primary[(row['readerId'], row['questionId'])]
    assert {key: original[key] for key in row if key != 'choiceId'} == {key: value for key, value in row.items() if key != 'choiceId'}
family_scores = []
for case in instrument['cases']:
    scores = {}
    for modality in ['image-only', 'image-plus-reading', 'canonical-text']:
        subset = [row for row in rows if row['caseId'] == case['id'] and row['modality'] == modality]
        n_correct = sum(row['outcome'] == 'correct' for row in subset)
        scores[modality] = {'correct': n_correct, 'planned': len(case['questions']), 'fraction': n_correct / len(case['questions']), 'allCorrect': n_correct == len(case['questions'])}
    family_scores.append({'caseId': case['id'], 'scores': scores,
                          'pairedDifferenceImagePlusReadingMinusImage': scores['image-plus-reading']['fraction'] - scores['image-only']['fraction'],
                          'pairedDifferenceCanonicalMinusImage': scores['canonical-text']['fraction'] - scores['image-only']['fraction']})
assert primary['familyScores'] == family_scores
for metadata in primary['readerMetadata']:
    assert metadata['invalidAnswerContainer'] is False
    assert all(not metadata[field] for field in ['invalidAnswerEntries', 'invalidImageViewingEntries', 'extraQuestionIds', 'duplicateQuestionIds'])
per_question = []
for qid in question_map:
    subset = [row for row in rows if row['questionId'] == qid]
    per_question.append({'questionId': qid, 'choices': {row['readerId']: row['choiceId'] for row in subset},
                         'expectedChoice': references[qid]['choiceId'], 'critical': references[qid]['criticalMisreadEndpoint'],
                         'disagreement': len({row['choiceId'] for row in subset}) > 1})

source_review = [
    {'caseId': 'F01', 'questions': 4, 'sourceFacts': 'C/F are genetic parents of both G and H; A/B are genetic parents of C. The two-step A→C→H path is explicit.'},
    {'caseId': 'F02', 'questions': 3, 'sourceFacts': 'Only C/F union U3 has consanguinity present. D/E are genetic parents of F; C/F are genetic parents of G.'},
    {'caseId': 'F03', 'questions': 3, 'sourceFacts': 'M1 C/D is monozygotic, M2 E/F dizygotic, and M3 H/I unknown. These are separate supplied groups.'},
    {'caseId': 'F04', 'questions': 3, 'sourceFacts': 'A/B→C is genetic; E/F→C adoptive; C has adopted-in status. I→H is social and H has no adopted-in observation.'},
    {'caseId': 'F05', 'questions': 4, 'sourceFacts': 'F→G explicitly has donor true. C→E and H→G are gestational carrier assertions; I→A→E is an explicit genetic ancestry path.'},
    {'caseId': 'F06', 'questions': 3, 'sourceFacts': 'D spontaneous-loss, E termination and F stillbirth are explicit. U1 A/B alone has divorced termination.'},
    {'caseId': 'F07', 'questions': 3, 'sourceFacts': 'F/K is present; C/K carrierStatus is carrier independently of absent finding status. SYNTH_VARIANT2 is a literal artificial molecular annotation with no computed interpretation.'},
    {'caseId': 'F08', 'questions': 3, 'sourceFacts': 'C→H is reported without a hypothesis. F→H and G→H are uncertain in separate SC1/SC2 hypotheses. C/G partnership does not promote either assertion.'},
]
visuals = [
    {'caseId': 'F03', 'observation': 'The C/D branch has the monozygosity joining bar; E/F uses a separate branch; H/I has the supplied question mark. The image observation statements are supported.'},
    {'caseId': 'F06', 'observation': 'The rendered labels identify D spontaneous-loss, E termination, F stillbirth and U1 divorced (2022), consistent with the reported choices.'},
    {'caseId': 'F07', 'observation': 'The visible labels distinguish F K present, C K absent with carrier carrier, and the artificial SYNTH_VARIANT2 annotation. No computed clinical interpretation appears.'},
]
for visual in visuals:
    visual['path'] = str(ASSETS / 'graphical' / (visual['caseId'] + '.png'))
    visual['sha256'] = sha(Path(visual['path']).read_bytes())
    visual['method'] = 'Actual tools.view_image call during this unblinded post-submission review'

report = {
    'schemaVersion': 1,
    'reviewedAtUtc': datetime.now(timezone.utc).isoformat(),
    'reviewer': 'standards_interop, unblinded independent agent peer reviewer; not a study reader',
    'reviewScope': 'Frozen originals, allocation, source/key correspondence, primary scoring, provenance and bounded post-submission adjudication. No production, answer, key or primary-result edits.',
    'productionRevision': PRODUCTION_COMMIT,
    'primaryOutputRevision': PRIMARY_COMMIT,
    'inputReceipts': [entry(EXECUTION / 'submissions-freeze.json'), entry(EXECUTION / 'admission.json'), entry(asset_freeze_path), entry(PRIMARY / 'primary-freeze.json'), entry(PRIMARY / 'primary/analysis.json'), entry(PRIMARY / 'execution/receipt.json')],
    'methodInputs': [entry(METHOD / name) for name in ['protocol-v2.md', 'instrument-v2.json', 'answer-key-v2.json', 'allocation-v2.json', 'analyse.py', 'reader-prompt.md']],
    'integrityChecks': {'primaryManifestEntriesVerifiedAgainstBytesAndCommit': len(primary_freeze['files']), 'assetFreezeEntriesVerified': len(asset_freeze['assets']),
                        'methodFreezeEntriesVerified': len(asset_freeze['methodFiles']), 'originalResponsesAndDispatchCopiesUnchanged': True,
                        'admissionAndFreezeChronologyConsistent': True, 'scorerBytesMatchProspectiveFreeze': True,
                        'allQuestionKeysHaveUniqueValidChoicesAndMatchingLiteralMeanings': True},
    'originalResponseHashes': original_hashes,
    'readerManifestHashes': reader_assets,
    'plannedQuestionSlots': 78,
    'criticalQuestionSlots': 51,
    'distinctQuestions': 26,
    'distinctCriticalQuestions': 17,
    'caseCount': 8,
    'readerChecks': reader_checks,
    'modalitySummaries': modality_totals,
    'readerSummaries': reader_totals,
    'familyScores': family_scores,
    'questionLevelReview': per_question,
    'independentRecountMatchesPrimary': True,
    'sourceKeyReview': source_review,
    'adjudication': {'performedAfterPrimaryFreeze': True, 'responseDisagreements': sum(x['disagreement'] for x in per_question),
                     'incorrectSlots': sum(row['outcome'] == 'incorrect' for row in rows),
                     'materialInstrumentFindings': [], 'keyOrResponseChanges': [], 'denominatorChanges': [],
                     'disputedImageCases': [], 'actualImageSpotChecks': visuals,
                     'sensitivityAnalysis': 'No instrument-defect reclassification is warranted; original primary denominators and results remain unchanged.'},
    'imageActivityEvidence': {'assignedImageCaseExposures': sum(x['assignedImageCases'] for x in reader_checks),
                              'selfReportMatchesSessionFinalAndAllocation': True,
                              'independentRawToolCallExportAvailable': False,
                              'coordinatorLimitationVerbatim': submission_freeze['activityEvidenceLimit'],
                              'interpretation': 'Primary image scores use the admitted reader/session attestations. This review does not independently export or verify actual image-tool call IDs.'},
    'limitations': [
        'Three fresh sessions of the same reported model family are correlated machine observations, not independent models or humans.',
        'Observed perfect performance is confined to eight authored families and 26 fixed multiple-choice questions per representation. It does not estimate an error rate in real pedigrees.',
        'The graphical condition retains ordinary textual annotations and a detailed legend; image correctness therefore does not isolate recognition of graphical symbols or edge tracing.',
        'All modality and within-family comparisons have a ceiling result here. Equal observed scores do not establish statistical equivalence or noninferiority.',
        'Model revisions, provider identity and sampling/reasoning settings were not reported beyond the exposed model name; unavailable values remain unavailable.',
        'No human usability, accessibility certification, clinical-validation or owner clinical-assessment result is implied.',
        'The reviewer is unblinded and has no additional participant observation; review image checks are adjudication evidence only.'
    ],
    'conclusion': 'No material scoring, source-key or allocation discrepancy found. Preserve primary 78/78 correct and 0/51 critical misreads as descriptive correlated-agent results with the stated image-activity trace limitation.'
}
json_path = OUTPUT / 'E5-independent-results-review.json'
json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
print(json.dumps({'review': str(json_path), 'sha256': sha(json_path.read_bytes()), 'plannedSlots': len(rows), 'criticalSlots': sum(row['criticalQuestion'] for row in rows), 'counts': counts(rows)['counts'], 'matchesPrimary': True, 'materialFindings': 0, 'assetEntries': len(asset_freeze['assets']), 'primaryEntries': len(primary_freeze['files'])}, indent=2))
