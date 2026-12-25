import test from 'node:test';
import assert from 'node:assert/strict';
import { JSDOM } from 'jsdom';
import { registerInvestigationDiagrams, renderStandaloneInvestigationDiagram } from '../dist/index.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window; globalThis.document = dom.window.document;
globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
const { default: mermaid } = await import('mermaid');
await registerInvestigationDiagrams(mermaid);
const ids = ['d','l1','l2','l3','l4','l5','l6','l7','l8'];
const pairs = [['t','g'],['g','ab'],['g','ac'],['ab','gab'],['ac','gac'],
 ['gab','a'],['gab','b'],['gac','a'],['gac','c']];
function suppliedTree(long) {
 const nodes = [['t','top'],['g','or'],['ab','intermediate'],['ac','intermediate'],
  ['gab','and'],['gac','and'],['a','basic'],['b','basic'],['c','undeveloped']];
 const explanation = long ? 'Supplied account remains contested; the other explanation has not been resolved. '.repeat(12) : 'Supplied relationship';
 return ['faulttree-beta', ...nodes.map(([id, kind]) => 'node '+id+' '+kind+' "Supplied '+id+'"'),
  ...pairs.map(([from,to],i) => 'edge '+ids[i]+' '+from+' -> '+to+' '+JSON.stringify(ids[i]+': '+explanation)+' status="contested"')].join('\n');
}

for (const long of [false, true]) test('shared FTA input retains distinct edge-label boxes: ' + (long ? 'long evidence' : 'short labels'), async () => {
 for (const theme of ['default', 'dark']) {
  const result = await renderStandaloneInvestigationDiagram(mermaid,'shared-fta-'+String(long)+'-'+theme,suppliedTree(long),theme);
  const doc = new JSDOM(result.svg,{contentType:'image/svg+xml'}).window.document;
  assert.equal(doc.querySelectorAll('[data-node-id="a"]').length,1);
  const edges = [...doc.querySelectorAll('[data-edge-id]')];
  assert.deepEqual(edges.map(e=>e.getAttribute('data-edge-id')),ids);
  assert.equal(edges.filter(e=>e.getAttribute('data-to')==='a').length,2);
  assert.equal(doc.querySelectorAll('[data-edge-id] path[marker-end]').length,0);
  const boxes = edges.map(e=>{
   const r=e.querySelector('rect');
   return {id:e.getAttribute('data-edge-id'),x:Number(r.getAttribute('x')),
    y:Number(r.getAttribute('y')),width:Number(r.getAttribute('width')),height:Number(r.getAttribute('height'))};
  });
  const collisions=[];
  for(let a=0;a<boxes.length;a++)for(let b=a+1;b<boxes.length;b++){
   const x=boxes[a],y=boxes[b];
   if(Math.min(x.x+x.width,y.x+y.width)>Math.max(x.x,y.x)&&
      Math.min(x.y+x.height,y.y+y.height)>Math.max(x.y,y.y))collisions.push([x.id,y.id]);
  }
  assert.deepEqual(collisions,[]);
  // These are actual emitted label-box attributes, not fabricated font metrics
  // or browser geometry. Hosted tests still measure the actual text bounds.
 }
});
