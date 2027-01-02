from pathlib import Path
from collections import Counter,defaultdict
import copy,hashlib,json,struct,zlib,xml.etree.ElementTree as ET
ROOT=Path('/workspace/scratch/2ad9753960bb')
a=ROOT/'pedigree-e5-preparation-v2c'; prior=ROOT/'pedigree-e5-preparation-v2b'
p=ROOT/'rcagent-research/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/experiments/e5'
sha=lambda b:hashlib.sha256(b).hexdigest()
r=json.loads((a/'preparation-receipt.json').read_text())
allocation=json.loads((p/'allocation-v2.json').read_text())
instrument=json.loads((p/'instrument-v2.json').read_text())
items={x['id']:x for x in instrument['cases']}
assert r['status']=='prepared_not_admitted'
assert r['sourceRevision']=='5b1849dd56059c9b2ac2d155174824d413445c43'
assert r['instrumentId']==instrument['instrumentId']==allocation['instrumentId']
assert len(r['artifacts'])==72 and len({x['path'] for x in r['artifacts']})==72
for entry in r['artifacts']:
 b=(a/entry['path']).read_bytes(); assert len(b)==entry['bytes']; assert sha(b)==entry['sha256']
def chunks(path):
 b=path.read_bytes(); assert b[:8]==b'\x89PNG\r\n\x1a\n';out=[];o=8
 while o<len(b):
  n=struct.unpack('>I',b[o:o+4])[0];end=o+n+12;assert end<=len(b)
  tag=b[o+4:o+8]; data=b[o+8:o+8+n];crc=struct.unpack('>I',b[o+8+n:end])[0]
  assert zlib.crc32(tag+data)&0xffffffff==crc
  out.append((tag,data,b[o:end]));o=end
 assert out[0][0]==b'IHDR' and out[-1][0]==b'IEND' and out[-1][1]==b''
 assert sum(x[0]==b'IEND' for x in out)==1
 return out
local=lambda tag:tag.rsplit('}',1)[-1]
def classed(el,name):return name in el.get('class','').split()
def norm(el):return(local(el.tag),tuple(sorted(el.attrib.items())),el.text or '',el.tail or '',tuple(norm(c) for c in el))
case_checks=[]
for row in r['records']:
 ident=row['caseId'];assert row['warnings']==[]
 native=ET.fromstring((a/f'native/{ident}.svg').read_bytes());graphic=ET.fromstring((a/f'graphical/{ident}.svg').read_bytes())
 reading=[e for e in native.iter() if classed(e,'pedigree-reading-alternative')];assert len(reading)==1
 assert reading[0] in list(native)
 text=[e for e in reading[0].iter() if local(e.tag)=='text']; assert text
 y=float(text[0].get('y'));nv=list(map(float,native.get('viewBox').split()));gv=list(map(float,graphic.get('viewBox').split()))
 assert gv==[0,0,nv[2],y] and nv==row['nativeViewBox'] and gv==row['graphicalViewBox']
 assert all(not (local(e.tag) in ['title','desc','metadata'] or classed(e,'pedigree-reading-alternative')) for e in graphic.iter())
 assert all(not (k.startswith('aria-') or k.startswith('data-')) for e in graphic.iter() for k in e.attrib)
 actual_reading='\n'.join('\n'.join(''.join(t.itertext()) for t in e.iter() if local(t.tag)=='tspan') if any(local(t.tag)=='tspan' for t in e.iter()) else ''.join(e.itertext()) for e in text)+'\n'
 assert actual_reading==(a/f'reading/{ident}.txt').read_text()
 expected=copy.deepcopy(native)
 for parent in list(expected.iter()):
  for child in list(parent):
   if local(child.tag) in ['title','desc','metadata'] or classed(child,'pedigree-reading-alternative'):parent.remove(child)
 for el in expected.iter():
  for key in list(el.attrib):
   if key.startswith('aria-') or key.startswith('data-'):del el.attrib[key]
 expected.set('height',graphic.get('height'));expected.set('viewBox',graphic.get('viewBox'))
 backs=[e for e in expected.iter() if classed(e,'pedigree-background')];assert len(backs)==1;backs[0].set('height',graphic.get('height'))
 assert norm(expected)==norm(graphic),'Additional native drawing alteration '+ident
 pc=chunks(a/f'graphical/{ident}.png');oc=chunks(a/f'native/{ident}-raster-original.png')
 assert all(t not in [b'tEXt',b'zTXt',b'iTXt',b'eXIf'] for t,_,_ in pc)
 image=b''.join(raw for t,_,raw in pc if t==b'IDAT')
 assert image==b''.join(raw for t,_,raw in oc if t==b'IDAT')
 assert sha(image)==row['imageDataSha256']
 assert sha((a/f'graphical/{ident}.png').read_bytes())==row['pngSha256']
 width,height=struct.unpack('>II',pc[0][1][:8]);assert width==1800==row['pngWidth'] and height==row['pngHeight']
 for directory,suffix in [('graphical','.png'),('canonical','.json'),('reading','.txt')]:assert (a/f'{directory}/{ident}{suffix}').read_bytes()==(prior/f'{directory}/{ident}{suffix}').read_bytes()
 rr=json.loads((a/f'graphical/{ident}-raster-receipt.json').read_text());assert rr['exitCode']==0 and rr['signal'] is None and rr['error'] is None
 case_checks.append({'caseId':ident,'pngSha256':row['pngSha256'],'nativeDrawingPreservedOutsideDeclaredTransform':True,'readingTextMatchesNative':True,'nativeWidthAndReadingBoundaryPreserved':True,'pngCrcsValid':True,'pngTextualAndExifChunksAbsent':True,'imageChunksUnchanged':True,'stimulusBytesIdenticalAcrossPreparations':True})
reader_checks=[];percase=defaultdict(set);permodality=Counter();readerArtifacts=[]
for assigned in allocation['readers']:
 folder=a/'readers'/assigned['readerId'];m=json.loads((folder/'manifest.json').read_text())
 assert m['readerId']==assigned['readerId'] and m['instrumentId']==instrument['instrumentId']
 assert set(m)=={'schemaVersion','instrumentId','readerId','readerAdmission','cases'}
 assert len(m['cases'])==8 and [x['caseId'] for x in m['cases']]==assigned['caseOrder']
 assert [(x['caseId'],x['modality']) for x in m['cases']]==[(x['caseId'],x['modality']) for x in assigned['assignments']]
 expectedFiles={'manifest.json','reader-prompt.md'};qcount=0;counts=Counter()
 for case in m['cases']:
  assert set(case)=={'caseId','modality','files','questions'}
  cid=case['caseId'];mod=case['modality'];percase[cid].add(mod)
  assert case['questions']==items[cid]['questions']
  assert all(set(q)=={'id','prompt','choices'} and all(set(c)=={'id','label'} for c in q['choices']) for q in case['questions'])
  n=len(case['questions']);qcount+=n;counts[mod]+=n;permodality[mod]+=n
  expectedExtensions=['.json'] if mod=='canonical-text' else ['.png','.txt'] if mod=='image-plus-reading' else ['.png']
  assert [x['name'] for x in case['files']]==[cid+x for x in expectedExtensions]
  for entry in case['files']:
   expectedFiles.add(entry['name']);b=(folder/entry['name']).read_bytes();assert sha(b)==entry['sha256'] and len(b)==entry['bytes']
   ext=Path(entry['name']).suffix;origin={' .json':'canonical'} if False else {'.json':'canonical','.png':'graphical','.txt':'reading'}
   assert b==(a/origin[ext]/entry['name']).read_bytes()
 assert qcount==26
 assert {x.name for x in folder.iterdir()}==expectedFiles
 assert all(x.is_file() for x in folder.iterdir())
 assert (folder/'reader-prompt.md').read_bytes()==(p/'reader-prompt.md').read_bytes()
 for entry in sorted(folder.iterdir()):readerArtifacts.append({'path':str(entry.relative_to(a)),'bytes':entry.stat().st_size,'sha256':sha(entry.read_bytes())})
 reader_checks.append({'readerId':m['readerId'],'caseCount':8,'questionCount':qcount,'questionCountsByModality':dict(counts),'filesExactlyMatchAssignedModalities':True,'questionFieldsContainNoReferenceAnswer':True})
assert len(percase)==8 and all(v=={'image-only','image-plus-reading','canonical-text'} for v in percase.values())
assert dict(permodality)=={'image-only':26,'image-plus-reading':26,'canonical-text':26}
result={'schemaVersion':1,'reviewer':'standards_interop, unblinded independent preparation reviewer, excluded from reader cohort','preparationReceiptSha256':sha((a/'preparation-receipt.json').read_bytes()),'sourceRevision':r['sourceRevision'],'checkedArtifactEntries':72,'caseChecks':case_checks,'readerChecks':reader_checks,'readerArtifacts':readerArtifacts,'totalQuestionExposures':78,'modalitiesPerCase':3,'automatedPreparationChecksPassed':True,'visualInspection':'Recorded separately after actually viewing representative final PNGs','limitations':['This is a research-preparation integrity and isolation check, not a claim of clinical validity or blinded interpretation performance.','Reader file isolation is established by delivered inventory and instructions; no filesystem sandbox is asserted.']}
output=ROOT/'types-evidence/e5-v2c-independent-automated-review.json';output.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'checkedArtifactEntries':72,'cases':len(case_checks),'readers':reader_checks,'totalQuestionExposures':78,'passed':True,'receipt':str(output),'sha256':sha(output.read_bytes())},indent=2))
