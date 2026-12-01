import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
import { renderStamp } from '../dist/renderers/stamp.js';

test('STAMP control and feedback remain distinct, with absent feedback explicit', () => {
  const model = emptyModel('stamp');
  model.nodes = [
    {id:'controller',type:'controller',label:'Synthetic coordinator',attributes:{}},
    {id:'process',type:'process',label:'Synthetic task',attributes:{}},
    {id:'constraint',type:'constraint',label:'Author-supplied constraint',attributes:{}},
    {id:'unsafe',type:'unsafe_action',label:'Hypothesised unsafe control action',attributes:{}},
  ];
  model.edges = [
    {id:'command',from:'controller',to:'process',label:'command',attributes:{kind:'control',status:'present'}},
    {id:'feedback',from:'process',to:'controller',label:'no observed feedback',attributes:{kind:'feedback',status:'absent'}},
    {id:'restriction',from:'constraint',to:'controller',label:'constraint',attributes:{kind:'constraint',status:'present'}},
    {id:'uca',from:'controller',to:'unsafe',label:'hypothesis',attributes:{kind:'unsafe_action',status:'hypothesis'}},
  ];
  const svg = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="stamp"></svg>').window.document.querySelector('svg');
  renderStamp(svg, model, {}, 'dark');
  assert.equal(svg.querySelectorAll('[data-node-id]').length, 4);
  const control = svg.querySelector('[data-edge-id="command"]');
  const feedback = svg.querySelector('[data-edge-id="feedback"]');
  assert.notEqual(control.querySelector('path').getAttribute('d'), feedback.querySelector('path').getAttribute('d'));
  assert.equal(control.getAttribute('data-control-kind'), 'control');
  assert.equal(feedback.getAttribute('data-control-kind'), 'feedback');
  assert.ok(feedback.textContent.includes('status: absent'));
  assert.ok(feedback.querySelector('path').hasAttribute('stroke-dasharray'));
  const constraint = svg.querySelector('[data-node-id="constraint"] rect');
  const controller = svg.querySelector('[data-node-id="controller"] rect');
  const available = Number(controller.getAttribute('x')) - Number(constraint.getAttribute('x')) - Number(constraint.getAttribute('width'));
  assert.ok(available >= 180, 'constraint relationship label has a reserved column gap');
});
