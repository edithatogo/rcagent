import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
import { renderDomainstorytelling } from '../dist/renderers/domainstorytelling.js';

test('domain story renders numbered activities, actor and work-object symbols without inventing a sequence edge', () => {
  const model = emptyModel('domainstorytelling');
  model.nodes = [
    {id:'staff',type:'actor',label:'Synthetic staff role',attributes:{}},
    {id:'planned',type:'activity',label:'Planned handover',attributes:{step:2,mode:'as_imagined'}},
    {id:'actual',type:'activity',label:'Reported handover',attributes:{step:1,mode:'as_done'}},
    {id:'record',type:'work_object',label:'Synthetic record',attributes:{}},
  ];
  model.edges = [
    {id:'does',from:'staff',to:'actual',label:'performs',attributes:{}},
    {id:'produces',from:'actual',to:'record',label:'produces',attributes:{}},
  ];
  const svg = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="story"></svg>').window.document.querySelector('svg');
  renderDomainstorytelling(svg, model, {}, 'default');
  assert.equal(svg.querySelectorAll('[data-symbol="actor"]').length, 1);
  assert.equal(svg.querySelectorAll('[data-symbol="work-object"]').length, 1);
  assert.equal(svg.querySelector('[data-node-id="actual"]').getAttribute('data-mode'), 'as_done');
  assert.equal(svg.querySelector('[data-node-id="planned"]').getAttribute('data-step'), '2');
  assert.ok(Number(svg.querySelector('[data-node-id="actual"] rect').getAttribute('y')) < Number(svg.querySelector('[data-node-id="planned"] rect').getAttribute('y')));
  assert.equal(svg.querySelectorAll('[data-edge-id]').length, 2);
});
