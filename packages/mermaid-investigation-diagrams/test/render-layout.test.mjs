import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { renderBowtie } from '../dist/renderers/bowtie.js';
import { emptyModel } from '../dist/model.js';

function svg() {
  const dom = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="diagram"></svg>');
  return dom.window.document.querySelector('svg');
}
function bowtie() {
  const model = emptyModel('bowtie');
  model.title = 'Synthetic Bow-Tie';
  model.description = 'The author declares scenario routes, not proven causal effects.';
  model.nodes = [
    ['hazard', 'hazard'], ['threat', 'threat'], ['prevention', 'preventive'],
    ['event', 'top'], ['mitigation', 'mitigative'], ['outcome', 'consequence'],
  ].map(([id,type]) => ({id,type,label:id,attributes:{status:'unknown',source:'synthetic source A'}}));
  model.edges = [
    ['context','hazard','event'], ['route1','threat','prevention'], ['route2','prevention','event'],
    ['route3','event','mitigation'], ['route4','mitigation','outcome'],
  ].map(([id,from,to]) => ({id,from,to,label:'candidate route',attributes:{status:'hypothesis'}}));
  return model;
}

test('Bow-Tie has separate hazard context and ordered prevention/top/mitigation columns', () => {
  const output = svg(); const model = bowtie();
  renderBowtie(output, model, {}, 'default');
  const rect = id => output.querySelector(`[data-node-id="${id}"] rect`);
  assert.ok(Number(rect('threat').getAttribute('x')) < Number(rect('prevention').getAttribute('x')));
  assert.ok(Number(rect('prevention').getAttribute('x')) < Number(rect('event').getAttribute('x')));
  assert.ok(Number(rect('event').getAttribute('x')) < Number(rect('mitigation').getAttribute('x')));
  assert.ok(Number(rect('mitigation').getAttribute('x')) < Number(rect('outcome').getAttribute('x')));
  assert.ok(Number(rect('hazard').getAttribute('y')) < Number(rect('event').getAttribute('y')));
  assert.equal(output.querySelectorAll('[data-edge-id]').length, 5);
  assert.ok(output.querySelector('[data-edge-id="route1"] path').hasAttribute('stroke-dasharray'));
  assert.ok(output.textContent.includes('source: "synthetic source A"'));
  const viewBox = output.getAttribute('viewBox').split(' ').map(Number);
  assert.ok(viewBox.every(Number.isFinite));
  assert.ok(viewBox[2] > 0 && viewBox[3] > 0);
});

test('long and hostile labels remain visible text, with no executable SVG', () => {
  const output = svg(); const model = bowtie();
  const hostile = '<script>alert(1)</script><a href="javascript:x">long label</a> ' + 'unbroken'.repeat(60);
  model.nodes[1].label = hostile;
  model.nodes[1].attributes.evidence = ['synthetic E1', 'synthetic E2'];
  const original = JSON.stringify(model);
  renderBowtie(output, model, {}, 'dark');
  assert.equal(output.querySelectorAll('script,a,foreignObject,image').length, 0);
  assert.ok(output.querySelector('[data-node-id="threat"]').textContent.includes('<script>'));
  assert.ok(output.querySelector('[data-node-id="threat"] text').getAttribute('fill'));
  assert.ok(output.querySelector('[data-node-id="threat"]').querySelectorAll('tspan').length > 10);
  assert.ok(output.textContent.includes('synthetic E2'));
  assert.equal(JSON.stringify(model), original);
  assert.equal(output.getAttribute('role'), 'img');
  assert.equal(output.querySelector('[data-background]').getAttribute('fill'), '#0b1120');
});

test('serial Bow-Tie controls keep their supplied order; bypass routes do not traverse unrelated controls', () => {
  const model = bowtie();
  model.nodes.push({id:'prevention2',type:'preventive',label:'Second barrier',attributes:{status:'unknown'}});
  model.nodes.push({id:'mitigation2',type:'mitigative',label:'Second mitigation',attributes:{status:'unknown'}});
  model.edges = model.edges.filter(edge => !['route2','route4'].includes(edge.id));
  model.edges.push(
    {id:'serial1',from:'prevention',to:'prevention2',label:'in sequence',attributes:{}},
    {id:'serial2',from:'prevention2',to:'event',label:'in sequence',attributes:{}},
    {id:'serial3',from:'mitigation',to:'mitigation2',label:'in sequence',attributes:{}},
    {id:'serial4',from:'mitigation2',to:'outcome',label:'in sequence',attributes:{}},
    {id:'bypass',from:'threat',to:'event',label:'No applicable control on this route',attributes:{}},
  );
  const output = svg(); renderBowtie(output, model, {}, 'default');
  const x = id => Number(output.querySelector(`[data-node-id="${id}"] rect`).getAttribute('x'));
  assert.ok(x('prevention') < x('prevention2'));
  assert.ok(x('prevention2') < x('event'));
  assert.ok(x('event') < x('mitigation'));
  assert.ok(x('mitigation') < x('mitigation2'));
  assert.ok(x('mitigation2') < x('outcome'));
  assert.ok(output.querySelector('[data-edge-id="bypass"] path').getAttribute('d').includes(' V '));
  assert.ok(x('prevention2') - x('prevention') - 220 >= 170);
});

test('Bow-Tie with no barriers retains direct scenario routes without invented controls', () => {
  const model = bowtie();
  model.nodes = model.nodes.filter(node => !['preventive','mitigative'].includes(node.type));
  model.edges = [
    {id:'left',from:'threat',to:'event',label:'uncontrolled route',attributes:{}},
    {id:'right',from:'event',to:'outcome',label:'unmitigated route',attributes:{}},
  ];
  const output = svg(); renderBowtie(output, model, {}, 'dark');
  assert.equal(output.querySelectorAll('[data-node-id]').length, 4);
  assert.equal(output.querySelectorAll('[data-edge-id]').length, 2);
  assert.equal(output.querySelectorAll('[data-node-type="preventive"],[data-node-type="mitigative"]').length, 0);
});

test('parallel contradictory Bow-Tie links have distinct paths and readable distinct labels', () => {
  const model = bowtie();
  model.edges.push({id:'contrary',from:'threat',to:'prevention',label:'Contradictory account',attributes:{kind:'threat_path',status:'contested',counterevidence:'synthetic-E2'}});
  const output = svg(); renderBowtie(output, model, {}, 'default');
  const first = output.querySelector('[data-edge-id="route1"]');
  const second = output.querySelector('[data-edge-id="contrary"]');
  assert.notEqual(first.querySelector('path').getAttribute('d'), second.querySelector('path').getAttribute('d'));
  assert.notEqual(first.querySelector('text').getAttribute('y'), second.querySelector('text').getAttribute('y'));
  assert.ok(first.textContent.includes('[route1]'));
  assert.ok(second.textContent.includes('[contrary]'));
  assert.ok(output.textContent.includes('synthetic-E2'));
  assert.ok(output.getAttribute('style').includes('max-width: none'));
});
