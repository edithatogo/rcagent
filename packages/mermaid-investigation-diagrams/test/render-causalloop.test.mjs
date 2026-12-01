import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
import { renderCausalloop } from '../dist/renderers/causalloop.js';

test('CLD exposes signed directed paths, explicit delays and declared loop polarity', () => {
  const model = emptyModel('causalloop');
  model.nodes = ['demand','fatigue','capacity'].map(id => ({id,type:'variable',label:id,attributes:{status:'hypothesis'}}));
  model.edges = [
    {id:'a',from:'demand',to:'fatigue',label:'increases',attributes:{sign:'+',delay:true}},
    {id:'b',from:'fatigue',to:'capacity',label:'reduces',attributes:{sign:'-'}},
    {id:'c',from:'capacity',to:'demand',label:'uncertain association',attributes:{sign:'?'}},
  ];
  model.loops = [{id:'L1',edges:['a','b','c']}];
  const dom = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="cld"></svg>');
  const svg = dom.window.document.querySelector('svg');
  renderCausalloop(svg, model, {loops:{L1:'unknown'}}, 'dark');
  assert.equal(svg.querySelectorAll('[data-edge-id] > path[marker-end]').length, 3);
  assert.equal(svg.querySelector('[data-loop-id="L1"]').getAttribute('data-polarity'), 'unknown');
  assert.equal(svg.querySelector('[data-edge-id="a"]').getAttribute('data-delay'), 'true');
  assert.ok(svg.querySelector('[data-edge-id="b"]').textContent.includes('sign: -'));
  assert.ok(svg.querySelector('[data-edge-id="c"] path').hasAttribute('stroke-dasharray'));
});
