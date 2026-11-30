import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
import { renderXmrchart } from '../dist/renderers/xmrchart.js';

test('XmR plots measured values and aligned ranges in separate panels without connecting missing values', () => {
  const model = emptyModel('xmrchart');
  model.series = {name:'Synthetic observations',values:[10,12,null,8,20]};
  model.baseline = 2; model.options.units = 'minutes';
  const result = {mean:11,movingRanges:[null,2,null,null,12],meanMovingRange:2,lowerLimit:5.68,upperLimit:16.32,movingRangeUpperLimit:6.534,individualSignals:[4],movingRangeSignals:[4],baseline:2,degenerate:false};
  const svg = new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="xmr"></svg>').window.document.querySelector('svg');
  renderXmrchart(svg, model, {xmr:result}, 'default');
  assert.equal(svg.querySelectorAll('[data-panel]').length, 2);
  const individuals = svg.querySelector('[data-panel="Individuals"]');
  const mr = svg.querySelector('[data-panel="Moving range"]');
  assert.deepEqual([...individuals.querySelectorAll('[data-series-segment]')].map(path=>path.getAttribute('data-series-segment')), ['1,2','4,5']);
  assert.equal(individuals.querySelector('[data-observation="5"]').getAttribute('data-value'), '20');
  assert.equal(mr.querySelector('[data-observation="5"]').getAttribute('data-value'), '12');
  assert.equal(mr.querySelector('[data-observation="1"]'), null);
  assert.ok(mr.querySelector('[data-missing-observation="1"]'));
  assert.equal(individuals.querySelector('[data-signal-observation]').getAttribute('data-signal-observation'), '5');
  assert.equal(mr.querySelector('[data-limit="UCL"]').getAttribute('data-value'), '6.534');
  assert.ok(svg.textContent.includes('minutes'));
});

test('XmR qualification is intrinsic even without a supplied accessibility description', () => {
  const model = emptyModel('xmrchart');
  model.series = {name:'Qualification fixture',values:[1,2,3,2,1,2]}; model.baseline = 6;
  model.options.baselineStable = false;
  const result = {mean:11/6,movingRanges:[null,1,1,1,1,1],meanMovingRange:1,lowerLimit:-0.83,upperLimit:4.5,movingRangeUpperLimit:3.267,individualSignals:[],movingRangeSignals:[],baseline:6,degenerate:false};
  const makeSvg = () => new JSDOM('<svg xmlns="http://www.w3.org/2000/svg" id="xmr-qualification"></svg>').window.document.querySelector('svg');
  const exploratory = makeSvg(); renderXmrchart(exploratory, model, {xmr:result}, 'default');
  assert.match(exploratory.querySelector('[data-qualification]').textContent, /Exploratory limits/);
  assert.match(exploratory.querySelector('[data-qualification]').textContent, /6 observations/);
  model.options.baselineStable = true;
  const asserted = makeSvg(); renderXmrchart(asserted, model, {xmr:result}, 'default');
  assert.match(asserted.querySelector('[data-qualification]').textContent, /supplied assertion, not an independently verified result/);
  model.series.values = [2,2,2,2,2,2];
  const degenerate = makeSvg();
  renderXmrchart(degenerate, model, {xmr:{...result,mean:2,movingRanges:[null,0,0,0,0,0],meanMovingRange:0,lowerLimit:2,upperLimit:2,movingRangeUpperLimit:0,degenerate:true}}, 'dark');
  assert.match(degenerate.querySelector('[data-qualification]').textContent, /no variation was estimated/);
  assert.match(degenerate.querySelector('[data-qualification]').textContent, /absence is not evidence of control/);
});
