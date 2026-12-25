from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import json, sys
sys.path.insert(0, '/tmp/rcagent-caw12-20261220')
from tools.cognitive_autopsy_conditions import prepare_cognitive_autopsy_conditions, cognitive_autopsy_condition_inputs
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.faw09_d2_timeline import assemble_timeline
from tools.evidence_core import canonical_bytes, fingerprint

FIXTURE=Path('/tmp/rcagent-caw12-20261220/tests/fixtures/cognitive-autopsy-conditions.json')
ERROR='invalid or inadmissible cognitive-autopsy condition manifest'
checks=[]
def fresh(): return json.loads(FIXTURE.read_text())
def variants(m): return m['families'][0]['variants']
def allobjects(x):
 if isinstance(x, dict):
  yield x
  for value in x.values(): yield from allobjects(value)
 elif isinstance(x, list):
  for value in x: yield from allobjects(value)
def rewrite(case, sid, version, old=None, new=None):
 source=next(s for s in case['timeline']['sources'] if s['id']==sid)
 content=source['content'] if old is None else source['content'].replace(old,new)
 source['content']=content;source['version']=version;source['fingerprint']='sha256:'+sha256(content.encode()).hexdigest()
 for row in allobjects(case):
  if row.get('source_id')==sid:
   row['source_version']=version
   if 'source_sha256' in row:
    row['source_sha256']=source['fingerprint']
    if old is not None: row['text']=row['text'].replace(old,new)
    start=content.index(row['text']);row['start_byte']=len(content[:start].encode());row['end_byte']=row['start_byte']+len(row['text'].encode())
 return source

def rejects(m):
 for fn in (prepare_cognitive_autopsy_conditions,cognitive_autopsy_condition_inputs):
  try: fn(m,expected_fingerprint=fingerprint(m))
  except ValueError as exc: assert str(exc)==ERROR
  else: raise AssertionError(fn.__name__+' accepted invalid manifest')
def run(name, fn):
 try: fn()
 except Exception as exc:
  checks.append({'name':name,'passed':False,'exception':type(exc).__name__,'detail':str(exc)})
 else: checks.append({'name':name,'passed':True})

def complete_grid():
 m=fresh();report=prepare_cognitive_autopsy_conditions(m,expected_fingerprint=fingerprint(m))
 assert report['planned_slot_count']==6 and report['attempted_slot_count']==0
 assert len(report['slots'])==6
 assert {(s['outcome'],s['availability']) for s in report['slots']}=={(o,a) for o in ('favourable','unfavourable') for a in ('before','after','unknown')}
 assert all(s['status']=='unattempted' for s in report['slots'])
 for key in ('model_calls','model_loads'): assert report[key]==0
 for key in ('namespace_isolation_observed','model_qualified','clinical_capability_qualified'): assert report[key] is False

def explicit_unknown():
 m=fresh()
 for v in variants(m):
  if v['availability']=='unknown':
   case=v['decision_case'];t=assemble_timeline(case['timeline']);cue=next(e for e in t['events'] if e['id']=='cue')
   clock=next(a['clock'] for a in cue['availability'] if a['recipient_id']==case['recipient_id'])
   assert clock['status']=='unresolved' and clock['reasons']==['explicit_unknown'] and clock['windows'] is None
   assert 'cue' not in {e['event_id'] for e in assemble_decision_packet(case)['events']}

def unresolved_parser_is_not_unknown():
 m=fresh()
 for v in variants(m):
  if v['availability']=='unknown':
   case=v['decision_case'];rewrite(case,'cue-availability',4,'unknown','2026-12-20T09:00-00:00')
   assemble_decision_packet(case)
 rejects(m)

def cutoff_inclusive_before():
 m=fresh()
 for v in variants(m):
  if v['availability']=='before':
   case=v['decision_case'];rewrite(case,'cue-availability',4,'2026-12-20T09:00:00Z',case['cutoff_utc'])
   next(e for e in case['entitlements'] if e['source_id']=='cue-availability')['first_available_utc']=case['cutoff_utc']
 report=prepare_cognitive_autopsy_conditions(m,expected_fingerprint=fingerprint(m));assert report['planned_slot_count']==6

def immutable_factor_version():
 m=fresh()
 for v in variants(m):
  if v['availability']=='after':
   case=v['decision_case'];rewrite(case,'cue-availability',1);assemble_decision_packet(case)
 rejects(m)

def unrelated_hidden_clock():
 m=fresh()
 for v in variants(m):
  case=v['decision_case'];clock=next(c for c in case['timeline']['clocks'] if c['id']=='result-recording')
  extra=deepcopy(clock);extra['id']='unrelated-recording';extra['event_id']='background'
  case['timeline']['clocks'].append(extra);assemble_decision_packet(case)
 rejects(m)

def hidden_version_drift():
 m=fresh()
 for v in variants(m):
  if v['availability']=='after':
   case=v['decision_case'];source=next(s for s in case['timeline']['sources'] if s['id']=='outcome')
   rewrite(case,'outcome',source['version']+10);assemble_decision_packet(case)
 rejects(m)

def missing_cell():
 m=fresh();variants(m).pop(2);rejects(m)

def family_duplicate():
 m=fresh();f=deepcopy(m['families'][0]);f['id']='duplicate-family';f['parent_slot_id']='s0007'
 for n,v in enumerate(f['variants'],7):v['slot_id']=f's{n:04}'
 m['families'].append(f);rejects(m)

def input_separation():
 m=fresh();frozen=fingerprint(m);inputs=cognitive_autopsy_condition_inputs(m,expected_fingerprint=frozen)
 for row in inputs:
  p=row['producer_input'];assert set(p)=={'schema_version','packet','input_fingerprint'}
  encoded=canonical_bytes(p)
  for forbidden in (frozen,m['families'][0]['id'],'favourable','unfavourable',row['slot_id']): assert forbidden.encode() not in encoded
  for v in variants(m):
   outcome=next(s for s in v['decision_case']['timeline']['sources'] if s['id']=='outcome')
   assert outcome['fingerprint'].encode() not in encoded
 d={row['slot_id']:row['producer_input'] for row in inputs}
 for a,b in (('s0001','s0004'),('s0002','s0005'),('s0003','s0006')):assert canonical_bytes(d[a])==canonical_bytes(d[b])

def all_old_new_changes_replay():
 m=fresh();r=prepare_cognitive_autopsy_conditions(m,expected_fingerprint=fingerprint(m));parent=variants(m)[0]['decision_case'];byid={v['slot_id']:v['decision_case'] for v in variants(m)}
 for slot in r['slots']:
  reconstructed=deepcopy(parent)
  for delta in slot['mutations']:
   container=reconstructed
   for part in delta['path'][:-1]:container=container[part]
   key=delta['path'][-1];assert canonical_bytes(container[key])==canonical_bytes(delta['old']);container[key]=deepcopy(delta['new'])
  assert canonical_bytes(reconstructed)==canonical_bytes(byid[slot['slot_id']])

def unchanged_input():
 m=fresh();before=canonical_bytes(m);frozen=fingerprint(m);r=prepare_cognitive_autopsy_conditions(m,expected_fingerprint=frozen);inputs=cognitive_autopsy_condition_inputs(m,expected_fingerprint=frozen)
 inputs[0]['producer_input']['packet']['events'][0]['evidence']['text']='caller modified output'
 r['slots'][0]['source_bindings'][0]['source_id']='caller modified binding'
 assert canonical_bytes(m)==before
 assert cognitive_autopsy_condition_inputs(m,expected_fingerprint=frozen)[0]['producer_input']['packet']['events'][0]['evidence']['text']!='caller modified output'

for name, fn in (
 ('complete_grid_and_zero_attempt_claims',complete_grid),('explicit_D2_unknown_preserved',explicit_unknown),('unresolved_parser_state_is_not_unknown',unresolved_parser_is_not_unknown),('before_includes_exact_cutoff',cutoff_inclusive_before),('changed_bytes_cannot_reuse_source_version',immutable_factor_version),('unrelated_hidden_clock_cannot_use_outcome_factor',unrelated_hidden_clock),('hidden_outcome_version_cannot_drift_with_availability',hidden_version_drift),('missing_cell_rejected',missing_cell),('same_case_cannot_split_families',family_duplicate),('producer_separation_and_outcome_invariance',input_separation),('mutation_ledger_reconstructs_every_case',all_old_new_changes_replay),('input_and_outputs_do_not_alias',unchanged_input)):
 run(name,fn)
result={'review':'acceptance','checks':checks,'passed':sum(x['passed'] for x in checks),'failed':sum(not x['passed'] for x in checks),'model_calls':0,'model_loads':0}
Path('/tmp/caw12-acceptance-probes-20261220.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
raise SystemExit(bool(result['failed']))
