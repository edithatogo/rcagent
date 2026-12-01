import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
import { renderAccimap } from '../dist/renderers/accimap.js';

test('AcciMap preserves six named levels, unpopulated levels and explicitly supplied edges', () => {
  const model = emptyModel('accimap');
  model.options.levels = ['Government','Regulators','Organisation','Management','Work','Event'];
  model.nodes = [
    {id:'factor1',type:'factor',label:'Synthetic condition',attributes:{level:2,status:'hypothesis',evidence:['E1']}},
    {id:'factor2',type:'factor',label:'Synthetic work constraint',attributes:{level:5,status:'supported',evidence:['E2']}},
    {id:'event',type:'event',label:'Synthetic outcome',attributes:{level:6,status:'supported',evidence:['E3']}},
  ];
  model.edges = [{id:'link',from:'factor1',to:'event',label:'candidate contribution',attributes:{status:'hypothesis'}}];
  const svg = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="accimap"></svg>').window.document.querySelector('svg');
  renderAccimap(svg, model, {}, 'default');
  assert.equal(svg.querySelectorAll('[data-level]').length, 6);
  assert.equal(svg.querySelector('[data-level="2"]').getAttribute('aria-label'), 'Regulators');
  assert.ok(svg.querySelector('[data-level="1"]').textContent.includes('No declared'));
  assert.equal(svg.querySelectorAll('[data-node-id]').length, 3);
  assert.equal(svg.querySelectorAll('[data-edge-id]').length, 1);
  assert.ok(svg.querySelector('[data-edge-id="link"] path').getAttribute('d').includes(' H '));
});
