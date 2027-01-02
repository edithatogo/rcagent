"""Copy only frozen scoring inputs to the authorised sidecar. No reader execution."""
import json
from audit_support import E, F, OUT, Evidence, digest, now, save

ev = Evidence()
method = OUT / 'new-verification/e5-frozen-method'
inputs = OUT / 'new-verification/e5-frozen-inputs'
method.mkdir(exist_ok=False)
inputs.mkdir(exist_ok=False)
copied = []
for name in ['analyse.py', 'instrument-v2.json', 'allocation-v2.json', 'answer-key-v2.json']:
    rel = E + '/e5/' + name
    data = ev.read('R', rel)
    if name == 'analyse.py':
        assert data == ev.read('R', F + '/execution/analyse-executed.py')
    p = method / name
    p.write_bytes(data)
    assert p.read_bytes() == data
    copied.append({'source_path': rel, 'copy': str(p.relative_to(OUT)),
                   'bytes': len(data), 'sha256': digest(data)})
freeze = ev.load('R', F + '/original/submissions-freeze.json')
metadata = []
for rec in freeze['files']:
    name = rec['path']
    assert name in ['R01.json', 'R02.json', 'R03.json']
    rel = F + '/original/' + name
    data = ev.read('R', rel)
    assert len(data) == rec['bytes'] and digest(data) == rec['sha256']
    p = inputs / name
    p.write_bytes(data)
    assert p.read_bytes() == data
    copied.append({'source_path': rel, 'copy': str(p.relative_to(OUT)),
                   'bytes': len(data), 'sha256': digest(data)})
    response = json.loads(data)
    metadata.append({'file': name, 'keys': list(response), 'readerId': response['readerId'],
                     'answer_count': len(response['answers']), 'first_answer': response['answers'][0],
                     'imageViewing': response.get('imageViewing'), 'model': response.get('model')})
report = {'prepared_at_utc': now(), 'scope': 'Unchanged deterministic scorer and three existing frozen responses only; no readers, models, rendering or comparator execution.',
          'copied': copied, 'pinned_evidence_reads': list(ev.reads.values())}
save('e5-replay-inputs.json', report)
save('e5-prepare-git-commands.json', ev.commands)
print(json.dumps({'copied': copied, 'response_structure': metadata}, indent=2))
