"""Fixed local learning pilot; reads train labels and reference-free test views.

Run only through the separately frozen exclusive document_run plan. Raw case
outputs are written once, incrementally, so partial runs remain inspectable.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import resource
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'evaluation/results/granite-docling-500m-20261202'))
from experiment import deny_new_network_sockets
from tools.evidence_core import fingerprint

ROLES = ('event_time', 'recording_time', 'availability_time', 'none')
ENTITY_SCHEMA = {
    'event_time': 'Exact timestamp attached to the described event assertion, including affirmed, negated or planned events. This does not establish that an event happened. Exclude recording, access, export and unrelated example times. Do not choose between conflicting event times.',
    'recording_time': 'Exact timestamp when the author recorded or documented the described event in the note.',
    'availability_time': 'Exact timestamp when the note became available to its specified recipient. Exclude the event time and note creation time. If different recipients have different times and none is selected, return no time.',
}


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            result.update(chunk)
    return result.hexdigest()


def write(path: Path, value: object) -> None:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2) + '\n'
    if len(raw.encode()) > 1_048_576:
        raise ValueError('bounded worker output exceeded')
    with path.open('x', encoding='utf-8') as stream:
        stream.write(raw)


def fit_classical(training: dict) -> tuple[object, object, dict]:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    # Semantic sorting prevents opaque IDs changing optimisation row order.
    rows = sorted(training['training'], key=lambda row: (row['feature_text'], row['role']))
    vectorizer = TfidfVectorizer(ngram_range=(1, 2))
    matrix = vectorizer.fit_transform([row['feature_text'] for row in rows])
    estimator = LogisticRegression(C=1.0, class_weight='balanced', max_iter=1000, random_state=0)
    estimator.fit(matrix, [row['role'] for row in rows])
    if set(estimator.classes_) != set(ROLES) or max(estimator.n_iter_) >= 1000:
        raise ValueError('class coverage or convergence failed')
    model = {'kind': 'tfidf-logistic-clock-role-1.0', 'training_fingerprint': training['training_fingerprint'], 'training_rows': len(rows), 'feature_policy': training['feature_policy'], 'hyperparameters': {'ngram_range': [1, 2], 'C': 1.0, 'class_weight': 'balanced', 'max_iter': 1000, 'random_state': 0}, 'vocabulary': {key: int(value) for key, value in vectorizer.vocabulary_.items()}, 'idf': vectorizer.idf_.tolist(), 'classes': estimator.classes_.tolist(), 'coef': estimator.coef_.tolist(), 'intercept': estimator.intercept_.tolist(), 'iterations': estimator.n_iter_.tolist(), 'runtime': {name: importlib.metadata.version(name) for name in ('scikit-learn', 'numpy', 'scipy', 'joblib', 'threadpoolctl')}}
    model['model_fingerprint'] = fingerprint(model)
    return vectorizer, estimator, model


def load_gliner(model_path: Path, acquisition_path: Path) -> tuple[object, dict]:
    acquisition = json.loads(acquisition_path.read_text())
    if acquisition['revision'] != 'b5d42bf7dc7d01c40304ae4ed43c2f13c325a75b':
        raise ValueError('model revision changed')
    for entry in acquisition['artifacts']:
        path = model_path / entry['filename']
        if path.stat().st_size != entry['bytes'] or digest(path) != entry['sha256']:
            raise ValueError('model artifact changed')
    import torch
    from gliner2 import AutoExtractor
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    torch.manual_seed(0)
    if torch.__version__ != '2.14.1+cpu' or torch.version.cuda is not None:
        raise ValueError('CPU torch identity changed')
    model = AutoExtractor.from_pretrained(str(model_path), local_files_only=True, map_location='cpu', quantize=False, compile=False, attention_backend='standard').eval()
    if type(model).__name__ != 'BoundaryExtractor' or model.config.architecture != 'boundary':
        raise ValueError('wrong extraction architecture')
    if any(parameter.device.type != 'cpu' or parameter.dtype != torch.float32 for parameter in model.parameters()):
        raise ValueError('device or dtype changed')
    identity = {'kind': 'gliner25-small-untuned-clock-extraction-1.0', 'repo_id': acquisition['repo_id'], 'revision': acquisition['revision'], 'artifacts': [{key: row[key] for key in ('filename', 'sha256', 'bytes')} for row in acquisition['artifacts']], 'parameter_count': sum(value.numel() for value in model.parameters()), 'entity_schema': ENTITY_SCHEMA, 'threshold': 0.5, 'overlap_policy': 'flat', 'max_len': 4096, 'device': 'cpu', 'dtype': 'float32', 'quantisation': 'none', 'training_performed': False, 'runtime': {name: importlib.metadata.version(name) for name in ('gliner2', 'transformers', 'torch', 'tokenizers', 'safetensors')}}
    identity['model_fingerprint'] = fingerprint(identity)
    return model, identity


def classical_scores(view: dict, vectorizer: object, estimator: object) -> tuple[list, dict]:
    candidates = view['candidates']
    if not candidates:
        return [], {'candidate_count': 0}
    scores = estimator.decision_function(vectorizer.transform([row['feature_text'] for row in candidates]))
    return [{'case_id': view['case_id'], 'candidate_id': candidate['candidate_id'], 'scores': dict(zip(estimator.classes_.tolist(), [float(x) for x in row], strict=True))} for candidate, row in zip(candidates, scores, strict=True)], {'candidate_count': len(candidates)}


def gliner_scores(view: dict, model: object) -> tuple[list, dict]:
    import torch
    sources = view['source_case']['sources']
    if len(sources) != 1:
        raise ValueError('pilot requires one source')
    text = sources[0]['content']
    if len(text.encode()) > 2048:
        raise ValueError('pilot source budget exceeded')
    with torch.inference_mode():
        raw = model.extract_entities(text, ENTITY_SCHEMA, threshold=0.5, include_confidence=True, include_spans=True, max_len=4096, overlap_policy='flat')
    if type(raw) is not dict or set(raw) != {'entities'} or set(raw['entities']) != set(ENTITY_SCHEMA):
        raise ValueError('unexpected extractor schema')
    # Only exact supplied witnesses are eligible for this candidate-conditioned score.
    witnesses = {row['id']: row for row in view['source_case']['evidence']}
    candidate_spans = {}
    output = []
    for candidate in view['candidates']:
        witness = witnesses[candidate['evidence_ids'][0]]
        candidate_spans[(witness['start_byte'], witness['end_byte'], witness['text'])] = candidate['candidate_id']
        output.append({'case_id': view['case_id'], 'candidate_id': candidate['candidate_id'], 'scores': {role: (1.0 if role == 'none' else 0.0) for role in ROLES}})
    lookup = {row['candidate_id']: row['scores'] for row in output}
    unmatched = []
    seen = set()
    for role, entities in raw['entities'].items():
        if type(entities) is not list or len(entities) > 64:
            raise ValueError('entity budget exceeded')
        for entity in entities:
            start, end = entity['start'], entity['end']
            score = entity['confidence']
            if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text) or text[start:end] != entity['text'] or type(score) not in (int, float) or not math.isfinite(score) or not 0.5 <= score <= 1:
                raise ValueError('invalid exact extractor span or score')
            key = (len(text[:start].encode()), len(text[:end].encode()), entity['text'])
            if (role, key) in seen:
                raise ValueError('duplicate extractor entity')
            seen.add((role, key))
            candidate_id = candidate_spans.get(key)
            if candidate_id is None:
                unmatched.append({'role': role, 'start_byte': key[0], 'end_byte': key[1], 'text': key[2], 'reason': 'not_an_exact_supplied_clock_witness'})
            else:
                lookup[candidate_id]['none'] = 0.0
                lookup[candidate_id][role] = float(score)
    return output, {'raw': raw, 'unmatched_entities': unmatched, 'mapping': 'exact original character spans converted to UTF-8 byte spans; no boundary or clock repair'}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('arm', choices=('classical', 'gliner'))
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--training', type=Path, required=True)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--acquisition', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False, parents=True)
    began = time.perf_counter()
    summary = {'schema_version': 'timeline-local-worker-1.0', 'arm': args.arm, 'status': 'started', 'test_labels_read': False, 'python': platform.python_version(), 'system': platform.system(), 'machine': platform.machine(), 'inputs_sha256': digest(args.inputs), 'case_count': 0}
    write(args.output / 'started.json', summary)
    failed = False
    try:
        summary['network'] = deny_new_network_sockets()
        views = json.loads(args.inputs.read_text())['test_views']
        summary['case_count'] = len(views)
        tick = time.perf_counter()
        if args.arm == 'classical':
            vectorizer, estimator, identity = fit_classical(json.loads(args.training.read_text()))
        else:
            model, identity = load_gliner(args.model, args.acquisition)
        summary['load_or_fit_seconds'] = time.perf_counter() - tick
        summary['model_fingerprint'] = identity['model_fingerprint']
        write(args.output / 'model.json', identity)
        case_statuses = []
        for view in views:
            tick = time.perf_counter()
            result = {'case_id': view['case_id'], 'status': 'started', 'model_fingerprint': identity['model_fingerprint'], 'view_fingerprint': view['view_fingerprint']}
            try:
                scores, details = classical_scores(view, vectorizer, estimator) if args.arm == 'classical' else gliner_scores(view, model)
                result.update(status='completed', scores=scores, details=details)
            except Exception as exc:
                result.update(status='failed', exception=type(exc).__name__, error=str(exc), traceback=traceback.format_exc())
                failed = True
            result['prediction_seconds'] = time.perf_counter() - tick
            result['process_peak_rss_bytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
            write(args.output / (view['case_id'] + '.json'), result)
            case_statuses.append({'case_id': view['case_id'], 'status': result['status']})
        summary.update(status='completed_with_failures' if failed else 'completed', cases=case_statuses)
    except Exception as exc:
        failed = True
        summary.update(status='failed', exception=type(exc).__name__, error=str(exc), traceback=traceback.format_exc())
    summary['elapsed_seconds'] = time.perf_counter() - began
    summary['process_peak_rss_bytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    write(args.output / 'summary.json', summary)
    print(json.dumps({'arm': args.arm, 'status': summary['status'], 'case_count': summary['case_count'], 'seconds': summary['elapsed_seconds']}))
    if failed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
