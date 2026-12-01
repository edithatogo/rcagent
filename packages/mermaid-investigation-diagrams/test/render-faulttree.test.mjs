import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
import { renderFaulttree } from '../dist/renderers/faulttree.js';

test('fault tree uses distinct AND/OR gates, basic/undeveloped symbols and unoriented decomposition', () => {
  const model = emptyModel('faulttree');
  model.nodes = [['top','top'],['gate','and'],['condition','intermediate'],['or_gate','or'],['a','basic'],['b','undeveloped']].map(([id,type]) => ({id,type,label:`Synthetic ${id}`,attributes:{}}));
  model.edges = [['top','gate'],['gate','condition'],['condition','or_gate'],['or_gate','a'],['or_gate','b']].map(([from,to],i) => ({id:`e${i}`,from,to,label:'',attributes:{}}));
  const dom = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="fta"></svg>');
  const svg = dom.window.document.querySelector('svg');
  renderFaulttree(svg, model, {}, 'default');
  assert.equal(svg.querySelectorAll('[data-gate="AND"]').length, 1);
  assert.equal(svg.querySelectorAll('[data-gate="OR"]').length, 1);
  assert.equal(svg.querySelectorAll('[data-node-type="basic"] ellipse').length, 1);
  assert.equal(svg.querySelectorAll('[data-node-type="undeveloped"] polygon').length, 1);
  assert.equal(svg.querySelectorAll('[data-edge-id] path[marker-end]').length, 0);
  assert.equal(svg.querySelectorAll('[data-edge-id]').length, 5);
  const topY = Number(svg.querySelector('[data-node-id="top"] rect').getAttribute('y'));
  const basicY = Number(svg.querySelector('[data-node-id="a"] ellipse').getAttribute('cy'));
  assert.ok(topY < basicY);
});
