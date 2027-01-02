"""Close the bounded review with source-state and retained-log checks."""
import gzip
import json
from pathlib import Path
from audit_support import OUT, PINS, Evidence, digest, now, save

ev = Evidence()
snapshots = {k: ev.snapshot(k) for k in PINS}
initial = json.loads((OUT / 'new-verification/hash-summary.json').read_text())['snapshots_after']
source_checks = [{'repo':k,'unchanged':snapshots[k] == initial[k],
                  'head_is_pin':snapshots[k]['head'] == PINS[k],
                  'clean':snapshots[k]['status_porcelain'] == ''} for k in PINS]
d = json.loads((OUT / 'new-verification/current-manuscript-review.json').read_text())
document_checks = []
for record in d['documents']:
    b = (Path(d['root']) / record['path']).read_bytes()
    document_checks.append({'path':record['path'],'reviewed_sha256':record['sha256'],
                            'current_sha256':digest(b),'unchanged':digest(b) == record['sha256']})
ledger = [json.loads(line) for line in (OUT / 'new-verification/commands.jsonl').read_text().splitlines()]
log_checks = []
for record in ledger:
    for stream in ['stdin','stdout','stderr']:
        if stream + '_path' not in record:
            continue
        raw = gzip.decompress((OUT / record[stream + '_path']).read_bytes())
        log_checks.append({'label':record['label'],'stream':stream,'path':record[stream + '_path'],
                           'bytes_uncompressed':len(raw),'sha256':digest(raw),
                           'passed':digest(raw) == record[stream + '_sha256']})
size = sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())
result = {'completed_at_utc':now(), 'source_snapshots':snapshots,'source_checks':source_checks,
          'reviewed_document_checks':document_checks,'ledger_entries_checked':len(ledger),
          'recorded_nonzero_commands':sum(r['exit_code'] != 0 for r in ledger),
          'raw_streams_checked':len(log_checks),'raw_stream_hash_failures':sum(not r['passed'] for r in log_checks),
          'raw_stream_checks':log_checks, 'sidecar_bytes_before_packaging':size,'sidecar_under_50MB':size < 50_000_000,
          'qualification':'This closing command and final packaging occur after the checked ledger snapshot. Their own outputs are separately retained. Source state is not inferred from report success.'}
save('final-validation.json',result)
save('final-snapshot-git-commands.json',ev.commands)
audit=json.loads((OUT/'audit.json').read_text())
audit['final_validation']={k:v for k,v in result.items() if k not in ['source_snapshots','raw_stream_checks']}
(OUT/'audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ['source_snapshots','raw_stream_checks']},indent=2))
if not all(all(r[k] for k in ['unchanged','head_is_pin','clean']) for r in source_checks) or not all(r['unchanged'] for r in document_checks) or result['raw_stream_hash_failures'] or not result['sidecar_under_50MB']:
    raise SystemExit(1)
