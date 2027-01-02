"""Materialise exact reviewed inputs under the review's sole owned directory."""
from pathlib import Path
import hashlib
import io
import json
import os
import subprocess
import tarfile
import difflib

ROOT = Path(__file__).resolve().parent
PKG = 'packages/mermaid-clinical-diagrams'
TRACK = 'conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102'
INPUTS = {
 'A': ('/workspace/scratch/2ad9753960bb/rcagent', '2cb726ef8a58882d651c032b64a408ca42aab49c'),
 'B': ('/workspace/scratch/4bd8fc3bd56e/rcagent', '0222376fac1cb635f79a106e873492996002213a'),
 'base': ('/workspace/scratch/2ad9753960bb/rcagent', '5f4bc0cffb901cb0b666224dc27ca46ec7719128'),
}
env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1')
def git(repo, *args):
    return subprocess.run(['git','--no-optional-locks','-C',repo,*args],capture_output=True,check=True,env=env).stdout

manifest = {}
for name, (repo, ref) in INPUTS.items():
    dest = ROOT / 'snapshots' / name
    if dest.exists():
        raise SystemExit('snapshot already exists: '+str(dest))
    dest.mkdir(parents=True)
    selected = [PKG, 'AGENTS.md', 'skills/mermaid-diagram-synthesizer/SKILL.md']
    selected += [TRACK+'/'+x for x in ['README.md','requirements.json','protocol.md','standards-registry.json','tools-registry.json','programme.json']]
    if name == 'B':
        selected += [TRACK+'/evidence/cm01-b-standards-interchange/integration']
    archive = git(repo, 'archive', '--format=tar', ref, *selected)
    with tarfile.open(fileobj=io.BytesIO(archive)) as t:
        t.extractall(dest, filter='data')
    blobs = {}
    for line in git(repo, 'ls-tree', '-r', ref, *selected).decode().splitlines():
        left,path=line.split('\t',1)
        if left.split()[1]=='blob': blobs[path]=left.split()[2]
    files = []
    for path in sorted(dest.rglob('*')):
        if path.is_file():
            data=path.read_bytes(); rel=str(path.relative_to(dest))
            files.append({'path':rel,'snapshot_path':str(path),'source_path':str(Path(repo)/rel),'git_blob':blobs.get(rel),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
    local=git(repo,'rev-parse','HEAD').decode().strip()
    delta=git(repo,'diff','--name-status',ref,'HEAD').decode().splitlines()
    manifest[name]={'repository':repo,'anchor':ref,'anchor_tree':git(repo,'rev-parse',ref+'^{tree}').decode().strip(),'local_head':local,'local_tree':git(repo,'rev-parse','HEAD^{tree}').decode().strip(),'status':git(repo,'status','--short').decode(),'local_delta':delta,'files':files}

diffdir=ROOT/'diffs';diffdir.mkdir(exist_ok=True)
rows=[]
for name in ['A','B']:
    curr={f['path']:f for f in manifest[name]['files'] if f['path'].startswith(PKG+'/')}
    base={f['path']:f for f in manifest['base']['files'] if f['path'].startswith(PKG+'/')}
    for rel in sorted(set(curr)|set(base)):
        a=base.get(rel);b=curr.get(rel)
        if a and b and a['sha256']==b['sha256']:continue
        rows.append({'candidate':name,'path':rel,'change':'added' if not a else 'deleted' if not b else 'modified','base_sha256':a['sha256'] if a else None,'candidate_sha256':b['sha256'] if b else None})
for rel in sorted({f['path'] for n in ['A','B'] for f in manifest[n]['files'] if f['path'].startswith(PKG+'/')}):
    pa=ROOT/'snapshots'/'A'/rel;pb=ROOT/'snapshots'/'B'/rel
    a=pa.read_text() if pa.exists() else '';b=pb.read_text() if pb.exists() else ''
    if a==b:continue
    out=diffdir/(rel[len(PKG)+1:].replace('/','__')+'.diff')
    out.write_text(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='A/'+rel,tofile='B/'+rel)))
(ROOT/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(ROOT/'file-deltas.json').write_text(json.dumps(rows,indent=2)+'\n')
for name,m in manifest.items():
    print(json.dumps({'candidate':name,'anchor':m['anchor'],'anchor_tree':m['anchor_tree'],'local_head':m['local_head'],'local_tree':m['local_tree'],'dirty':m['status'],'local_delta_count':len(m['local_delta']),'package_local_delta_count':sum(PKG in x for x in m['local_delta']),'snapshot_files':len(m['files']),'snapshot_bytes':sum(f['bytes'] for f in m['files'])}))
print('PACKAGE DIFFERENCES FROM LIVE BASE')
for r in rows:print(r['candidate'],r['change'],r['path'])
