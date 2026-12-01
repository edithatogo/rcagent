import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
import { renderFram } from '../dist/renderers/fram.js';

test('FRAM has six distinct aspect ports per function and couplings end on the specified aspect', () => {
  const model = emptyModel('fram');
  const aspects = {input:'request',output:'handover',precondition:'unknown',resource:'staff',control:'procedure',time:'unknown'};
  model.nodes = ['A','B'].map(id => ({id,type:'function',label:`Synthetic function ${id}`,attributes:aspects}));
  model.edges = [{id:'coupling',from:'A',to:'B',label:'handover constrains later work',attributes:{fromAspect:'O',toAspect:'C',status:'hypothesis'}}];
  const svg = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="fram"></svg>').window.document.querySelector('svg');
  renderFram(svg, model, {}, 'default');
  assert.equal(svg.querySelectorAll('[data-symbol="fram-function"]').length, 2);
  assert.equal(svg.querySelectorAll('[data-aspect]').length, 12);
  assert.deepEqual([...svg.querySelector('[data-node-id="A"]').querySelectorAll('[data-aspect]')].map(x => x.getAttribute('data-aspect')).sort(), ['C','I','O','P','R','T']);
  const target = svg.querySelector('[data-node-id="B"] [data-aspect="C"] circle');
  assert.equal(svg.querySelector('[data-edge-id="coupling"]').getAttribute('data-target-port'), `${target.getAttribute('cx')},${target.getAttribute('cy')}`);
  assert.equal(svg.querySelector('[data-edge-id="coupling"]').getAttribute('data-to-aspect'), 'C');
  assert.ok(svg.querySelector('[data-edge-id="coupling"] path').hasAttribute('stroke-dasharray'));
});
