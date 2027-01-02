from pathlib import Path
import subprocess, json, hashlib, io, zipfile, tarfile, csv

REPO = Path('/home/agent/cm01-d/rcagent')
OWNER = Path('/tmp/pedigree-receiving-recovery-3dbb')
P = 'conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102'
HEAD = 'da2760e8381bcb409c442703941c242c178e1768'
QUALIFIED = 'c1293567f892f92efb4ebe8780d09771c0a41a7f'
BASE = '4fd1e38c1613031d96b2d9f71171c1e33ab0bed5'

def git(*args, repo=REPO):
    return subprocess.check_output(['git', *args], cwd=repo)

def entries(ref, prefix, repo=REPO):
    out = {}
    for row in git('ls-tree', '-r', '-z', ref, '--', prefix, repo=repo).split(b'\0'):
        if not row: continue
        left, path = row.split(b'\t', 1)
        mode, kind, sha = left.decode().split()
        out[path.decode()] = {'mode': mode, 'type': kind, 'sha': sha}
    return out

def sha256(b): return hashlib.sha256(b).hexdigest()
def saved(path): return REPO / P / path
def check(b, record):
    return len(b) == record['bytes'] and sha256(b) == record['sha256']

continuation = entries(HEAD, P + '/continuation-20270102')
imported = []
for path, entry in continuation.items():
    data = git('cat-file', 'blob', entry['sha'])
    target = REPO / path
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.read_bytes() != data:
        raise RuntimeError('Refusing existing different receiving path: ' + path)
    target.write_bytes(data)
    imported.append({'path': path, **entry, 'bytes': len(data), 'sha256': sha256(data)})

package = 'packages/mermaid-clinical-diagrams'
production = entries(HEAD, package)
qualified = entries(QUALIFIED, package, repo=OWNER)
parity = [{'path': p, 'received': production.get(p), 'qualified': qualified.get(p),
           'match': production.get(p) == qualified.get(p)}
          for p in sorted(set(production) | set(qualified))]

checks = []
root = saved('continuation-20270102')
for file, listkey, relative in [
    ('recovered-integration/manifest.json', 'files', 'recovered-integration'),
    ('current-qualification/qualification-summary.json', 'artifacts', 'current-qualification')
]:
    manifest = json.loads((root / file).read_text())
    for record in manifest[listkey]:
        target = root / relative / record['path']
        checks.append({'manifest': file, **record, 'match': target.exists() and check(target.read_bytes(), record)})

install_root = root / 'recovered-integration/recovered-installed-candidate-attempt-2'
install = json.loads((install_root / 'distribution-manifest.json').read_text())
tarball = (install_root / install['artifact']['filename']).read_bytes()
checks.append({'manifest':'installed tarball', 'match':check(tarball, install['artifact'])})
with tarfile.open(fileobj=io.BytesIO(tarball), mode='r:gz') as tar:
    for record in install['artifact']['files']:
        data = tar.extractfile('package/' + record['path']).read()
        checks.append({'manifest':'installed member', **record, 'match':check(data,record)})
commands = [{k:c.get(k) for k in ['name','exitCode','expectedExit','errorCode','signal','killed','log']}
            for c in install['commands']]
for c in commands: c['match'] = c['exitCode'] == c['expectedExit'] and c['errorCode'] is None and c['signal'] is None

archive = zipfile.ZipFile(root / 'current-qualification/e4-current-replay-attempt-1.zip')
receipt = json.loads(archive.read('receipt.json'))
e4_checks = []
for record in receipt.get('artifacts', receipt.get('files', [])):
    rel = record['path']
    try: data = archive.read(rel)
    except KeyError:
        matches = [n for n in archive.namelist() if rel.endswith('/' + n)]
        if len(matches) != 1:
            e4_checks.append({'path':rel,'match':False,'reason':'unresolved archive binding'}); continue
        data = archive.read(matches[0])
    e4_checks.append({**record,'match':check(data,record)})

numeric = []
for name in archive.namelist():
    if not name.endswith('/expected-phi.csv'): continue
    observed_name = name.replace('expected-phi.csv', 'observed-phi.csv')
    expected = list(csv.reader(io.StringIO(archive.read(name).decode())))
    observed = list(csv.reader(io.StringIO(archive.read(observed_name).decode())))
    # Both retained CSVs bind the same row and column identity order.
    labels_match = (expected[0] == observed[0] and len(expected) == len(observed)
                    and len(expected) - 1 == len(expected[0])
                    and all(len(row) == len(expected[0]) for row in expected[1:] + observed[1:]))
    errors = [abs(float(a)-float(b)) for er,orr in zip(expected[1:],observed[1:]) for a,b in zip(er,orr)]
    numeric.append({'case':name.split('/')[0],'cells':len(errors),'max_absolute_error':max(errors,default=0),'identity_order_match':labels_match,'match':labels_match and all(e<=1e-12 for e in errors)})

C = 'evaluation/pedigree/comparators/preparation-20270102'
c_original = entries(BASE,C); c_incoming = entries(HEAD,C)
historical = json.loads(saved('receiving/historical-import.json').read_text())['files']
historical_before = {r['path']:git('rev-parse', BASE + ':' + r['path']).decode().strip() for r in historical}
historical_after = {}
all_incoming = entries(HEAD,P)
for path, before in historical_before.items():
    current = all_incoming.get(path)
    historical_after[path] = {'before':before,'after':current['sha'] if current else None,'unchanged':current is not None and before==current['sha']}

summary = {
    'schema_version':1,'source_pr':397,'source_head':HEAD,'qualified_source':QUALIFIED,'receiving_base':BASE,
    'scope':'Independent Git, manifest, installed archive and retained numerical CSV audit; no rerun of producer or R engine.',
    'evidence_only':True,'production_merged':False,
    'imported_continuation':{'files':len(imported),'entries':imported},
    'package_source_parity':{'files':len(parity),'matched':sum(r['match'] for r in parity),'rows':parity},
    'artifact_checks':{'checks':len(checks),'matched':sum(c['match'] for c in checks),'rows':checks},
    'installed_commands':commands,
    'E4_receipt_keys':list(receipt),'E4_archive_bindings':{'checks':len(e4_checks),'matched':sum(c['match'] for c in e4_checks),'rows':e4_checks},
    'E4_recount':{'families':len(numeric),'cells':sum(r['cells'] for r in numeric),'maximum_absolute_error':max((r['max_absolute_error'] for r in numeric),default=None),'rows':numeric},
    'C_preservation':{'expected':len(c_original),'observed_in_incoming':len(c_incoming),'all_original_present_in_D':all((REPO/p).exists() and git('hash-object','--no-filters',p).decode().strip()==e['sha'] for p,e in c_original.items()),'missing_paths':[p for p in c_original if p not in c_incoming]},
    'historical_preservation':{'total':len(historical_after),'unchanged':sum(r['unchanged'] for r in historical_after.values()),'changes':[{'path':p,**r} for p,r in historical_after.items() if not r['unchanged']]},
    'receiving_disposition':'blocked_on_C_preservation_and_current_head_gates; shared manuscript amendments retained under D',
    'audit_amendment':{'prior_attempt':'incoming-pr397-audit-attempt1.json','reason':'D initial recount treated each numeric matrix first column as a row-label column and undercounted 186 cells. The CSV has a header only; all numeric columns are required. Corrected audit retains the failed recount and does not change producer data or thresholds.'}
}
saved('receiving/incoming-pr397-audit.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k not in ['imported_continuation','package_source_parity','artifact_checks','E4_archive_bindings','C_preservation']},indent=2))
print(json.dumps({'imported':len(imported),'package_parity':[len(parity),sum(r['match'] for r in parity)],'artifact_checks':[len(checks),sum(c['match'] for c in checks)],'e4_bindings':[len(e4_checks),sum(c['match'] for c in e4_checks)],'C_original':len(c_original),'C_incoming':len(c_incoming),'mismatches':[c for c in checks if not c['match']]},indent=2))
