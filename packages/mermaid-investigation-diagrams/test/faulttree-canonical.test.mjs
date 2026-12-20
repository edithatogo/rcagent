import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { wrappedTextMatches } from './helpers/wrapped-text.mjs';
import { validateCanonicalMethodView, renderCanonicalView, registerInvestigationDiagrams } from '../dist/index.js';

const dom=new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window=dom.window;globalThis.document=dom.window.document;globalThis.CSSStyleSheet=dom.window.CSSStyleSheet;
const {default:mermaid}=await import('mermaid');
await registerInvestigationDiagrams(mermaid);
const fixtures=['faulttree_shared.json','faulttree_partial.json'];

for(const filename of fixtures)test('Python '+filename+' retains source-bound FTA structure in actual Mermaid SVG',async()=>{
 const original=JSON.parse(await readFile(new URL('../examples/canonical/'+filename,import.meta.url),'utf8'));
 const {view,model,analysis,sourceKind}=await validateCanonicalMethodView(original);
 assert.deepEqual(view,original);assert.equal(sourceKind,'extension');
 assert.equal(view.method,'faulttree');assert.equal(view.profile,'nasa-faulttree-structure-1');
 assert.deepEqual(analysis,{});assert.equal(model.kind,'faulttree');
 assert.deepEqual(model,view.reading.render_model);
 assert.equal(model.nodes.length,view.reading.bindings.length);
 assert.equal(model.edges.length,view.reading.relationships.length);
 for(const relation of view.reading.relationships){
  assert.equal(relation.kind,'decomposition');
  assert.equal(Object.hasOwn(relation.attributes,'kind'),false);
 }
 for(const item of [...model.nodes,...model.edges])assert.equal(Object.hasOwn(item.attributes,'probability'),false);
 if(filename==='faulttree_shared.json'){
  assert.equal(model.nodes.length,9);assert.equal(model.edges.length,9);
  assert.deepEqual(Object.fromEntries(['top','intermediate','and','or','basic','undeveloped'].map(kind=>[kind,model.nodes.filter(n=>n.type===kind).length])),
   {top:1,intermediate:2,and:2,or:1,basic:2,undeveloped:1});
  const shared=model.nodes.filter(n=>model.edges.filter(e=>e.to===n.id).length>1);
  assert.equal(shared.length,1);assert.equal(shared[0].type,'basic');
  assert.deepEqual(new Set(model.edges.filter(e=>e.to===shared[0].id).map(e=>e.from)),
   new Set(model.nodes.filter(n=>n.type==='and').map(n=>n.id)));
 }else{
  assert.equal(model.nodes.length,4);assert.equal(model.edges.length,3);
 }
 assert.equal((await mermaid.parse(view.mermaid)).diagramType,'rcagent-faulttree');
 for(const theme of ['default','dark']){
  const rendered=await renderCanonicalView(mermaid,'canonical-'+filename.replace('.json','')+'-'+theme,view,theme);
  const doc=new JSDOM(rendered.svg,{contentType:'image/svg+xml'}).window.document;
  assert.equal(doc.querySelectorAll('[data-node-id]').length,model.nodes.length);
  assert.equal(doc.querySelectorAll('[data-edge-id]').length,model.edges.length);
  for(const binding of view.reading.bindings){
   const item=doc.querySelector('[data-node-id="'+binding.id+'"]');assert.ok(item);
   assert.equal(item.getAttribute('data-node-type'),binding.kind);
   const text=item.querySelectorAll('text')[1];
   assert.ok(wrappedTextMatches([...text.querySelectorAll('tspan')].map(t=>t.textContent),binding.display_label));
   assert.ok(item.getAttribute('aria-label').includes(binding.display_label));
   if(binding.kind==='and'||binding.kind==='or')assert.equal(item.querySelector('[data-gate]').getAttribute('data-gate'),binding.kind.toUpperCase());
   if(binding.kind==='undeveloped')assert.ok(item.querySelector('polygon'));
   if(binding.kind==='basic')assert.ok(item.querySelector('ellipse'));
  }
  for(const edge of view.reading.relationships){
   const item=doc.querySelector('[data-edge-id="'+edge.id+'"]');assert.ok(item);
   assert.equal(item.getAttribute('data-from'),edge.from_id);assert.equal(item.getAttribute('data-to'),edge.to_id);
   assert.equal(item.querySelector('path').hasAttribute('marker-end'),false);
   assert.ok(item.getAttribute('aria-label').includes(edge.meaning));
   const expected=edge.meaning+' | status: '+edge.status;
   assert.ok(wrappedTextMatches([...item.querySelectorAll('text.edge-label tspan')].map(t=>t.textContent),expected));
   if(['unknown','hypothesis','unassessed','contested'].includes(edge.status))assert.ok(item.querySelector('path[stroke-dasharray]'));
  }
  assert.deepEqual(JSON.parse(doc.querySelector('desc[data-canonical-view]').textContent),view);
  const metadata=JSON.parse(doc.querySelector('desc[data-source-metadata]').textContent);
  assert.deepEqual(metadata.source,model);assert.deepEqual(metadata.analysis,{});
  assert.equal(doc.querySelectorAll('script,foreignObject,image,a').length,0);
 }
 // Actual SVG construction is checked here; actual font bounds are hosted.
});
