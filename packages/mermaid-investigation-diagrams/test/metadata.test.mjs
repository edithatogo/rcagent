import test from 'node:test';
import assert from 'node:assert/strict';
import { JSDOM } from 'jsdom';
import { readFile } from 'node:fs/promises';
import { bowtie, parseBowtie, validateBowtie } from '../dist/bowtie.js';
import { validateStructure } from '../dist/validate.js';
import { emptyModel } from '../dist/model.js';
const source=await readFile(new URL('../examples/bowtie.mmd',import.meta.url),'utf8');
for(const field of ['title','description','accessibilityTitle']) test('validation bounds '+field+', including restored or programmatic values',()=>{
 for(const value of ['\ud800','\u0000','\uffff','x'.repeat(2001),7,['text']]) {
  const model=parseBowtie(source);model[field]=value;assert.throws(()=>validateBowtie(model),new RegExp(field));
 }
});
test('actual Mermaid rejects invalid decoded frontmatter before producing malformed SVG',async()=>{
 const dom=new JSDOM('<html><body></body></html>');globalThis.window=dom.window;globalThis.document=dom.window.document;globalThis.CSSStyleSheet=dom.window.CSSStyleSheet;
 const {default:mermaid}=await import('mermaid');await mermaid.registerExternalDiagrams([bowtie]);mermaid.initialize({startOnLoad:false,securityLevel:'strict'});
 const withoutTitle=source.replace(/^title .*\n/m,'');
 await assert.rejects(()=>mermaid.render('invalid-frontmatter','---\ntitle: "\\uD800"\n---\n'+withoutTitle),/title/);
 const {svg}=await mermaid.render('safe-frontmatter','---\ntitle: "Ordinary <literal> title"\n---\n'+withoutTitle);
 const document=new dom.window.DOMParser().parseFromString(svg,'image/svg+xml');assert.equal(document.querySelector('parsererror'),null);
 assert.match(document.documentElement.textContent,/Ordinary <literal> title/);
});
test('public structural validation enforces loop, series and name bounds',()=>{
 const graph=emptyModel('causalloop');graph.nodes=[{id:'a',type:'variable',label:'A',attributes:{}}];
 graph.loops=Array.from({length:257},(_,i)=>({id:'loop'+i,edges:[]}));
 assert.throws(()=>validateStructure(graph,['variable'],[],[]),/loop limit/);
 graph.loops=[{id:'cycle',edges:Array(257).fill('a')}];
 assert.throws(()=>validateStructure(graph,['variable'],[],[]),/loop limit/);
 const chart=emptyModel('xmrchart');chart.series={name:'Series',values:Array(4097).fill(1)};
 assert.throws(()=>validateStructure(chart,[],[],[]),/series limit/);
 chart.series={name:'bad\ud800',values:[1,2]};
 assert.throws(()=>validateStructure(chart,[],[],[]),/series name/);
});
test('structured metadata is distinguishable from JSON-looking author accessibility prose',async()=>{
 const dom=new JSDOM('<html><body></body></html>');globalThis.window=dom.window;globalThis.document=dom.window.document;globalThis.CSSStyleSheet=dom.window.CSSStyleSheet;
 const {default:mermaid}=await import('mermaid');await mermaid.registerExternalDiagrams([bowtie]);mermaid.initialize({startOnLoad:false,securityLevel:'strict'});
 const deceptive=JSON.stringify({source:{title:'Wrong record'},analysis:{}});
 const text=source.replace(/^accDescr .*\n/m,'')+'\naccDescr '+JSON.stringify(deceptive);
 const {svg}=await mermaid.render('metadata-fidelity',text);
 const document=new dom.window.DOMParser().parseFromString(svg,'image/svg+xml');
 const records=document.querySelectorAll('desc[data-source-metadata="true"]');assert.equal(records.length,1);
 const record=JSON.parse(records[0].textContent);assert.equal(record.source.description,deceptive);
 assert.equal(record.source.kind,'bowtie');assert.notEqual(record.source.title,'Wrong record');
});
