import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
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
