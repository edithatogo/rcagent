import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { parseBowtie, validateBowtie, bowtie } from '../dist/bowtie.js';

const example=await readFile(new URL('../examples/bowtie.mmd',import.meta.url),'utf8');
test('implements the proposed typed Bowtie grammar including serial and absent barriers',()=>{
  const model=parseBowtie(example); const before=structuredClone(model);
  validateBowtie(model);
  assert.equal(model.nodes.length,8);
  assert.equal(model.edges.length,6);
  assert.equal(model.nodes.find(n=>n.id==='P1').attributes.status,'unknown');
  assert.deepEqual(model,before);
});
test('actual Mermaid detects, parses and renders dedicated Bowtie SVG',async()=>{
  const dom=new JSDOM('<!doctype html><html><body></body></html>');
  globalThis.window=dom.window;globalThis.document=dom.window.document;globalThis.CSSStyleSheet=dom.window.CSSStyleSheet;
  const {default:mermaid}=await import('mermaid');
  mermaid.initialize({startOnLoad:false,securityLevel:'strict'});
  await mermaid.registerExternalDiagrams([bowtie]);
  assert.equal((await mermaid.parse(example)).diagramType,'rcagent-bowtie');
  const {svg}=await mermaid.render('bowtie-fixture',example);
  const doc=new JSDOM(svg,{contentType:'image/svg+xml'}).window.document;
  assert.equal(doc.querySelectorAll('[data-node-id]').length,8);
  assert.equal(doc.querySelectorAll('[data-edge-id]').length,6);
  assert.match(doc.documentElement.textContent,/effectiveness unknown/);
  assert.equal(doc.querySelectorAll('script,foreignObject,image,a').length,0);
  assert.match(doc.querySelector('title').textContent,/Bowtie/);
});
const invalid=[
  [s=>s.replace('TOP "Notification','TOP2 "Notification'),/unknown endpoint/],
  [s=>s+'\nhazard H2 "Other"',/exactly one hazard/],
  [s=>s+'\ntopEvent TOP2 "Other"',/exactly one top/],
  [s=>s.replace('preventiveBarrier P1','mitigativeBarrier P1'),/threat path/],
  [s=>s.replace('TOP --> M1 --> C1','T1 --> M1 --> C1'),/consequence path/],
  [s=>s.replace('T1 --> P1 --> P2 --> TOP','T1 --> P1'),/orphan/],
  [s=>s+'\npreventiveBarrier ORPHAN "Unused"',/orphan/],
  [s=>s+'\nthreatPath TOP --> T1',/threat path/],
  [s=>s+'\nthreatPath P2 --> P1',/cycle/],
  [s=>s+'\nthreat T1 "Duplicate"',/duplicate/],
  [s=>s+'\nnode extra threat "Bad" arbitrary=true',/unsupported attribute/],
  [s=>s+'\nedge bad H -> TOP "context" kind=unknown',/explicit path kind/],
  [s=>s+'\nedge bad T1 -> TOP "context" kind=context',/hazard context/],
  [s=>s+'\nthreatPath T1 --> ',/line .*column 1/],
  [s=>s.replace('hazard H "Notifications can be delayed in [Unit Y]"','hazard H unquoted'),/quoted/],
];
for(const [change,message]of invalid)test(`rejects Bowtie invalid ${message}`,()=>assert.throws(()=>validateBowtie(parseBowtie(change(example))),message));
test('accepts source-preserving explicit context and zero-barrier routes',()=>{
 const model=parseBowtie('bowtie-beta\nhazard h "Hazard"\ntopEvent t "Top"\nthreat a "Threat"\nconsequence c "Consequence"\nthreatPath a --> t\nconsequencePath t --> c\nedge context h -> t "Hazard context" kind=context');
 assert.deepEqual(validateBowtie(model),{});
});
