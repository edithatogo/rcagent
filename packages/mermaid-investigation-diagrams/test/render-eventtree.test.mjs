import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
import { parseDiagram } from '../dist/parser.js';
import { eventtree, validateEventtree } from '../dist/eventtree.js';
import { renderEventtree } from '../dist/renderers/eventtree.js';

test('event-tree repeats a later stage for each occurrence and displays conditional path probabilities', () => {
  const model = emptyModel('eventtree');
  model.options.stages = ['Detection','Recovery'];
  model.nodes = [
    {id:'start',type:'initiating',label:'Synthetic event',attributes:{}},
    {id:'detect',type:'branch',label:'Detection',attributes:{stage:1}},
    {id:'recover_yes',type:'branch',label:'Recovery after detection',attributes:{stage:2}},
    {id:'recover_no',type:'branch',label:'Recovery without detection',attributes:{stage:2}},
    ...['a','b','c','d'].map(id => ({id,type:'outcome',label:`Outcome ${id}`,attributes:{}})),
  ];
  model.edges = [
    ['start','detect',1],['detect','recover_yes',0.8],['detect','recover_no',0.2],
    ['recover_yes','a',0.75],['recover_yes','b',0.25],['recover_no','c',null],['recover_no','d',null],
  ].map(([from,to,probability],i) => ({id:`edge${i}`,from,to,label:'conditional branch',attributes:{probability}}));
  const dom = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="eta"></svg>');
  const svg = dom.window.document.querySelector('svg');
  renderEventtree(svg, model, {pathProbabilities:{a:0.6,b:0.2,c:null,d:null}}, 'default');
  const first = svg.querySelector('[data-node-id="recover_yes"] rect');
  const second = svg.querySelector('[data-node-id="recover_no"] rect');
  assert.equal(first.getAttribute('x'), second.getAttribute('x'));
  assert.notEqual(first.getAttribute('y'), second.getAttribute('y'));
  assert.equal(svg.querySelectorAll('[data-node-type="outcome"]').length, 4);
  assert.ok(svg.querySelector('[data-node-id="a"]').textContent.includes('0.6'));
  assert.ok(svg.querySelector('[data-node-id="c"]').textContent.includes('unknown'));
  assert.ok(svg.querySelector('[data-edge-id="edge5"]').textContent.includes('unknown'));
  assert.ok(svg.querySelector('[data-layer="annotations"]').textContent.includes('conditional on the initiating event'));
  const precise = 0.8 * 0.9;
  const secondSvg = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="eta-precise"></svg>').window.document.querySelector('svg');
  renderEventtree(secondSvg, model, {pathProbabilities:{a:precise,b:0.08,c:null,d:null}}, 'default');
  const outcome = secondSvg.querySelector('[data-node-id="a"]');
  assert.ok(outcome.textContent.includes('0.72'));
  assert.ok(!outcome.textContent.includes('0.7200000000000001'));
  assert.equal(outcome.getAttribute('data-path-probability'), String(precise));
});

test('actual Mermaid event-tree labels occupy clear gutters before their destination nodes', async t => {
  const dom = new JSDOM('<!doctype html><html><body></body></html>');
  globalThis.window = dom.window;
  globalThis.document = dom.window.document;
  globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
  const { default: mermaid } = await import('mermaid');
  await mermaid.registerExternalDiagrams([eventtree]);
  const example = await readFile(new URL('../examples/eventtree.mmd', import.meta.url), 'utf8');
  const skippedStages = [
    'eventtree-beta',
    'option stages=["Detection","Review","Escalation"]',
    'node start initiating "Synthetic initiation"',
    'node detect branch "Detection" stage=1 exhaustive=true',
    'node review branch "Review" stage=2 exhaustive=true',
    'node escalate branch "Escalation" stage=3 exhaustive=true',
    ...['early','manual','yes','no'].map(id => `node ${id} outcome "Outcome ${id}"`),
    'edge begin start -> detect "initiating condition" probability=1',
    'edge early_exit detect -> early "Early outcome with two explicitly skipped stages" probability=0.2 skips=[2,3]',
    'edge reviewed detect -> review "Review required" probability=0.8',
    'edge manual_exit review -> manual "Manual resolution" probability=0.25 skips=[3]',
    'edge escalated review -> escalate "Escalation required" probability=0.75',
    'edge recovered escalate -> yes "Recovered" probability=0.9',
    'edge failed escalate -> no "Not recovered" probability=0.1',
  ].join('\n');
  const rectangle = element => {
    assert.ok(element, 'the rendered carrier must exist');
    const [x,y,width,height] = ['x','y','width','height'].map(name => Number(element.getAttribute(name)));
    assert.ok([x,y,width,height].every(Number.isFinite));
    return {x,y,right:x+width,bottom:y+height};
  };
  const overlaps = (a,b) => a.x < b.right && a.right > b.x && a.y < b.bottom && a.bottom > b.y;
  for (const [name,source] of [['example',example],['skipped-stages',skippedStages]]) {
    for (const theme of ['default','dark']) await t.test(`${name}: ${theme}`, async () => {
      const expected = parseDiagram(source, 'eventtree');
      const analysis = validateEventtree(expected);
      mermaid.initialize({startOnLoad:false,securityLevel:'strict',theme});
      const result = await mermaid.render(`eta-gutters-${name}-${theme}`, source);
      const document = new dom.window.DOMParser().parseFromString(result.svg, 'image/svg+xml');
      assert.equal(document.querySelector('parsererror'), null);
      const metadata = JSON.parse(document.querySelector('desc[data-source-metadata="true"]').textContent);
      assert.deepEqual(metadata.source, expected);
      assert.deepEqual(metadata.analysis, analysis);
      const nodes = new Map([...document.querySelectorAll('[data-node-id]')].map(node =>
        [node.getAttribute('data-node-id'), rectangle(node.querySelector(':scope > rect'))]));
      const labels = [];
      for (const edge of expected.edges) {
        const rendered = document.querySelector(`[data-edge-id="${edge.id}"]`);
        const label = rectangle(rendered.querySelector(':scope > rect'));
        const from = nodes.get(edge.from); const to = nodes.get(edge.to);
        // These are actual SVG carrier coordinates, not mocked text measurements.
        // The backing rectangle must clear both endpoints as well as other nodes.
        assert.ok(label.x >= from.right + 12, `${edge.id}: label needs clear space after its source`);
        assert.ok(label.right <= to.x - 12, `${edge.id}: label needs clear space before its destination`);
        for (const [id,node] of nodes) assert.ok(!overlaps(label,node), `${edge.id}: label overlaps node ${id}`);
        for (const previous of labels) assert.ok(!overlaps(label,previous), `${edge.id}: relationship labels overlap`);
        labels.push(label);
        assert.equal(rendered.getAttribute('data-conditional-probability'), String(edge.attributes.probability));
      }
      assert.equal(labels.length, expected.edges.length);
      assert.match(document.querySelector('[data-layer="annotations"]').textContent, /conditional on the initiating event/);
    });
  }
});
