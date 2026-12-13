"""Acquire allowlisted public files at the frozen GLiNER revision, without code."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.request

REPOSITORY = 'fastino/gliner2.5-small-v1'
REVISION = 'b5d42bf7dc7d01c40304ae4ed43c2f13c325a75b'
FILES = ('README.md', 'config.json', 'encoder_config/config.json', 'model.safetensors', 'tokenizer.json', 'tokenizer_config.json')
EXPECTED_MODEL_SHA256 = '4ee982787ace270d4bf15dbcb28ced38e0aa201372347114ceedd6336055de2b'

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False, parents=True)
    observations = []
    began = time.perf_counter()
    for name in FILES:
        url = f'https://huggingface.co/{REPOSITORY}/resolve/{REVISION}/{name}'
        path = args.output / name
        path.parent.mkdir(exist_ok=True, parents=True)
        digest = hashlib.sha256()
        size = 0
        started = time.perf_counter()
        with urllib.request.urlopen(url, timeout=60) as source, path.open('xb') as target:
            while chunk := source.read(1024 * 1024):
                size += len(chunk)
                if size > 310_000_000:
                    raise ValueError('artifact exceeded fixed budget')
                target.write(chunk)
                digest.update(chunk)
        actual = digest.hexdigest()
        if name == 'model.safetensors' and (actual != EXPECTED_MODEL_SHA256 or size != 295_567_700):
            raise ValueError('model payload mismatch')
        observations.append({'filename': name, 'url': url, 'bytes': size, 'sha256': actual, 'download_seconds': time.perf_counter() - started})
    receipt = {'schema_version': 'timeline-model-acquisition-1.0', 'repo_id': REPOSITORY, 'revision': REVISION, 'retrieved_at_utc': datetime.now(timezone.utc).isoformat(), 'artifacts': observations, 'total_seconds': time.perf_counter() - began, 'model_run': False, 'weights_distribution': 'local-only public download; no model weights committed'}
    with (args.output.parent / 'model-acquisition.json').open('x') as stream:
        json.dump(receipt, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'downloaded': len(observations), 'total_bytes': sum(x['bytes'] for x in observations), 'seconds': receipt['total_seconds']}))

if __name__ == '__main__':
    main()
