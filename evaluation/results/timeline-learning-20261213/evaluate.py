"""Retain every fixed case/arm, including setup, call and capture failures."""
from __future__ import annotations
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.evidence_core import fingerprint
from tools.timeline_comparison import compare_timeline_attempts
from tools.timeline_execution import _rules
from tools.timeline_learning import learning_inputs, timeline_learning_attempts

HERE = Path(__file__).resolve().parent
FIXTURE = ROOT / 'tests/fixtures/timeline-learning'


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((FIXTURE / 'manifest.json').read_text())
    frozen = (FIXTURE / 'manifest.fingerprint').read_text().strip()
    inputs = learning_inputs(manifest, expected_fingerprint=frozen)
    views = inputs['test_views']
    attempts, traces, method_receipts = [], [], {}
    for view in views:
        attempts.append({'arm_id': 'abstain-control', 'case_id': view['case_id'], 'view_fingerprint': view['view_fingerprint'], 'harness_fingerprint': view['harness_fingerprint'], 'status': 'abstained', 'predictions': []})
        produced, trace = _rules(view)
        produced['arm_id'] = 'linkage-rules'
        trace['arm_id'] = 'linkage-rules'
        attempts.append(produced)
        traces.append(trace)
    for worker, arm in (('classical', 'tfidf-logistic'), ('gliner', 'gliner25-small')):
        folder = args.work / 'outputs' / worker
        process_path = args.work / 'runs/timeline-learning-pilot-20261213' / (worker + '.result.json')
        process = json.loads(process_path.read_text()) if process_path.exists() else None
        summary_path = folder / 'summary.json'
        summary = json.loads(summary_path.read_text()) if summary_path.exists() else None
        identity_path = folder / 'model.json'
        identity = json.loads(identity_path.read_text()) if identity_path.exists() else None
        if identity is not None:
            recorded = identity['model_fingerprint']
            if fingerprint({key: value for key, value in identity.items() if key != 'model_fingerprint'}) != recorded:
                raise ValueError('exported model identity mismatch')
            if worker == 'classical' and identity['training_fingerprint'] != inputs['training_fingerprint']:
                raise ValueError('classical training identity mismatch')
        else:
            recorded = fingerprint({'arm': arm, 'model_identity_not_produced': True})
        scores, failures, ledger = [], [], []
        for view in views:
            path = folder / (view['case_id'] + '.json')
            case = json.loads(path.read_text()) if path.exists() else None
            if case is None:
                capture = process.get('capture') if isinstance(process, dict) else None
                error = capture.get('error') if isinstance(capture, dict) else None
                state = 'timeout' if error and 'deadline' in error else 'failed'
                failures.append({'case_id': view['case_id'], 'status': state})
                ledger.append({'case_id': view['case_id'], 'status': state, 'reason': 'no_worker_case_receipt', 'capture_error': error})
            elif case['status'] != 'completed':
                failures.append({'case_id': view['case_id'], 'status': 'failed'})
                ledger.append({'case_id': view['case_id'], 'status': 'failed', 'error': case.get('error')})
            elif identity is None or case['model_fingerprint'] != recorded or case['view_fingerprint'] != view['view_fingerprint'] or case['case_id'] != view['case_id']:
                failures.append({'case_id': view['case_id'], 'status': 'invalid'})
                ledger.append({'case_id': view['case_id'], 'status': 'invalid', 'reason': 'worker_identity_mismatch'})
            else:
                # Reuse the core validator on this case before collecting it;
                # one invalid worker record must not erase other attempts.
                selected = deepcopy(manifest)
                selected['cases'] = [row for row in selected['cases'] if row['partition'] == 'train' or row['case_id'] == view['case_id']]
                try:
                    timeline_learning_attempts(selected, case['scores'], expected_fingerprint=fingerprint(selected), arm_id=arm, model_fingerprint=recorded, training_fingerprint=inputs['training_fingerprint'])
                except (ValueError, TypeError, KeyError) as exc:
                    failures.append({'case_id': view['case_id'], 'status': 'invalid'})
                    ledger.append({'case_id': view['case_id'], 'status': 'invalid', 'reason': 'worker_candidate_ledger_rejected', 'error': str(exc)})
                else:
                    scores.extend(case['scores'])
                    ledger.append({'case_id': view['case_id'], 'status': 'completed', 'worker_case_sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'prediction_seconds': case['prediction_seconds'], 'process_peak_rss_bytes': case['process_peak_rss_bytes']})
        receipt = timeline_learning_attempts(manifest, scores, expected_fingerprint=frozen, arm_id=arm, model_fingerprint=recorded, training_fingerprint=inputs['training_fingerprint'], failures=failures)
        attempts.extend(receipt['attempt_ledger'])
        method_receipts[arm] = {'worker_summary': summary, 'worker_process_result_sha256': hashlib.sha256(process_path.read_bytes()).hexdigest() if process_path.exists() else None, 'worker_cases': ledger, 'model_identity': identity, 'supplied_score_conversion': receipt}
    comparison = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    result = {'schema_version': 'timeline-learning-pilot-result-1.0', 'manifest_fingerprint': frozen, 'training_fingerprint': inputs['training_fingerprint'], 'actual_case_arm_attempts': len(attempts), 'expected_case_arm_attempts': 48, 'attempt_ledger': attempts, 'rule_execution_traces': traces, 'methods': method_receipts, 'comparison': comparison, 'limitations': ['Visible development on authored wording; supplied source-clock witnesses, not event discovery.', 'Train/test wording overlaps and fixed09/10/11role clock values can confound pretrained results; classical features mask clock values.', 'Negated/planned timestamps are attributes of assertions, not proof events occurred.', 'Single trial; no calibration, clinical generalisation, frontier comparison, target laptop or hosted Actions performance qualification.', 'Core score-admission checks do not authenticate fitting; actual optional worker executions and exported artifacts are retained separately.']}
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    print(json.dumps({'attempts': len(attempts), 'comparison': comparison}, indent=2))


if __name__ == '__main__':
    main()
