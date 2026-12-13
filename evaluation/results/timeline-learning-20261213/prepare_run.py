"""Export train-only/reference-free inputs and freeze exact worker artifacts."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.evidence_core import fingerprint
from tools.timeline_learning import learning_inputs

HERE = Path(__file__).resolve().parent
FIXTURE = ROOT / 'tests/fixtures/timeline-learning'


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            value.update(chunk)
    return value.hexdigest()


def write(path: Path, value: object) -> None:
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write('\n')


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve()
    manifest = json.loads((FIXTURE / 'manifest.json').read_text())
    frozen = (FIXTURE / 'manifest.fingerprint').read_text().strip()
    inputs = learning_inputs(manifest, expected_fingerprint=frozen)
    (HERE / 'inputs').mkdir(exist_ok=False)
    write(HERE / 'inputs/training.json', {key: inputs[key] for key in ('training', 'training_fingerprint', 'feature_policy')})
    write(HERE / 'inputs/test-views.json', {'test_views': inputs['test_views'], 'inputs_fingerprint': inputs['inputs_fingerprint'], 'training_fingerprint': inputs['training_fingerprint']})
    write(HERE / 'inputs/identity.json', {key: value for key, value in inputs.items() if key not in ('training', 'test_views')})
    (HERE / 'setup').mkdir(exist_ok=False)
    for name in ('model-acquisition.json', 'gliner-model-api.json', 'runtime-inventory.json', 'resolve.log', 'install.log'):
        shutil.copyfile(work / name, HERE / 'setup' / name)
    site = work / 'venv/lib/python3.12/site-packages'
    reviewed = ['gliner2/auto.py', 'gliner2/models/base.py', 'gliner2/models/loading.py', 'gliner2/models/boundary/model.py', 'gliner2/inference/runtime.py']
    write(HERE / 'setup/loader-review.json', {'review_scope': 'Exact AutoExtractor boundary dispatch, pinned local config/tokenizer/safetensors loading, no custom model repository code, half-open character spans; source review is not full upstream security qualification.', 'files': [{'path': name, 'sha256': digest(site / name)} for name in reviewed], 'primary_model_card': 'https://huggingface.co/fastino/gliner2.5-small-v1/blob/b5d42bf7dc7d01c40304ae4ed43c2f13c325a75b/README.md', 'runtime': 'gliner2 2.2.0; Transformers 5.23.0; CPU torch 2.14.1+cpu', 'network': 'worker invokes previously reviewed kernel-seccomp deny for socket/socketpair/connect; local_files_only and telemetry flags also set'})
    python = (work / 'venv/bin/python').resolve()
    acquisition = json.loads((work / 'model-acquisition.json').read_text())
    paths = [python, HERE / 'worker.py', HERE / 'prepare_run.py', HERE / 'requirements.lock', HERE / 'inputs/training.json', HERE / 'inputs/test-views.json', HERE / 'setup/runtime-inventory.json', HERE / 'setup/loader-review.json', work / 'model-acquisition.json', ROOT / 'evaluation/results/granite-docling-500m-20261202/experiment.py', FIXTURE / 'manifest.json', FIXTURE / 'manifest.fingerprint']
    paths += [work / 'model' / row['filename'] for row in acquisition['artifacts']]
    paths += [site / name for name in reviewed]
    paths += [ROOT / 'tools' / name for name in ('timeline_learning.py', 'timeline_comparison.py', 'timeline_execution.py', 'timeline_linkage.py', 'faw07_d0_demo.py', 'faw09_d2_clock.py', 'faw09_d2_timeline.py', 'evidence_core.py', 'json_shapes.py', 'document_run.py')]
    paths = list(dict.fromkeys(path.resolve() for path in paths))
    artifacts = [{'id': f'artifact-{i:02d}', 'path': str(path), 'bytes': path.stat().st_size, 'sha256': digest(path)} for i, path in enumerate(paths)]
    for directory in ('tmp', 'outputs', 'hf-empty', 'torch-empty'):
        (work / directory).mkdir(exist_ok=True)
    environment = {'PATH': '/usr/local/bin:/usr/bin:/bin', 'PYTHONPATH': str(site), 'PYTHONNOUSERSITE': '1', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'HF_HUB_DISABLE_TELEMETRY': '1', 'DO_NOT_TRACK': '1', 'TOKENIZERS_PARALLELISM': 'false', 'OMP_NUM_THREADS': '4', 'MKL_NUM_THREADS': '4', 'OPENBLAS_NUM_THREADS': '4', 'PYTHONHASHSEED': '0', 'HF_HOME': str(work / 'hf-empty'), 'TORCH_HOME': str(work / 'torch-empty'), 'TMPDIR': str(work / 'tmp')}
    attempts = [{'id': arm, 'argv': [str(python), str(HERE / 'worker.py'), arm, '--inputs', str(HERE / 'inputs/test-views.json'), '--training', str(HERE / 'inputs/training.json'), '--model', str(work / 'model'), '--acquisition', str(work / 'model-acquisition.json'), '--output', str(work / 'outputs' / arm)], 'environment': environment, 'timeout_seconds': 120, 'output_limit_bytes': 262144} for arm in ('classical', 'gliner')]
    plan = {'schema_version': 'document-run-plan-1.0', 'privacy_mode': 'generated-synthetic-only', 'run_id': 'timeline-learning-pilot-20261213', 'artifacts': artifacts, 'attempts': attempts}
    write(HERE / 'run-plan.json', plan)
    with (HERE / 'run-plan.fingerprint').open('x') as stream:
        stream.write(fingerprint(plan) + '\n')
    write(HERE / 'protocol.json', {'schema_version': 'timeline-learning-pilot-protocol-1.0', 'manifest_fingerprint': frozen, 'run_plan_fingerprint': fingerprint(plan), 'training_fingerprint': inputs['training_fingerprint'], 'feature_policy': inputs['feature_policy'], 'pretrained_role': 'Untuned boundary entity extraction restricted to exact supplied clock witnesses after character-to-byte conversion', 'candidate_mapping': 'Unmatched model entities retained but not repaired; raw span/score inconsistencies are failed cases; duplicate outputs reject', 'attempts': {'worker_processes': 2, 'scored_cases_per_arm': 12, 'arms_including_rules_and_abstention': 4, 'eligible_case_arm_attempts': 48}, 'selection': 'strict unique positive role winner; multiple candidates assigned same role abstain', 'no_tuning_after_scores': True, 'trial_count': 1, 'resource_limits': {'worker_timeout_seconds': 120, 'threads': 4, 'hard_memory_enforced': False}, 'claims': {'clinical_qualification': False, 'independent_family_generalisation': False, 'frontier_comparison': False, 'target_laptop_or_actions': False}})
    print(json.dumps({'run_plan_fingerprint': fingerprint(plan), 'artifacts': len(artifacts), 'training_candidates': len(inputs['training']), 'test_candidates': sum(len(view['candidates']) for view in inputs['test_views'])}))


if __name__ == '__main__':
    main()
