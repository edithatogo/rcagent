import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { emptyModel } from '../dist/model.js';
import { renderXmrchart } from '../dist/renderers/xmrchart.js';
import { xmrchart } from '../dist/xmrchart.js';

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

test('actual Mermaid renders finite extreme XmR observations without overflowing or moving them outside the plot', async t => {
  const dom = new JSDOM('<!doctype html><html><body></body></html>');
  globalThis.window = dom.window;
  globalThis.document = dom.window.document;
  globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
  const { default: mermaid } = await import('mermaid');
  await mermaid.registerExternalDiagrams([xmrchart]);
  for (const [name, values, theme] of [
    ['positive', [0, 1, null, 1e308], 'default'],
    ['opposite', [0, 1, null, Number.MAX_VALUE, null, -Number.MAX_VALUE], 'dark'],
  ]) await t.test(name, async () => {
    const source = [
      'xmrchart-beta',
      'option measure=individual units="synthetic units" baselineStable=false denominator=none rule=three_sigma',
      `series "Finite extreme observations" ${values.map(value => value === null ? 'null' : String(value)).join(' ')}`,
      'baseline 2',
    ].join('\n');
    mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme });
    const { svg } = await mermaid.render(`xmr-extreme-${name}`, source);
    assert.doesNotMatch(svg, /NaN|Infinity/);
    const document = new dom.window.DOMParser().parseFromString(svg, 'image/svg+xml');
    assert.equal(document.querySelector('parsererror'), null);
    const metadata = JSON.parse(document.querySelector('desc[data-source-metadata="true"]').textContent);
    assert.deepEqual(metadata.source.series.values, values);
    assert.equal(metadata.analysis.xmr.mean, 0.5);
    assert.equal(metadata.analysis.xmr.meanMovingRange, 1);
    assert.deepEqual(metadata.analysis.xmr.movingRanges, values.map((_, index) => index === 1 ? 1 : null));
    for (const element of document.querySelectorAll('*')) {
      for (const attribute of ['x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r', 'width', 'height']) {
        if (element.hasAttribute(attribute)) assert.ok(Number.isFinite(Number(element.getAttribute(attribute))), `${element.localName}.${attribute}`);
      }
    }
    for (const panel of document.querySelectorAll('[data-panel]')) {
      const plot = panel.querySelector('[data-baseline-window]');
      const top = Number(plot.getAttribute('y'));
      const bottom = top + Number(plot.getAttribute('height'));
      for (const point of panel.querySelectorAll('[data-observation]')) {
        const y = Number(point.getAttribute('cy'));
        assert.ok(y > top && y < bottom, 'an observation must remain inside the plot with a visible margin');
      }
    }
    const individuals = document.querySelector('[data-panel="Individuals"]');
    const point = observation => individuals.querySelector(`[data-observation="${observation}"]`);
    const cy = observation => Number(point(observation).getAttribute('cy'));
    assert.equal(point(4).getAttribute('data-value'), String(values[3]));
    assert.ok(cy(4) < cy(1), 'a positive extreme must appear above zero');
    assert.deepEqual([...individuals.querySelectorAll('[data-series-segment]')].map(segment => segment.getAttribute('data-series-segment')), ['1,2']);
    assert.equal(individuals.querySelectorAll('[data-limit]').length, 3);
    assert.match(individuals.textContent, /CL \/ LCL \/ UCL/);
    if (name === 'opposite') {
      const plot = individuals.querySelector('[data-baseline-window]');
      const top = Number(plot.getAttribute('y'));
      const height = Number(plot.getAttribute('height'));
      assert.ok(cy(4) < top + height * 0.2);
      assert.ok(cy(6) > top + height * 0.8);
      assert.ok(Math.abs(cy(1) - (top + height / 2)) < 1e-9, 'zero lies halfway between equal opposite extremes');
      assert.equal(point(6).getAttribute('data-value'), String(values[5]));
    }
  });
});

test('actual Mermaid shows one exact axis tick for a constant subnormal XmR domain', async () => {
  const dom = new JSDOM('<!doctype html><html><body></body></html>');
  globalThis.window = dom.window;
  globalThis.document = dom.window.document;
  globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
  const { default: mermaid } = await import('mermaid');
  await mermaid.registerExternalDiagrams([xmrchart]);
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
  const source = [
    'xmrchart-beta',
    'option measure=individual units="synthetic units" baselineStable=false denominator=none rule=three_sigma',
    `series "Constant subnormal observations" ${Number.MIN_VALUE} ${Number.MIN_VALUE}`,
    'baseline 2',
  ].join('\n');
  const { svg } = await mermaid.render('xmr-constant-subnormal', source);
  const document = new dom.window.DOMParser().parseFromString(svg, 'image/svg+xml');
  assert.equal(document.querySelector('parsererror'), null);
  assert.doesNotMatch(svg, /NaN|Infinity/);
  for (const [panel, expected] of [['Individuals', String(Number.MIN_VALUE)], ['Moving range', '0']]) {
    const ticks = document.querySelectorAll(`[data-panel="${panel}"] > text[x="10"]`);
    assert.deepEqual([...ticks].map(tick => tick.textContent), [expected], 'a constant domain has one exact tick, without an interpolated zero');
  }
  const metadata = JSON.parse(document.querySelector('desc[data-source-metadata="true"]').textContent);
  assert.deepEqual(metadata.source.series.values, [Number.MIN_VALUE, Number.MIN_VALUE]);
  assert.equal(metadata.analysis.xmr.mean, Number.MIN_VALUE);
  assert.equal(metadata.analysis.xmr.degenerate, true);
});
