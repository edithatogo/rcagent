import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
import { renderSeips } from '../dist/renderers/seips.js';

test('SEIPS groups five work-system components separately from process and outcome, retaining supplied feedback', () => {
  const model = emptyModel('seips'); model.options.mode = 'comparison';
  model.nodes = ['person','task','tool','organisation','environment','process','outcome'].map(type => ({id:type,type,label:`Synthetic ${type}`,attributes:{view:'as_done'}}));
  model.nodes.push({id:'planned-task',type:'task',label:'Planned synthetic task',attributes:{view:'as_imagined'}});
  model.edges = [
    {id:'interaction',from:'person',to:'task',label:'reported interaction',attributes:{status:'hypothesis'}},
    {id:'feedback',from:'outcome',to:'person',label:'feedback',attributes:{status:'unknown'}},
    {id:'comparison',from:'task',to:'planned-task',label:'comparison',attributes:{kind:'comparison',status:'unknown'}},
  ];
  const svg = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="seips"></svg>').window.document.querySelector('svg');
  renderSeips(svg, model, {}, 'default');
  assert.equal(svg.querySelectorAll('[data-node-id]').length, 8);
  const frame = svg.querySelector('[data-region="work-system"] rect');
  const right = Number(frame.getAttribute('x')) + Number(frame.getAttribute('width'));
  for (const type of ['person','task','tool','organisation','environment']) {
    assert.ok(Number(svg.querySelector(`[data-node-id="${type}"] rect`).getAttribute('x')) < right);
  }
  assert.ok(Number(svg.querySelector('[data-node-id="process"] rect').getAttribute('x')) > right);
  assert.equal(svg.querySelectorAll('[data-edge-id]').length, 3);
  assert.equal(svg.querySelector('[data-edge-id="feedback"]').getAttribute('data-from'), 'outcome');
  assert.ok(svg.textContent.includes('mode: comparison'));
  assert.ok(svg.querySelector('[data-node-id="task"]').textContent.includes('View: as_done'));
  assert.ok(svg.querySelector('[data-node-id="planned-task"]').textContent.includes('View: as_imagined'));
});
