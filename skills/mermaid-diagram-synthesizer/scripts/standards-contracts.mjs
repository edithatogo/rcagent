import { createHash } from 'node:crypto';
import { readFileSync, lstatSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { run } from 'node:test';

const skill = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const repo = path.resolve(skill, '../..');
const packageRoot = path.join(repo, 'packages/mermaid-investigation-diagrams');
const registryPath = path.join(skill, 'references/standards-contracts.json');
const cataloguePath = path.join(skill, 'references/implementation-catalogue.json');
const idPattern = /^[a-z][a-z0-9-]*$/u;
const sourceAccess = new Set(['metadata-only', 'reviewed-excerpt', 'reviewed-full']);
const authorities = new Set(['formal-standard', 'original-method', 'authoritative-guidance']);
const assert = (condition, message) => { if (!condition) throw new Error(message); };
const nonempty = v => typeof v === 'string' && v.trim().length > 0;
const exact = (value, keys, label) => assert(value && typeof value === 'object' && !Array.isArray(value)
  && Object.keys(value).sort().join('|') === [...keys].sort().join('|'), `${label}: unexpected or missing fields`);
const read = file => JSON.parse(readFileSync(file, 'utf8'));
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const identity = (file, name) => `${file}\0${name}`;
const quoteRegex = value => value.replace(/[.*+?^${}()|[\]\\]/gu, '\\$&');

export function inventoryStandardContracts(registry, catalogue) {
  exact(registry, ['schema_version','contract_id','scope','profiles'], 'registry');
  assert(registry.schema_version === 1 && registry.contract_id === 'rcagent-diagram-standards-contracts', 'wrong standards contract');
  assert(nonempty(registry.scope) && Array.isArray(registry.profiles), 'missing registry scope/profiles');
  const expected = new Map(catalogue.diagrams.map(diagram => [diagram.kind, diagram.test]));
  assert(expected.size === catalogue.diagrams.length && expected.size === 12, 'implemented catalogue changed; reconcile standards explicitly');
  expected.set('pedigree', null); // Native v13 implementation is separately received/qualified.
  const got = new Set(); const caseIds = new Set(); const names = new Set();
  const cases = [];
  for (const p of registry.profiles) {
    exact(p, ['id','scope','claim','requirements_complete','sources','requirements','gaps'], 'profile');
    assert(expected.has(p.id) && !got.has(p.id), `unknown or duplicate profile ${p.id}`);
    got.add(p.id);
    assert(nonempty(p.scope) && p.claim === 'unqualified' && p.requirements_complete === false,
      `${p.id}: qualification claims require a separately reviewed acceptance/receipt schema`);
    assert(Array.isArray(p.gaps) && p.gaps.length && p.gaps.every(nonempty), `${p.id}: missing open scope`);
    assert(Array.isArray(p.sources) && p.sources.length > 0, `${p.id}: no source authority`);
    const sources = new Map();
    for (const s of p.sources) {
      exact(s, ['id','title','url','edition','authority','access'], `${p.id}: source`);
      assert(idPattern.test(s.id) && !sources.has(s.id) && nonempty(s.title) && nonempty(s.edition), `${p.id}: invalid/duplicate source`);
      assert(new URL(s.url).protocol === 'https:' && authorities.has(s.authority) && sourceAccess.has(s.access), `${p.id}: invalid authority/access`);
      sources.set(s.id, s);
    }
    assert(Array.isArray(p.requirements) && p.requirements.length > 0 && p.requirements.length <= 120, `${p.id}: missing or excessive requirements`);
    for (const c of p.requirements) {
      exact(c, ['id','source','anchor','requirement','test'], `${p.id}: requirement`);
      assert(idPattern.test(c.id) && !caseIds.has(c.id) && sources.has(c.source) && nonempty(c.anchor) && nonempty(c.requirement), `${p.id}: invalid/duplicate requirement or unresolved source ${c.id}`);
      caseIds.add(c.id);
      if (c.test === null) { cases.push({ id:c.id, profile:p.id, source:c.source, test:null }); continue; }
      exact(c.test, ['file','name'], `${c.id}: test binding`);
      assert(expected.get(p.id) === c.test.file && nonempty(c.test.name), `${c.id}: test not in owning catalogue file`);
      const key = identity(c.test.file,c.test.name);
      assert(!names.has(key), `${c.id}: duplicate executable identity`); names.add(key);
      cases.push({ id:c.id,profile:p.id,source:c.source,test:c.test });
    }
  }
  assert(got.size === expected.size, `missing profile(s): ${[...expected.keys()].filter(x=>!got.has(x)).join(', ')}`);
  return cases;
}

// The existing Node test harness remains the oracle; only an actual result for
// the exact file and exact test name is admission evidence. Source name matches,
// aggregate counts and green unrelated tests cannot satisfy a bound requirement.
export function bindResults(cases, events) {
  const results = new Map();
  const expected = new Set(cases.filter(c=>c.test).map(c=>identity(c.test.file,c.test.name)));
  const unexpected = [];
  for (const event of events) {
    if (!['test:pass','test:fail'].includes(event.type)) continue;
    const d = event.data;
    const file = d.file ? path.relative(packageRoot, path.resolve(d.file)).split(path.sep).join('/') : '';
    const name = d.name;
    const key = identity(file,name);
    if (!expected.has(key)) { if (event.type === 'test:fail') unexpected.push({file,name}); continue; }
    const status = event.type === 'test:fail' ? 'failed' : d.skip || d.todo ? 'unexecuted' : 'passed';
    if (!results.has(key)) results.set(key, []);
    results.get(key).push(status);
  }
  const requirements = cases.map(c=>{
    if (!c.test) return {...c,status:'not_bound'};
    const r = results.get(identity(c.test.file,c.test.name));
    const status = !r ? 'not_observed' : r.length !== 1 ? 'ambiguous' : r[0];
    return {...c,status};
  });
  return {requirements,unexpected,passed:requirements.filter(c=>c.status==='passed').length,
    pending:requirements.filter(c=>c.status==='not_bound').length,
    bound_ok:unexpected.length===0 && requirements.every(c=>!c.test || c.status==='passed')};
}

export async function executeStandardContracts(registry=read(registryPath), catalogue=read(cataloguePath)) {
  const cases = inventoryStandardContracts(registry,catalogue);
  const bound = cases.filter(c=>c.test);
  const files = [...new Set(bound.map(c=>path.join(packageRoot,c.test.file)))];
  for (const file of files) assert(lstatSync(file).isFile(), `missing owning test file ${file}`);
  const patterns = bound.map(c=>new RegExp(`^${quoteRegex(c.test.name)}$`,'u'));
  const events = [];
  for await (const event of run({ files, testNamePatterns:patterns, concurrency:2 })) {
    if (event.type === 'test:pass' || event.type === 'test:fail') events.push(event);
  }
  const result=bindResults(cases,events);
  const source_bindings = [registryPath,cataloguePath,...files].map(file=>({
    path:path.relative(repo,file).split(path.sep).join('/'),sha256:sha256(readFileSync(file))
  }));
  return {schema_version:1,registry_sha256:sha256(JSON.stringify(registry)),source_bindings,node:process.version,
    scope:'exact bound test cases, not full standards qualification',profiles:registry.profiles.length,
    ...result,full_conformance:'not_qualified'};
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const strict = process.argv.slice(2).includes('--require-full-conformance');
  try {
    const result=await executeStandardContracts();
    console.log(JSON.stringify(result,null,2));
    if (!result.bound_ok || (strict && result.full_conformance !== 'qualified')) process.exitCode=1;
  } catch (error) { console.error(error.message); process.exitCode=1; }
}
