import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { inventoryStandardContracts, bindResults } from '../../../skills/mermaid-diagram-synthesizer/scripts/standards-contracts.mjs';

const skill = new URL('../../../skills/mermaid-diagram-synthesizer/',import.meta.url);
const registry = JSON.parse(readFileSync(new URL('references/standards-contracts.json',skill),'utf8'));
const catalogue = JSON.parse(readFileSync(new URL('references/implementation-catalogue.json',skill),'utf8'));
const executor = fileURLToPath(new URL('scripts/standards-contracts.mjs',skill));
const packageRoot = new URL('../',import.meta.url);

test('every registered implementation and the separate clinical pedigree has a versioned standards contract',()=>{
  const cases=inventoryStandardContracts(registry,catalogue);
  assert.equal(new Set(cases.map(c=>c.profile)).size,13);
  assert.ok(cases.filter(c=>c.profile==='pedigree').length>=70);
  assert.ok(cases.some(c=>c.test===null),'Unqualified variants must not be presented as passed.');
});

test('registry rejects missing diagrams, invented scope qualification and unknown source references',()=>{
  const missing=structuredClone(registry);missing.profiles.pop();
  assert.throws(()=>inventoryStandardContracts(missing,catalogue),/missing profile/);
  const claimed=structuredClone(registry);claimed.profiles[0].claim='qualified';
  assert.throws(()=>inventoryStandardContracts(claimed,catalogue),/qualification claims/);
  const wrong=structuredClone(registry);wrong.profiles[0].requirements[0].source='not-a-source';
  assert.throws(()=>inventoryStandardContracts(wrong,catalogue),/unresolved source/);
  const wrongFile=structuredClone(registry);wrongFile.profiles[0].requirements[0].test.file='test/other.test.mjs';
  assert.throws(()=>inventoryStandardContracts(wrongFile,catalogue),/owning catalogue file/);
});

test('exact case results fail closed on absent, skipped, failed and duplicate executions',()=>{
  const chosen=inventoryStandardContracts(registry,catalogue).find(c=>c.test);
  const file=fileURLToPath(new URL(chosen.test.file,packageRoot));
  const pass={type:'test:pass',data:{file,name:chosen.test.name}};
  for (const sample of [[],[{type:'test:pass',data:{...pass.data,skip:true}}],
    [{type:'test:fail',data:pass.data}],[pass,pass]]) assert.equal(bindResults([chosen],sample).bound_ok,false);
  assert.equal(bindResults([chosen],[pass]).bound_ok,true);
});

test('execute the actual independently bound tests; full-standards claims remain fail-closed',()=>{
  // This is a genuinely separate Node test-runner process, not a recursive
  // run() inside the current test worker. Preserve ordinary process policy.
  const env = { ...process.env };
  delete env.NODE_TEST_CONTEXT;
  const result=JSON.parse(execFileSync(process.execPath,[executor],{
    env,encoding:'utf8',timeout:120_000,maxBuffer:16*1024*1024,
  }));
  assert.equal(result.bound_ok,true,JSON.stringify(result.requirements.filter(x=>x.test&&x.status!=='passed')));
  const expected=inventoryStandardContracts(registry,catalogue).filter(c=>c.test).length;
  assert.equal(result.passed,expected);
  assert.equal(result.full_conformance,'not_qualified');
  assert.ok(result.pending>0);
});
