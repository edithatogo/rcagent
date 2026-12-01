import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
import { renderSwisscheese } from '../dist/renderers/swisscheese.js';

test('defence layers honour supplied order and gap positions while unknown gaps remain visibly unknown', () => {
  const model = emptyModel('swisscheese');
  model.nodes = [
    {id:'unknown',type:'layer',label:'Unassessed barrier',attributes:{order:2,status:'unknown'}},
    {id:'first',type:'layer',label:'Candidate first defence',attributes:{order:1,status:'failed',gap:0.2}},
    {id:'last',type:'layer',label:'Candidate last defence',attributes:{order:3,status:'unassessed',gap:0.8}},
  ];
  model.edges = [
    {id:'route',from:'first',to:'unknown',label:'possible traversal',attributes:{status:'hypothesis'}},
  ];
  const svg = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="swiss"></svg>').window.document.querySelector('svg');
  renderSwisscheese(svg, model, {}, 'dark');
  assert.deepEqual([...svg.querySelectorAll('[data-node-id]')].map(node => node.getAttribute('data-node-id')), ['first','unknown','last']);
  assert.equal(svg.querySelector('[data-node-id="first"]').getAttribute('data-gap-position'), '0.2');
  assert.equal(svg.querySelector('[data-node-id="unknown"]').getAttribute('data-gap-position'), null);
  assert.ok(svg.querySelector('[data-node-id="unknown"]').textContent.includes('not supplied'));
  assert.equal(svg.querySelector('[data-edge-id="route"]').getAttribute('data-gap-alignment'), 'unknown');
  assert.match(svg.querySelector('[data-edge-id="route"] path').getAttribute('d'), / V .* H .* V /);
  assert.equal(svg.querySelectorAll('[data-edge-id]').length, 1);
  assert.ok(svg.querySelector('[data-symbol="defence-layer"]').getAttribute('d').includes(' A '));
});

test('declared layer sequence stays outside the plates and does not imply a trajectory through gaps', () => {
  const model = emptyModel('swisscheese');
  model.nodes = [
    {id:'a',type:'layer',label:'First defence',attributes:{order:1,status:'failed',gap:0.2}},
    {id:'b',type:'layer',label:'Second defence',attributes:{order:2,status:'failed',gap:0.8}},
  ];
  model.edges = [
    {id:'order',from:'a',to:'b',label:'follows in declared order',attributes:{kind:'sequence'}},
    {id:'path',from:'a',to:'b',label:'hypothesised traversal',attributes:{kind:'trajectory',status:'hypothesis'}},
  ];
  const svg = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="swiss"></svg>').window.document.querySelector('svg');
  renderSwisscheese(svg, model, {}, 'default');
  const order = svg.querySelector('[data-edge-id="order"]');
  const path = svg.querySelector('[data-edge-id="path"]');
  assert.equal(order.getAttribute('data-gap-alignment'), 'not-applicable');
  assert.equal(path.getAttribute('data-gap-alignment'), 'supplied-positions');
  assert.notEqual(order.querySelector('path').getAttribute('d'), path.querySelector('path').getAttribute('d'));
  assert.match(order.querySelector('path').getAttribute('d'), / V .* H .* V /);
});
