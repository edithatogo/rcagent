import test from 'node:test';
import assert from 'node:assert/strict';
import { JSDOM } from 'jsdom';
import { externalDiagram, registerDiagrams } from '../dist/integration.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
const { default: mermaid } = await import('mermaid');

test('actual Mermaid parser and SVG render call the external definition and clear state', async () => {
  const received = [];
  const definition = externalDiagram('bowtie', model => {
    assert.equal(model.kind,'bowtie'); return {};
  }, (svg,model,_analysis,theme) => {
    received.push({title:model.title,nodes:model.nodes.length,theme});
    svg.setAttribute('viewBox','0 0 400 200');
    const text=document.createElementNS('http://www.w3.org/2000/svg','text');
    text.textContent=model.nodes[0]?.label ?? model.title;
    svg.append(text);
  });
  assert.equal(definition.detector('bowtie-beta\n'),true);
  assert.equal(definition.detector('bowtie-betax\n'),false);
  await registerDiagrams(mermaid,[definition]);
  mermaid.initialize({startOnLoad:false,securityLevel:'strict'});
  const source='bowtie-beta\ntitle "First"\nnode a top "<script>hostile()</script>"';
  assert.equal((await mermaid.parse(source)).diagramType,'rcagent-bowtie');
  const result=await mermaid.render('test-one',source);
  assert.match(result.svg,/&lt;script&gt;/);
  assert.doesNotMatch(result.svg,/<script>/);
  mermaid.initialize({startOnLoad:false,theme:'dark',securityLevel:'strict'});
  const second=await mermaid.render('test-two','bowtie-beta\ntitle "Second"');
  assert.match(second.svg,/Second/);
  assert.deepEqual(received,[{title:'First',nodes:1,theme:'default'},{title:'Second',nodes:0,theme:'dark'}]);
});

test('definition database and error boundary follow Mermaid lifecycle', async () => {
  const {diagram}=await externalDiagram('seips',()=>({}),()=>{}).loader();
  diagram.db.setDiagramTitle('Frontmatter');
  diagram.db.setAccTitle('Accessible');
  diagram.db.setAccDescription('Details');
  assert.equal(diagram.db.getAccTitle(),'Accessible');
  assert.equal(diagram.db.getAccDescription(),'Details');
  await diagram.parser.parse('seips-beta\n');
  assert.equal(diagram.db.getDiagramTitle(),'Frontmatter');
  diagram.db.validate();
  assert.throws(()=>diagram.renderer.draw('', 'missing', '12.4.0', {}), /drawing surface/);
  diagram.db.clear();
  assert.equal(diagram.db.getDiagramTitle(),'');
  assert.equal(diagram.db.getAccTitle(),'seips diagram');
});
