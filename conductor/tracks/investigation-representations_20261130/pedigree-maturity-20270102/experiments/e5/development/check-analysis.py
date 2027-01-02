"""Synthetic scorer fixtures only; no image viewing or reader observation."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser()
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=False)
source = Path(__file__).resolve().parents[1] / 'analyse.py'
instrument = json.loads((source.parent / 'instrument-v2.json').read_text())
qids = [q['id'] for case in instrument['cases'] for q in case['questions']]
responses = []
for index in range(3):
    answers = [{'questionId': qid, 'choiceId': 'abstain'} for qid in qids]
    if index == 0:
        answers[0]['choiceId'] = {'invalid': 'not a choice string'}
        answers.append(None)
    elif index == 1:
        answers = {'invalid': 'answers must be an array'}
    else:
        answers.append(dict(answers[0]))
    data = {'readerId': 'R0' + str(index + 1), 'instrumentId': instrument['instrumentId'], 'model': {'name': 'Artificial scorer fixture, no agent'}, 'developmentSyntheticStub': True, 'imageViewing': [{'caseId': case['id'], 'actuallyViewed': True, 'developmentStubNotObservation': True} for case in instrument['cases']], 'answers': answers}
    path = args.output / ('fixture-' + str(index + 1) + '.json')
    path.write_text(json.dumps(data) + '\n')
    responses.append(str(path.resolve()))
command = [sys.executable, str(source), '--responses', *responses, '--output', str((args.output / 'analysis').resolve())]
result = subprocess.run(command, capture_output=True, timeout=30)
(args.output / 'stdout.txt').write_bytes(result.stdout)
(args.output / 'stderr.txt').write_bytes(result.stderr)
receipt = {'scope': 'Development scorer check only. Artificial choices and viewing flags are not model observations.', 'sourceSha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'command': command, 'exitCode': result.returncode, 'completedAt': datetime.now(timezone.utc).isoformat()}
try:
    assert result.returncode == 0, 'Malformed answer handling must finish with explicit classifications'
    report = json.loads((args.output / 'analysis/analysis.json').read_text())
    readers = {r['readerId']: r for r in report['readerSummaries']}
    metadata = {r['readerId']: r for r in report['readerMetadata']}
    assert readers['R01']['counts']['invalid'] == 1
    assert readers['R01']['counts']['abstained'] == 25
    assert len(metadata['R01']['invalidAnswerEntries']) == 1
    assert readers['R02']['counts']['missing'] == 26
    assert metadata['R02']['invalidAnswerContainer'] is True
    assert readers['R03']['counts']['invalid'] == 1
    assert readers['R03']['counts']['abstained'] == 25
    assert all(r['recordedQuestionSlots'] == 26 for r in readers.values())
    assert all(m['recordedQuestionSlots'] == 26 for m in report['modalitySummaries'])
    assert len(report['questionRecords']) == 78
    assert (args.output / 'analysis/submission-freeze.json').exists()
    receipt['status'] = 'passed'
    receipt['checks'] = 12
except Exception as error:
    receipt['status'] = 'failed'
    receipt['errorType'] = type(error).__name__
    receipt['error'] = str(error)
(args.output / 'regression-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt))
raise SystemExit(0 if receipt['status'] == 'passed' else 1)
